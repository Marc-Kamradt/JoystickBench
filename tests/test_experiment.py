import io
import sys

import pytest

from arena_distill.cli import main
from arena_distill.experiment import Settings, experiment, load_team, scripted
from arena_distill.scenarios import practice
from arena_distill.schema import canonical, decode, digest, menus_doc, read
from arena_distill.teachers import Teacher


def test_reproducible_training_and_isolated_holdout(tmp_path):
    cases = practice(80, 100)
    cfg = Settings(games=25, layouts=6, epochs=8)
    reports = []
    for run in ("first", "second"):
        out = tmp_path / run
        result = experiment(cases, *scripted(cases), cfg, out, source="scripted")
        reports.append(result)
        assert result["distilled_hash"] == digest(read(out / "distilled.json"))
        assert result["trained_hash"] == digest(read(out / "trained.json"))
        assert len(load_team(out / "trained.json")) == 5
        assert result["distilled_hash"] != result["trained_hash"]
        assert result["test_cases"] == 16 and result["train_cases"] == 64
        assert (
            result["before"]["first_seed"] == result["after"]["first_seed"] > cfg.seed + cfg.games
        )
        assert sum(row["games"] for row in read(out / "training.json")) == 25
    assert reports[0] == reports[1]
    with pytest.raises(FileExistsError):
        experiment(cases, *scripted(cases), cfg, tmp_path / "first", source="scripted")


def test_cli_train_benchmark_and_stream(tmp_path, monkeypatch, capsys):
    bank = tmp_path / "bank.json"
    assert main(["cases", str(bank), "--count", "40"]) == 0
    monkeypatch.setattr(Teacher, "query", lambda self, cases: [0] * len(cases))
    paths = []
    for i in range(5):
        dest = tmp_path / f"set{i}.json"
        main(
            [
                "collect",
                str(bank),
                str(dest),
                "--backend",
                "ollama",
                "--port",
                "80",
                "--model",
                f"t{i}",
            ]
        )
        paths.append(str(dest))
    folder = tmp_path / "test"
    main(
        [
            "train",
            str(bank),
            *paths,
            "--out",
            str(folder),
            "--layouts",
            "1",
            "--games",
            "5",
            "--epochs",
            "2",
        ]
    )
    model = str(folder / "trained.json")
    dest = tmp_path / "result.json"
    main(["evaluate", model, "--layouts", "3", "--out", str(dest)])
    assert read(dest)["games"] == 15
    capsys.readouterr()
    menus = practice(5, 2345)
    line = canonical(dict(frame=1, menus=menus_doc(menus)))
    monkeypatch.setattr(sys, "stdin", io.StringIO(line + "\n"))
    main(["serve", model, "--rotation", "1"])
    answer = decode(capsys.readouterr().out)
    assert answer["students"] == [4, 0, 1, 2, 3]
    assert len(answer["indices"]) == 5
    with pytest.raises(SystemExit):
        main(["cases", str(bank), "--count", "40"])


def test_demo_offline(tmp_path, monkeypatch):
    def offline(*args):
        pytest.fail("A demo tried to use a model service")

    monkeypatch.setattr(Teacher, "query", offline)
    main(
        ["demo", "--out", str(tmp_path / "demo"), "--games", "0", "--layouts", "1", "--epochs", "2"]
    )
    report = read(tmp_path / "demo" / "report.json")
    assert report["source"] == "scripted" and report["before"] == report["after"]
