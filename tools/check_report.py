"""Recalculate the score table and grouped intervals from the published CSV."""

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

SITE = Path(__file__).resolve().parents[1] / "site"
HEADER = [
    "match",
    "seed",
    "rotation",
    "winner",
    "elapsed_100us",
    "frames",
    "ticks",
    "distinct",
    "network_p95_us",
    "step_p95_us",
    "over_budget",
    "paced",
    *(f"fire_{i}" for i in range(5)),
    *(f"active_{i}" for i in range(5)),
    "same_positions",
]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def verify(rows: list[list[int]], students: list[dict[str, Any]]) -> list[int]:
    """Group by selection seed and keep all five seat assignments together."""
    require(len(rows) == 250 and len(students) == 5, "Incomplete tournament")
    for n, row in enumerate(rows):
        seed, rotation = divmod(n, 5)
        require(
            len(row) == len(HEADER) and row[:3] == [n + 1, 7763 + seed, rotation],
            "Unexpected schedule",
        )
        require(-1 <= row[3] < 5 and min(row[4:]) >= 0, "Invalid winner or negative count")
        require(row[11] == int(n < 30), "Mismatched clock mode")
        require(row[5] > 0 and row[6] > 0 and row[7] <= row[6] * 5, "Invalid observation count")
        require(row[10] <= row[6] and max(row[12:17]) <= row[6], "Invalid command count")
        require(max(row[17:22]) <= row[5], "Invalid active input count")
        require(0 < row[22] <= row[5], "Invalid constant position count")
        expected = (row[5] - 1) * 2048 / 121673
        require(abs(expected - row[4] / 10000) < 0.00006, "Timestamps and frame count disagree")

    outcomes = np.array([row[3] for row in rows]).reshape(-1, 5)
    scores = np.column_stack([(outcomes == i).mean(axis=1) for i in range(5)])
    rng = np.random.default_rng(5509)
    samples = scores[rng.integers(50, size=(10000, 50))].mean(axis=1)
    intervals = np.quantile(samples, [0.025, 0.975], axis=0).T
    for student, interval in zip(students, intervals, strict=True):
        expected_interval = [round(float(p) * 100, 2) for p in interval]
        require(student["estimate"] == expected_interval, "Interval mismatch")
    return [int(np.count_nonzero(outcomes == i)) for i in (0, 1, 2, 3, 4, -1)]


def verify_excerpt(samples: list[list[Any]]) -> None:
    """Check the selected command sequence and the two events in the report."""
    require(len(samples) == 61, "Unexpected input excerpt length")
    previous = 4282
    for sample in samples:
        require(len(sample) == 6 and type(sample[0]) is int, "Expected frame and five inputs")
        require(0 < sample[0] - previous <= 4, "Unexpected frame sequence")
        require(all(k in ("-", "U", "D", "L", "R", "F") for k in sample[1:]), "Unknown command")
        previous = sample[0]
    fire = [(s[0], k) for s in samples for k, cmd in enumerate(s[1:]) if cmd == "F"]
    require(fire == [(4366, 4), (4437, 2)], "Input events differ from the report")


def verify_highlights(rows: list[list[int]]) -> None:
    """Validate the comparisons called out in the report against all rows."""
    flagged = [r for r in rows if (r[22] - 1) * 2048 >= 30 * 121673]
    require(len(flagged) == 10 and all(r[3] == -1 for r in flagged), "Check position outliers")
    require(rows[218][22] == max(r[22] for r in rows) == 14030, "Check match 219 duration")
    fires = sorted(r[12 + (3 + r[2]) % 5] for r in rows)
    require(fires[-2:] == [38, 1049] and rows[218][13] == 1049, "Check fire counts")
    require(fires[124] + fires[125] == 28, "Check median fire count")


def main() -> None:
    with (SITE / "games.csv").open(encoding="utf-8", newline="") as stream:
        table = csv.reader(stream)
        require(next(table) == HEADER, "Unexpected columns")
        rows = [list(map(int, row)) for row in table]
    text = (SITE / "data.js").read_text(encoding="utf-8").strip()
    prefix = "window.ARENA = "
    require(text.startswith(prefix) and text.endswith(";"), "Unexpected report format")
    data = json.loads(text[len(prefix) : -1])
    require(data["rows"] == rows, "The website and CSV differ")
    counts = verify(rows, data["students"])
    verify_excerpt(data["excerpt"])
    verify_highlights(rows)
    require(counts == [30, 15, 31, 43, 36, 95], "Published totals differ")
    print("Wins by student and draws", counts)


if __name__ == "__main__":
    main()
