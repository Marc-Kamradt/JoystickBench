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
    longest = sorted(rows, key=lambda r: r[22], reverse=True)[:2]
    require(
        [(r[0], r[22], sum(r[12:17])) for r in longest] == [(219, 14030, 1090), (78, 13912, 48)],
        "Check paired diagnostic matches",
    )
    fires = sorted(r[12 + (3 + r[2]) % 5] for r in rows)
    require(fires[-2:] == [38, 1049] and rows[218][13] == 1049, "Check fire counts")
    require(fires[124] + fires[125] == 28, "Check median fire count")


def verify_learning(learning: list[list[int]]) -> None:
    """Check all paired self-play runs and their offline dashboard copy."""
    with (SITE / "learning.csv").open(encoding="utf-8", newline="") as stream:
        table = csv.reader(stream)
        header = ["train_seed", "layout_seed", "games", *(f"wins_{i}" for i in range(5))]
        require(next(table) == header, "Unexpected training columns")
        rows = [list(map(int, row)) for row in table]
    require(rows == learning and len(rows) == 20, "Training series differ")
    for idx, row in enumerate(rows):
        run, budget = divmod(idx, 4)
        counts = (5000, 10000, 25000, 50000)
        expected = [73 + 20000 * run, 7000073 + 1000 * run, counts[budget]]
        require(len(row) == len(header) and row[:3] == expected, "Training schedule differs")
        require(all(0 <= n <= 1000 for n in row[3:]), "Training count out of range")
    totals = np.array(rows)[:, 3:].reshape(5, 4, 5)
    require(bool(np.all(totals[:, 3, 1] > totals[:, 0, 1])), "Check individual training gains")
    require(totals.sum(axis=0)[:, 1].tolist() == [611, 875, 1443, 1931], "Check longer runs")


def verify_transfer(transfer: list[list[int]], rows: list[list[int]]) -> None:
    blocks = np.random.default_rng(20261226).choice(np.arange(7, 51), size=5, replace=False)
    ids = [5 * (int(b) - 1) + i for b in sorted(blocks) for i in range(1, 6)]
    require([n for n, _ in transfer] == ids, "Unpaired follow-up")
    require(all(-1 <= w < 5 for _, w in transfer), "Invalid follow-up result")
    original = {n for n in ids if rows[n - 1][3] == 1}
    after = {n for n, w in transfer if w == 1}
    require(len(original) == len(after) == 4 and len(original & after) == 1, "Follow-up differs")


def read_counts(filename: str, header: str) -> list[list[int]]:
    with (SITE / filename).open(encoding="utf-8", newline="") as stream:
        table = csv.reader(stream)
        columns = header.split(",")
        require(next(table) == columns, "Unexpected columns in " + filename)
        rows = [list(map(int, row)) for row in table]
    require(all(len(row) == len(columns) for row in rows), "Incomplete row in " + filename)
    return rows


def verify_rates(rows: list[list[int]]) -> None:
    """Reconstruct validation selection and paired differences for all students."""
    require(len(rows) == 15, "Expected three runs for each student")
    targets = [(280, 280), (471, 748), (386, 412), (409, 432), (287, 362)]
    for student, expected in enumerate(targets):
        block = rows[3 * student : 3 * student + 3]
        scores = [sum(row[j] for row in block) for j in (4, 5, 6)]
        rate = (9, 3, 18)[scores.index(max(scores))]
        for repeat, row in enumerate(block):
            seed = 26122600 + repeat * 100000
            require(row[:4] == [student, seed, seed + 40000, seed + 70000], "Rate schedule")
            require(all(0 <= n <= 500 for n in row[4:7]), "Validation count")
            require(row[7] == rate, "Selection differs from validation winner")
            require(all(0 <= n <= 1000 for n in row[8:]), "Test count")
            _, control, trial, gained, lost, draw_control, draw_trial = row[8:]
            require(control + draw_control <= 1000 and trial + draw_trial <= 1000, "Draw count")
            require(trial - control == gained - lost, "Unpaired gain")
            require(lost <= control and gained <= 1000 - control, "Impossible paired counts")
            if rate == 9:
                require(gained == lost == 0 and draw_control == draw_trial, "Unequal controls")
        totals = (sum(r[9] for r in block), sum(r[10] for r in block))
        require(totals == expected, "Reported test wins differ")


def verify_rate_pairs(
    pairs: list[list[int]], tournament: list[list[int]], prior: list[list[int]]
) -> None:
    excluded = {(match - 1) // 5 + 1 for match, _ in prior}
    eligible = sorted(set(range(7, 51)) - excluded)
    blocks = np.random.default_rng(20261227).choice(eligible, size=6, replace=False)
    require(len(pairs) == 30, "Incomplete rate comparison")
    for j, (match, seed, original, control, trial) in enumerate(pairs):
        require(match == 5 * (int(blocks[j // 5]) - 1) + j % 5 + 1, "Rate pairing schedule")
        require(seed == 26122600 + (j // 10) * 100000, "Wrong training repeat")
        require(original == tournament[match - 1][3], "Mismatched reference result")
        require(-1 <= control < 5 and -1 <= trial < 5, "Invalid winner")
    wins = [{p[0] for p in pairs if p[col] == 1} for col in (2, 3, 4)]
    require(wins == [{42, 76}, {77}, {77, 178}], "Rate transfer results differ")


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
    verify_learning(data["learning"])
    verify_transfer(data["transfer"], rows)
    rates = read_counts(
        "rates.csv",
        "student,train_seed,validation_seed,test_seed,valid_009,valid_003,valid_018,"
        "chosen_milli,wins_5000,wins_009,wins_chosen,gained,lost,draws_009,draws_chosen",
    )
    verify_rates(rates)
    pairs = read_counts("rates-transfer.csv", "match,train_seed,winner_5000,winner_009,winner_018")
    verify_rate_pairs(pairs, rows, data["transfer"])
    require(counts == [30, 15, 31, 43, 36, 95], "Published totals differ")
    print("Wins by student and draws", counts)


if __name__ == "__main__":
    main()
