"""On-policy updates and held-out evaluation with balanced starting seats."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from .arena import Arena
from .policy import Adam, Batch, Bool, Float, Int, Policy, likelihood_gradient
from .schema import SEATS


@dataclass(frozen=True)
class Trace:
    x: Float
    legal: Bool
    action: Int
    reward: Float
    active: Bool


def run(g: Arena, policies: list[Policy], rng: np.random.Generator | None = None) -> list[Trace]:
    """With a generator, sample and record. Otherwise evaluate greedily."""
    if len(policies) != SEATS:
        raise ValueError("Exactly five students are required")
    tape = []
    while not g.done.all():
        turn = g.observe()
        actions = np.empty_like(g.pos)
        for i, p in enumerate(policies):
            probs, _ = p.predict(Batch(turn.x[:, i], turn.legal[:, i]))
            if rng is None:
                actions[:, i] = probs.argmax(axis=1)
            else:
                cumulative = probs.cumsum(axis=1)
                cumulative[:, -1] = 1.0
                actions[:, i] = (cumulative <= rng.random((len(probs), 1))).sum(axis=1)
        active = g.alive & ~g.done[:, None]
        reward = g.step(turn, actions)
        if rng is not None:
            tape.append(Trace(turn.x, turn.legal, actions, reward, active))
    return tape


def update(tape: list[Trace], optimizers: list[Adam], lessons: Batch, labels: Int) -> None:
    """One gradient per cohort, with a small rehearsal term to retain teacher signals."""
    returns = np.stack([t.reward for t in tape])
    for i in range(len(tape) - 2, -1, -1):
        returns[i] += 0.97 * returns[i + 1]
    for i, opt in enumerate(optimizers):
        # Forced actions do not contribute a gradient or affect its normalization.
        pick = [t.active[:, i] & (t.legal[:, i].sum(1) > 1) for t in tape]
        keep = np.stack(pick)
        if not keep.any():
            continue
        batch = Batch(
            np.concatenate([t.x[k, i] for t, k in zip(tape, pick, strict=True)]),
            np.concatenate([t.legal[k, i] for t, k in zip(tape, pick, strict=True)]),
        )
        actions = np.concatenate([t.action[k, i] for t, k in zip(tape, pick, strict=True)])
        ret = returns[:, :, i][keep]
        adv = (ret - ret.mean()) / (ret.std() + 1e-8)
        pg = likelihood_gradient(opt.policy, batch, actions, adv)
        ce = likelihood_gradient(opt.policy, lessons, labels[i])
        opt.step((pg[0] + 0.10 * ce[0], pg[1] + 0.10 * ce[1], pg[2] + 0.10 * ce[2]))


def summarize(outcomes: Int, duration: Int) -> dict[str, Any]:
    wins = [int((outcomes == i).sum()) for i in range(SEATS)]
    return {
        "games": len(outcomes),
        "wins": wins,
        "draws": int((outcomes < 0).sum()),
        "win_rate": [w / len(outcomes) for w in wins],
        "mean_turns": float(duration.mean()),
    }


def train(
    policies: list[Policy], lessons: Batch, labels: Int, games: int, seed: int
) -> list[dict[str, Any]]:
    if games < 0 or games % SEATS:
        raise ValueError("Training games must be a nonnegative multiple of five")
    rng = np.random.default_rng(seed)
    optimizers = [Adam(p, 0.009) for p in policies]
    history = []
    for start in range(0, games, 100):
        count = min(100, games - start)
        # Each layout is played once from each cyclic seat assignment.
        seeds = np.repeat(np.arange(start // SEATS, (start + count) // SEATS) + seed, SEATS)
        g = Arena(seeds, np.arange(count) % SEATS)
        tape = run(g, policies, rng)
        update(tape, optimizers, lessons, labels)
        history.append(summarize(g.outcome(), g.duration))
    return history


def evaluate(policies: list[Policy], layouts: int, seed: int) -> dict[str, Any]:
    """One row per independent layout, with all five rotations recorded."""
    if layouts < 1:
        raise ValueError("Evaluation needs at least one layout")
    outcomes = []
    duration = []
    for start in range(0, layouts, 40):
        ids = np.arange(start, min(start + 40, layouts)) + seed
        boards = np.repeat(ids, SEATS)
        g = Arena(boards, np.arange(len(boards)) % SEATS)
        run(g, policies)
        outcomes.append(g.outcome())
        duration.append(g.duration)
    result = np.concatenate(outcomes)
    matrix = result.reshape(layouts, SEATS)
    summary = summarize(result, np.concatenate(duration))
    summary.update(
        first_seed=seed,
        layouts=layouts,
        by_layout=matrix.tolist(),
        wins_by_start=[
            [
                int(((result == i) & ((i + np.arange(result.size)) % SEATS == j)).sum())
                for j in range(SEATS)
            ]
            for i in range(SEATS)
        ],
    )
    return summary
