"""Generate independent public practice questions with a fixed seed."""

import random
from collections.abc import Iterable

from .options import path_menu
from .schema import Cases, Intent, Menu, Option, decode


def practice(count: int, seed: int) -> Cases:
    if not 1 <= count <= 100_000:
        raise ValueError("Invalid scenario count")
    rng = random.Random(seed)
    cases: list[Menu] = []
    seen = set()
    while len(cases) < count:
        tags = rng.sample(list(Intent), rng.randint(2, 4))
        if rng.random() < 0.45 and Intent.ATTACK not in tags:
            tags[rng.randrange(len(tags))] = Intent.ATTACK
        row = []
        for tag in tags:
            exits = rng.randrange(1, 5)
            steps = 0 if tag in (Intent.COVER, Intent.WAIT) else rng.randint(1, 5)
            risk = min(
                100,
                (4 - exits) * 11
                + rng.randint(0, 39)
                + int(tag in (Intent.ATTACK, Intent.CLEAR)) * 10,
            )
            row.append(Option(tag, exits, steps, risk))
        key = tuple(sorted(row))
        if key not in seen:
            cases.append(tuple(row))
            seen.add(key)
    return tuple(cases)


def from_trace(lines: Iterable[str], count: int, seed: int) -> Cases:
    """Remove forced decisions, seat IDs, outcome labels and candidate ordering."""
    if not 1 <= count <= 100_000:
        raise ValueError("Invalid trace sample size")
    unique: set[Menu] = set()
    for line in lines:
        packet = decode(line)
        if not isinstance(packet, dict) or not isinstance(packet.get("choices"), dict):
            raise ValueError("Expected one choices object per line")
        for options in packet["choices"].values():
            if not isinstance(options, list):
                raise ValueError("Expected one to six candidate actions")
            menu = tuple(sorted(path_menu(options)))
            if len(menu) > 1 and len(set(menu)) == len(menu):
                unique.add(menu)
    if len(unique) < count:
        raise ValueError("Not enough unique decisions in trace")
    rng = random.Random(seed)
    selected = rng.sample(sorted(unique), count)
    menus = [tuple(rng.sample(menu, len(menu))) for menu in selected]
    # Include one generated question per three sampled trace decisions.
    menus.extend(practice(count // 3, 2051) if count >= 3 else ())
    rng.shuffle(menus)
    return tuple(menus)
