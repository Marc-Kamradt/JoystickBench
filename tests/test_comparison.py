import pytest

from arena_distill.cli import main
from arena_distill.comparison import compare
from arena_distill.experiment import save_team
from arena_distill.league import evaluate
from arena_distill.policy import Policy
from arena_distill.schema import read


def test_identical_checkpoints_have_zero_delta():
    team = [Policy.new(i) for i in range(5)]
    result = compare(team, team, 4, 22)
    for row in result["students"]:
        assert row["before"] == row["after"]
        assert row["gained"] == row["lost"] == row["delta"] == 0
        assert row["interval95"] == [0, 0]
        assert row["by_layout"] == result["reference"]


def test_paired_cli_changes_one_student_at_a_time(tmp_path):
    base = [Policy.new(i) for i in range(5)]
    changed = [Policy.new(i + 7) for i in range(5)]
    a, b, out = (tmp_path / name for name in ("a.json", "b.json", "out.json"))
    save_team(a, base)
    save_team(b, changed)
    args = ["compare", str(a), str(b), "--layouts", "3", "--seed", "99", "--out", str(out)]
    assert main(args) == 0
    data = read(out)
    assert data["games_per_lineup"] == 15
    assert data["reference"] == evaluate(base, 3, 99)["by_layout"]
    for i, row in enumerate(data["students"]):
        lineup = base.copy()
        lineup[i] = changed[i]
        expected = evaluate(lineup, 3, 99)
        assert row["by_layout"] == expected["by_layout"]
        assert row["after"] == expected["wins"][i]
        assert row["after"] - row["before"] == row["gained"] - row["lost"]
        assert row["delta"] == (row["after"] - row["before"]) / 15
    with pytest.raises(SystemExit):
        main(args)


def test_one_layout_has_no_interval_and_invalid_sizes_fail():
    team = [Policy.new(i) for i in range(5)]
    assert all(r["interval95"] is None for r in compare(team, team, 1, 0)["students"])
    with pytest.raises(ValueError):
        compare(team, team, 0, 21)
    with pytest.raises(ValueError):
        compare(team[:-1], team, 1, 21)
