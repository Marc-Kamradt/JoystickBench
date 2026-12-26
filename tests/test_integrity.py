import pytest

from arena_distill import schema
from arena_distill.experiment import Settings, load_teachers, load_team
from arena_distill.policy import Policy
from arena_distill.scenarios import practice
from arena_distill.schema import read, save


def test_failed_replace_preserves_previous_file(tmp_path, monkeypatch):
    dest = tmp_path / "out.json"
    save(dest, [42])

    def fail(source, target):
        raise OSError("File locked")

    monkeypatch.setattr(schema.os, "replace", fail)
    with pytest.raises(OSError):
        save(dest, [0])
    assert read(dest) == [42]
    assert list(tmp_path.iterdir()) == [dest]


@pytest.mark.parametrize(
    "data", [None, [], {"schema": "arena-distill/team-1", "students": [[]] * 5}]
)
def test_bad_team_is_rejected(tmp_path, data):
    dest = tmp_path / "team.json"
    save(dest, data)
    with pytest.raises(ValueError):
        load_team(dest)


@pytest.mark.parametrize("bad", [None, "0.2", True, 101])
def test_malformed_numeric_weights_fail(bad):
    data = Policy.new(5).export()
    data["weights"][1][0] = bad
    with pytest.raises(ValueError):
        Policy.restore(data)


@pytest.mark.parametrize("bad", [{"model": " "}, {"backend": "other"}, {"batch_size": True}])
def test_teacher_header_requires_valid_metadata(tmp_path, bad):
    dest = tmp_path / "teacher.json"
    save(dest, {"teacher": {"model": "demo", "backend": "vllm", "batch_size": 12} | bad})
    with pytest.raises(ValueError):
        load_teachers(practice(3, 14), [dest] * 5)


def test_partial_rotation_cannot_enter_training():
    with pytest.raises(ValueError):
        Settings(games=24)
