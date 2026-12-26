import pytest

from arena_distill.cli import main
from arena_distill.experiment import save_team
from arena_distill.live import Controller
from arena_distill.policy import Policy
from arena_distill.replay import replay, request
from arena_distill.scenarios import practice
from arena_distill.schema import canonical, decode, menus_doc


def test_replay_roundtrip_and_tamper_detection(tmp_path, capsys):
    team = [Policy.new(i) for i in range(5)]
    weights = tmp_path / "weights.json"
    save_team(weights, team)
    menus = list(practice(5, 23))
    menus[0] = menus[0][:1]
    ctl = Controller(team, rotation=4, temperature=0.65, seed=3)
    records = [
        dict(
            frame=frame,
            menus=menus_doc(tuple(menus)),
            indices=list(ctl.choose(frame, tuple(menus)).indices),
        )
        for frame in (0, 3, 7)
    ]
    log = tmp_path / "log.jsonl"
    log.write_text("\n".join(map(canonical, records)), encoding="utf-8")
    main(
        [
            "replay",
            str(weights),
            str(log),
            "--rotation",
            "4",
            "--temperature",
            "0.65",
            "--seed",
            "3",
        ]
    )
    assert decode(capsys.readouterr().out) == {"frames": 3, "seats": 15, "distinct": 12}
    for invalid in [True, 1]:
        records[-1]["indices"][0] = invalid
        with pytest.raises(ValueError, match="frame 7"):
            replay(Controller(team, rotation=4, temperature=0.65, seed=3), map(canonical, records))
    with pytest.raises(ValueError, match="Empty"):
        replay(Controller(team), [])


@pytest.mark.parametrize(
    "bad", [None, {"frame": True}, {"frame": 0, "menus": []}, {"frame": 0, "menus": [None] * 5}]
)
def test_bad_request(bad):
    with pytest.raises(ValueError):
        request(bad)
