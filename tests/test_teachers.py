import pytest

from arena_distill import teachers
from arena_distill.experiment import load_teachers
from arena_distill.scenarios import practice
from arena_distill.schema import canonical, decode, read, save
from arena_distill.teachers import Teacher, collect, prompt, selections


@pytest.mark.parametrize(
    "bad",
    [{"0": 0}, {"0": False, "1": 1}, {"0": -1, "1": 1}, {"0": 1, "1": 8}, {"0": 0, "1": 1, "2": 0}],
)
def test_invalid_moves_are_never_filled_in(bad):
    with pytest.raises(ValueError):
        selections(practice(2, 7), bad)


def test_duplicate_json_and_nonfinite_numbers_are_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        decode('{"a":1,"a":2}')
    with pytest.raises(ValueError):
        decode('{"a":NaN}')


@pytest.mark.parametrize("backend", ["ollama", "llamacpp", "vllm"])
def test_same_messages_loopback_and_schema(monkeypatch, backend):
    cases = practice(4, 17)
    chosen = {"0": 0, "1": 1, "2": 0, "3": 1}

    class Connection:
        status = 200
        closed = False

        def __init__(self, host, port, timeout):
            assert host == "127.0.0.1" and port == 18000 and timeout > 0

        def request(self, method, path, raw, headers):
            payload = decode(raw)
            assert method == "POST"
            assert set(headers) == {"Content-Type"}
            assert payload["messages"] == prompt(cases)[0]
            assert payload["model"] == "teacher"
            if backend == "ollama":
                assert path == "/api/chat" and payload["format"] == prompt(cases)[1]
            else:
                assert path == "/v1/chat/completions"
                assert payload["response_format"]["json_schema"]["schema"] == prompt(cases)[1]

        def getresponse(self):
            return self

        def read(self, limit):
            msg = {"content": canonical(chosen)}
            return canonical(
                dict(model="teacher", done=True, message=msg, choices=[{"message": msg}])
            ).encode()

        def close(self):
            Connection.closed = True

    monkeypatch.setattr(teachers, "HTTPConnection", Connection)
    teacher = Teacher("teacher", backend, 18000)
    assert teacher.query(cases) == [0, 1, 0, 1]
    assert Connection.closed
    Connection.status = 307
    with pytest.raises(RuntimeError, match="307"):
        teacher.query(cases)


def test_atomic_checkpoint_and_paired_training(monkeypatch, tmp_path):
    cases = practice(29, 12)
    files = [tmp_path / f"{i}.json" for i in range(5)]
    seen = []

    def label(self, batch):
        seen.append(batch)
        if len(seen) == 2:
            raise TimeoutError
        return [1 for _ in batch]

    monkeypatch.setattr(Teacher, "query", label)
    with pytest.raises(TimeoutError):
        collect(cases, Teacher("t0", "ollama", 80), files[0])
    assert len(read(files[0])["choices"]) == 12
    for i, f in enumerate(files):
        collect(cases, Teacher(f"t{i}", "ollama", 80), f)
    assert seen[1] == seen[2]
    models, values = load_teachers(cases, files)
    assert values.shape == (5, 29) and values.min() == values.max() == 1
    assert len(set(models)) == 5
    with pytest.raises(ValueError):
        collect(cases, Teacher("other", "ollama", 80), files[0])
    with pytest.raises(ValueError):
        load_teachers(cases, [files[2]] * 5)
    with pytest.raises(ValueError):
        load_teachers(cases[::-1], files)
    checkpoint = read(files[4])
    checkpoint["choices"].pop()
    save(files[4], checkpoint)
    with pytest.raises(ValueError):
        load_teachers(cases, files)
    with pytest.raises(ValueError):
        collect(cases, Teacher("t4", "ollama", 80), files[4])
