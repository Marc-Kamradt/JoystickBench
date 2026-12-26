"""Stable, bounded vocabulary shared by teachers, the simulator and live adapters."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, TypeAlias

SEATS = 5
ACTIONS = 6


class Intent(IntEnum):
    WAIT = 0
    COVER = 1
    EVADE = 2
    APPROACH = 3
    CLEAR = 4
    CHASE = 5
    ATTACK = 6
    COLLECT = 7
    ROAM = 8


FEATURES = len(Intent) + 3


@dataclass(frozen=True, slots=True, order=True)
class Option:
    """A legal action, described without seat, identity, ranking or future outcomes."""

    intent: Intent
    exits: int
    steps: int
    risk: int

    def __post_init__(self) -> None:
        if not isinstance(self.intent, Intent):
            raise ValueError("Unknown intent")
        for value, maximum in ((self.exits, 4), (self.steps, 8), (self.risk, 100)):
            if type(value) is not int or not 0 <= value <= maximum:
                raise ValueError(f"Expected an integer in [0, {maximum}]")

    def wire(self) -> list[str | int]:
        return [self.intent.name.lower(), self.exits, self.steps, self.risk]

    @classmethod
    def parse(cls, obj: object) -> Option:
        if not isinstance(obj, list) or len(obj) != 4 or not isinstance(obj[0], str):
            raise ValueError("Expected [intent, exits, steps, risk]")
        try:
            return cls(Intent[obj[0].upper()], *obj[1:])
        except KeyError as exc:
            raise ValueError("Unknown intent") from exc


Menu: TypeAlias = tuple[Option, ...]
Cases: TypeAlias = tuple[Menu, ...]


def canonical(obj: object) -> str:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True
    )


def digest(obj: object) -> str:
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    out = dict(items)
    if len(out) != len(items):
        raise ValueError("Duplicate JSON key")
    return out


def _bad_constant(value: str) -> None:
    raise ValueError(f"Non-finite number {value}")


def decode(data: str | bytes) -> Any:
    return json.loads(data, object_pairs_hook=_unique, parse_constant=_bad_constant)


def read(path: Path) -> Any:
    return decode(path.read_bytes())


def save(path: Path, obj: object) -> None:
    """Commit a complete JSON document with an atomic rename."""
    data = canonical(obj) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            out.write(data.encode())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def menus_doc(cases: Cases) -> list[list[list[str | int]]]:
    return [[o.wire() for o in menu] for menu in cases]


def parse_cases(obj: object) -> Cases:
    if not isinstance(obj, list) or not obj:
        raise ValueError("Expected a non-empty list of menus")
    cases = []
    seen = set()
    for row in obj:
        if not isinstance(row, list) or not 2 <= len(row) <= ACTIONS:
            raise ValueError("A training menu must have two to six choices")
        menu = tuple(Option.parse(o) for o in row)
        key = tuple(sorted(menu))
        if key in seen or len(set(menu)) != len(menu):
            raise ValueError("Duplicate menu or option")
        seen.add(key)
        cases.append(menu)
    return tuple(cases)
