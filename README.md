# Arena Distill

Can a small network learn useful real-time decisions from a language model?
Arena Distill gives five teachers the same situations, trains one independent
336-parameter network per teacher, and measures what changes after self-play.

Each network ranks legal actions supplied by a host. A single CPU process can
control all five seats. Teacher calls end before the first training match.

## Try it offline

From the repository root with Python 3.11 or newer, create an environment and
install the package. NumPy is the only runtime dependency.

```sh
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1
python -m pip install .
```

Run these commands in the activated environment. Use a fresh output directory
for each experiment.

```sh
arena-distill demo --out runs/demo
arena-distill compare runs/demo/distilled.json runs/demo/trained.json --layouts 20 --out runs/paired.json
python examples/record.py runs/demo/trained.json runs/actions.jsonl
arena-distill replay runs/demo/trained.json runs/actions.jsonl --temperature 0.65 --seed 41
```

The demo uses five deterministic **scripted teachers** and generated menus.
It runs 500 training matches and two evaluations of 100 matches each. It
requires no model server, credentials, game files, or GPU. The example records
a synthetic stream of 30 frames. Its replay should report 150 seat decisions.

## What to inspect

| Question | Evidence |
| --- | --- |
| Did the students learn their teachers' choices? | Held-out agreement and negative log likelihood in `report.json` |
| Did the lineup change after training? | Matched layouts and every cyclic seat assignment in `before` and `after` |
| Did one student improve against the original four opponents? | Individual substitutions, wins gained and lost, and paired intervals in `paired.json` |
| Can the controller reproduce a decision? | `replay` compares every selected index with a saved stream |
| How did training progress? | Per-cohort wins, draws and duration in `training.json` |

The bundled arena is an original numerical survival task. Its rules and the
host's legal-action filter shape what the students can learn. A win belongs to
a particular student, opponent set and environment. General model rankings
require additional evidence.

## Go further

- [Train with five local teachers](docs/experiment.md) using Ollama, vLLM or llama.cpp.
- [Connect a live host](docs/live.md) over standard input and output or the Python API.
- [Read the pilot results](docs/benchmark.md) for a worked comparison and its limits.
- [Run the development checks](CONTRIBUTING.md) or [report a vulnerability](SECURITY.md).

The release contains code, tests and documentation. Supply your own model
servers and any external game integration. Recordings, proprietary media,
teacher outputs and trained checkpoints stay outside the distribution.

[MIT license](LICENSE)
