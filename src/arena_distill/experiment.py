"""Paired teacher comparisons, reproducible distillation and a sealed evaluation split."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .league import evaluate, train
from .policy import Adam, Batch, Int, Policy, likelihood_gradient
from .schema import SEATS, Cases, digest, menus_doc, read, save
from .teachers import SYSTEM, validate_choices


@dataclass(frozen=True)
class Settings:
    seed: int = 73
    games: int = 5000
    layouts: int = 200
    epochs: int = 45

    def __post_init__(self) -> None:
        if not (
            0 <= self.seed < 2**31
            and 0 <= self.games <= 1_000_000
            and self.games % SEATS == 0
            and 0 < self.layouts <= 100_000
            and 0 < self.epochs <= 10_000
        ):
            raise ValueError("Check seed, game count (multiple of 5), layouts and epochs")

    @property
    def test_seed(self) -> int:
        return self.seed + 1_000_000


def load_teachers(cases: Cases, paths: list[Path]) -> tuple[list[str], Int]:
    if len(paths) != SEATS:
        raise ValueError("Five teacher files required")
    labels = []
    names = []
    sizes = set()
    bank = digest(menus_doc(cases))
    for path in paths:
        doc = read(path)
        meta = doc["teacher"]
        if (
            not isinstance(meta, dict)
            or not isinstance(meta.get("model"), str)
            or not meta["model"].strip()
        ):
            raise ValueError("Missing teacher identity")
        if type(meta.get("batch_size")) is not int or not 1 <= meta["batch_size"] <= 24:
            raise ValueError("Invalid teacher batch size")
        if meta.get("backend") not in ("llamacpp", "ollama", "vllm"):
            raise ValueError("Unknown teacher backend")
        if meta["cases_hash"] != bank or meta["system_hash"] != digest(SYSTEM):
            raise ValueError("Teacher did not see the same scenarios and prompt")
        validate_choices(cases, doc["choices"])
        labels.append(doc["choices"])
        names.append(meta["model"])
        sizes.add(meta["batch_size"])
    if len(set(names)) != SEATS or len(sizes) != 1:
        raise ValueError("Use distinct teachers with identical prompt batching")
    return names, np.asarray(labels, dtype=np.int64)


def scripted(cases: Cases) -> tuple[list[str], Int]:
    """Deterministic fixtures for a network-free smoke test."""
    x = Batch.from_menus(cases)
    scores = []
    for i in range(SEATS):
        priority = np.array([-0.45, 0.2, 0.9, 0.4, 0.7, 0.2, 0.9, 0.9, 0.1])
        priority[[4, 7, 5, 6, 2][i]] += 0.65
        score = (
            x.x[:, :, :-3] @ priority
            + 0.16 * x.x[:, :, -3]
            - 0.08 * x.x[:, :, -2]
            - (0.25 + 0.28 * i) * x.x[:, :, -1]
        )
        scores.append(np.where(x.legal, score, -np.inf).argmax(axis=1))
    return [f"script-{i + 1}" for i in range(SEATS)], np.array(scores, dtype=np.int64)


def assess(policy: Policy, batch: Batch, labels: Int) -> dict[str, float]:
    p, _ = policy.predict(batch)
    actual = p[np.arange(len(labels)), labels]
    return {
        "agreement": float(np.mean(p.argmax(axis=1) == labels)),
        "nll": float(-np.log(np.maximum(actual, 1e-12)).mean()),
    }


def fit(batch: Batch, labels: Int, cfg: Settings) -> Policy:
    # Identical initialization and mini-batch order for every teacher.
    rng = np.random.default_rng(cfg.seed)
    student = Policy.new(cfg.seed)
    opt = Adam(student, 0.012)
    for _ in range(cfg.epochs):
        order = rng.permutation(len(labels))
        for start in range(0, len(order), 32):
            idx = order[start : start + 32]
            opt.step(likelihood_gradient(student, batch.subset(idx), labels[idx]))
    return student


def save_team(path: Path, policies: list[Policy]) -> str:
    data = {"schema": "arena-distill/team-1", "students": [p.export() for p in policies]}
    save(path, data)
    return digest(data)


def load_team(path: Path) -> list[Policy]:
    data = read(path)
    if (
        not isinstance(data, dict)
        or data.get("schema") != "arena-distill/team-1"
        or not isinstance(data.get("students"), list)
        or len(data["students"]) != SEATS
    ):
        raise ValueError("Expected five students in team-1 format")
    return [Policy.restore(p) for p in data["students"]]


def experiment(
    cases: Cases, names: list[str], labels: Int, cfg: Settings, out: Path, *, source: str
) -> dict[str, Any]:
    if len(cases) < 20 or len(names) != SEATS or labels.shape != (SEATS, len(cases)):
        raise ValueError("Need five complete label sets and at least twenty cases")
    for row in labels:
        validate_choices(cases, row.tolist())
    if source not in ("scripted", "local-models"):
        raise ValueError("Unknown teacher source")
    out.mkdir(parents=True, exist_ok=False)
    batch = Batch.from_menus(cases)
    split = np.random.default_rng(cfg.seed).permutation(len(cases))
    test = split[: len(cases) // 5]
    learn = split[len(test) :]
    lessons = batch.subset(learn)
    holdout = batch.subset(test)
    pupils = [fit(lessons, y[learn], cfg) for y in labels]

    def metrics() -> list[dict[str, float]]:
        return [assess(p, holdout, y[test]) for p, y in zip(pupils, labels, strict=True)]

    data: dict[str, Any] = {
        "schema": "arena-distill/run-1",
        "source": source,
        "teachers": names,
        "cases_hash": digest(menus_doc(cases)),
        "labels_hash": digest(labels.tolist()),
        "prompt_hash": digest(SYSTEM) if source == "local-models" else None,
        "settings": vars(cfg),
        "train_cases": len(learn),
        "test_cases": len(test),
        "test_uniform": float(np.mean(1 / holdout.legal.sum(axis=1))),
        "distilled_hash": save_team(out / "distilled.json", pupils),
        "distilled_agreement": metrics(),
        "before": evaluate(pupils, cfg.layouts, cfg.test_seed),
    }
    history = train(pupils, lessons, labels[:, learn], cfg.games, cfg.seed)
    save(out / "training.json", history)
    data.update(
        after=evaluate(pupils, cfg.layouts, cfg.test_seed),
        final_agreement=metrics(),
        trained_hash=save_team(out / "trained.json", pupils),
    )
    save(out / "report.json", data)
    return data
