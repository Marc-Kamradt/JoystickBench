"""Collect paired hard labels from local model servers. No network access during training."""

from __future__ import annotations

from dataclasses import dataclass
from http.client import HTTPConnection
from pathlib import Path
from typing import Any, Literal

from .schema import Cases, canonical, decode, digest, menus_doc, read, save

SYSTEM = """You coach a five-player survival tournament. Be the last player alive.
Each numbered case is independent. Select ONE candidate per case, using its zero-based index.
Candidates are [intent, safe exits 0-4, steps 0-8, estimated risk 0-100].
High risk is costly. Avoid dead ends and imminent blasts. Use cover when appropriate.
Approach a barrier to open a path, clear it with a timed charge, collect useful items,
chase a rival or attack with a charge if you can escape. Seek a win rather than endless waiting.
All listed options are legal. You have no information about the future.
Respond only with a JSON object mapping every case identifier to its chosen integer index."""
LIMIT = 1_000_000


@dataclass(frozen=True)
class Teacher:
    model: str
    backend: Literal["ollama", "vllm", "llamacpp"]
    port: int

    def __post_init__(self) -> None:
        if (
            self.backend not in ("ollama", "vllm", "llamacpp")
            or type(self.port) is not int
            or not 1 <= self.port <= 65535
        ):
            raise ValueError("Invalid local teacher configuration")
        if (
            not isinstance(self.model, str)
            or not self.model.strip()
            or "cloud" in self.model.lower()
        ):
            raise ValueError("Provide a local model ID")

    def query(self, batch: Cases) -> list[int]:
        messages, schema = prompt(batch)
        data: dict[str, Any] = {"model": self.model, "messages": messages, "stream": False}
        if self.backend == "ollama":
            path = "/api/chat"
            data.update(
                format=schema,
                think=False,
                options={"temperature": 0, "num_predict": 640, "num_ctx": 4096, "seed": 137},
            )
        else:
            path = "/v1/chat/completions"
            data.update(
                temperature=0,
                seed=137,
                max_tokens=640,
                chat_template_kwargs={"enable_thinking": False},
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "choices", "strict": True, "schema": schema},
                },
            )
        con = HTTPConnection("127.0.0.1", self.port, timeout=420)
        try:
            con.request("POST", path, canonical(data), {"Content-Type": "application/json"})
            response = con.getresponse()
            if response.status != 200:
                raise RuntimeError(f"Local server rejected {self.model} (HTTP {response.status})")
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError("Response too large")
            parsed = decode(raw)
        finally:
            con.close()
        if not isinstance(parsed, dict) or parsed.get("model") != self.model:
            raise ValueError("Unexpected model in response")
        if self.backend == "ollama":
            if parsed.get("done") is not True:
                raise ValueError("Incomplete response")
            text = parsed["message"]["content"]
        else:
            text = parsed["choices"][0]["message"]["content"]
        return selections(batch, decode(text))


def prompt(batch: Cases) -> tuple[list[dict[str, str]], dict[str, Any]]:
    rows = {str(i): row for i, row in enumerate(menus_doc(batch))}
    schema = {
        "type": "object",
        "properties": {
            k: {"type": "integer", "enum": list(range(len(row)))} for k, row in rows.items()
        },
        "required": list(rows),
        "additionalProperties": False,
    }
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": canonical(rows)},
    ], schema


def selections(batch: Cases, obj: object) -> list[int]:
    if not isinstance(obj, dict) or set(obj) != {str(i) for i in range(len(batch))}:
        raise ValueError("Missing or unexpected case ID")
    choices = [obj[str(i)] for i in range(len(batch))]
    validate_choices(batch, choices)
    return choices


def validate_choices(cases: Cases, choices: object) -> None:
    if not isinstance(choices, list) or len(choices) != len(cases):
        raise ValueError("Label count mismatch")
    if any(
        type(x) is not int or not 0 <= x < len(menu) for x, menu in zip(choices, cases, strict=True)
    ):
        raise ValueError("Invalid teacher decision")


def collect(cases: Cases, teacher: Teacher, output: Path, *, batch_size: int = 12) -> None:
    """Resume only identical prompts, in order. Never manufacture missing decisions."""
    if not cases or not 1 <= batch_size <= 24:
        raise ValueError("Empty cases or invalid batch size")
    header = {
        "model": teacher.model,
        "backend": teacher.backend,
        "batch_size": batch_size,
        "system_hash": digest(SYSTEM),
        "cases_hash": digest(menus_doc(cases)),
    }
    completed: list[int] = []
    if output.exists():
        doc = read(output)
        if doc["teacher"] != header:
            raise ValueError("Output belongs to a different experiment")
        completed = doc["choices"]
        validate_choices(cases[: len(completed)], completed)
        if len(completed) > len(cases) or (
            len(completed) < len(cases) and len(completed) % batch_size
        ):
            raise ValueError("Partial batch in checkpoint")
    for start in range(len(completed), len(cases), batch_size):
        batch = cases[start : start + batch_size]
        picks = teacher.query(batch)
        validate_choices(batch, picks)
        completed.extend(picks)
        save(output, {"teacher": header, "choices": completed})
        print(f"{teacher.model} {len(completed)}/{len(cases)}", flush=True)
