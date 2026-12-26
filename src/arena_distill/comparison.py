"""Evaluate one student update at a time against four frozen opponents."""

from typing import Any

import numpy as np

from .league import evaluate
from .policy import Policy
from .schema import SEATS


def compare(
    reference: list[Policy], trained: list[Policy], layouts: int, seed: int
) -> dict[str, Any]:
    """Pair the same board and seat across both treatments.

    Each board owns all its rotations. The percentile interval resamples those
    clusters, never individual matches. It does not cover training-seed variance.
    """
    if len(reference) != SEATS or len(trained) != SEATS:
        raise ValueError("Both checkpoints must contain five policies")
    if not 1 <= layouts <= 10_000 or not 0 <= seed < 2**32:
        raise ValueError("Check layout count and seed")
    base = evaluate(reference, layouts, seed)
    baseline = np.asarray(base["by_layout"])
    students = []
    for i, net in enumerate(trained):
        trial = reference.copy()
        trial[i] = net
        new = evaluate(trial, layouts, seed)
        wins = np.asarray(new["by_layout"]) == i
        original = baseline == i
        delta = wins.mean(1) - original.mean(1)
        rng = np.random.default_rng(seed)
        # Chunk draws so memory stays bounded even for large leagues.
        bootstrap = np.concatenate(
            [rng.choice(delta, size=(100, layouts)).mean(1) for _ in range(20)]
        )
        students.append(
            {
                "student": i,
                "before": int(original.sum()),
                "after": int(wins.sum()),
                "gained": int((wins & ~original).sum()),
                "lost": int((original & ~wins).sum()),
                "delta": int(wins.sum() - original.sum()) / wins.size,
                "interval95": np.quantile(bootstrap, [0.025, 0.975]).tolist()
                if layouts >= 2
                else None,
                "by_layout": new["by_layout"],
            }
        )
    return {
        "schema": "arena-distill/comparison-1",
        "first_seed": seed,
        "layouts": layouts,
        "games_per_lineup": layouts * SEATS,
        "reference": base["by_layout"],
        "students": students,
    }
