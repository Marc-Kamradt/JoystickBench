import pytest

from arena_distill.cli import main
from arena_distill.options import path_menu
from arena_distill.scenarios import from_trace
from arena_distill.schema import Intent, Option, canonical, parse_cases, read

HOLD = {"reason": "hold", "risk": 0.1, "distance": 0, "free": 2}


def test_trace_sampling_drops_mirrors_forced_moves_and_identity(tmp_path):
    lines = []
    for steps in range(1, 7):
        other = dict(HOLD, reason="item", distance=steps, target="private")
        lines.append(
            canonical(
                {
                    "choices": {
                        "green": [HOLD, other],
                        "blue": [other, HOLD],
                        "red": [HOLD],
                        "yellow": [HOLD, HOLD],
                    },
                    "winner": "green",
                }
            )
        )
    expected = from_trace(lines, 6, 31052)
    assert expected == from_trace(reversed(lines), 6, 31052)
    with pytest.raises(ValueError, match="Not enough"):
        from_trace(lines, 7, 0)
    trace, dest = tmp_path / "input.jsonl", tmp_path / "bank.json"
    trace.write_text("\n".join(lines), encoding="utf-8")
    main(["cases", str(dest), "--trace", str(trace), "--count", "6"])
    assert parse_cases(read(dest)) == expected
    assert len(expected) == 8
    for secret in ("private", "blue", "green", "winner"):
        assert secret not in dest.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "bad",
    [
        {"reason": "guess"},
        {"risk": True},
        {"risk": -0.5},
        {"risk": 1.01},
        {"risk": None},
        {"distance": False},
        {"distance": -1},
        {"free": 5},
        {"free": "1"},
    ],
)
def test_bad_candidate_is_rejected(bad):
    with pytest.raises(ValueError):
        path_menu([HOLD | bad])


def test_live_menu_order_and_rounding():
    assert path_menu([dict(HOLD, reason="pressure", distance=12, risk=0.407), HOLD]) == (
        Option(Intent.ATTACK, 2, 8, 41),
        Option(Intent.WAIT, 2, 0, 10),
    )


@pytest.mark.parametrize(
    "choices", [None, {}, {"choices": {"a": 4}}, {"choices": {"a": [None]}}, {"choices": {"a": []}}]
)
def test_invalid_trace(choices):
    with pytest.raises(ValueError):
        from_trace([canonical(choices)], 1, 22)
    with pytest.raises(ValueError):
        from_trace([], 0, 22)
