<h1 align="center">JoystickBench</h1>

<p align="center">
  <a href="https://github.com/Marc-Kamradt/JoystickBench/actions/workflows/ci.yml?query=branch%3Amain"><img alt="Latest main build on Windows and Linux" src="https://github.com/Marc-Kamradt/JoystickBench/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
  <a href="pyproject.toml"><img alt="Python 3.11 or later" src="site/badges/python.svg"></a>
  <a href=".github/workflows/ci.yml"><img alt="Test coverage threshold of 95%" src="site/badges/coverage.svg"></a>
  <a href="site/games.csv"><img alt="250 recorded matches" src="site/badges/matches.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="site/badges/license.svg"></a>
</p>

<p align="center">
  <strong>Four joysticks. One keyboard. Five neural controllers with 336 parameters each.</strong><br>
  We trained them on decisions from five local language models, then played 250 matches of Dyna Blaster on an emulated Amiga.
</p>

<div align="center">

**[Download the dashboard](https://github.com/Marc-Kamradt/JoystickBench/archive/refs/heads/main.zip) · [Explore the CSV](site/games.csv) · [Run the CPU demo](#try-it-offline) · [Deutsch](docs/de.md)**

</div>

<a href="docs/field-notes.md">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="site/screens/cover.png">
    <img width="100%" src="site/screens/turnier.gif" alt="Five controllers in 250 matches. The Qwen 3.8 27B student led with 43 wins. Grey tiles mark the 95 draws.">
  </picture>
</a>

**Start with match 219.** Unzip the download, open `site/index.html` and click
**Partie 219 ansehen**. The black seat sent 1,049 fire commands. The game ended
in a draw. [Compare it with match 78](docs/field-notes.md) directly on GitHub.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="site/screens/paths.gif"><picture><source media="(prefers-reduced-motion: reduce)" srcset="site/screens/paths.png"><img width="100%" src="site/screens/paths.gif" alt="Ten seconds of measured positions in match 4. Rings represent 17 fire inputs."></picture></a>
      <br><strong>Follow the inputs</strong><br>Ten seconds of measured positions in match 4. <a href="site/screens/inputs.png">Read the controls →</a>
    </td>
    <td width="50%" valign="top">
      <a href="site/screens/training-study.png"><img width="100%" src="site/screens/training-study.png" alt="In the numerical arena, 12.22% to 38.62%. On the emulated Amiga, 4 of 25 wins at both checkpoints."></a>
      <br><strong>Ten times the training</strong><br>More wins in practice. Still four wins out of 25 on the Amiga. <a href="#does-longer-training-help">See the paired test →</a>
    </td>
  </tr>
</table>

<details>
<summary><strong>All charts and screenshots</strong> · 20 measurements, 250 results and two training studies</summary>

| Tournament | Controls and timing | Training |
| --- | --- | --- |
| [Final standings](site/screens/overview.png) | [Commands by seat](site/screens/inputs.png) | [Before and after self-play](site/screens/comparison.png) |
| [Wins and intervals](site/screens/charts.png) | [Match 219 and match 78](site/screens/outlier.png) | [Training duration](site/screens/learning.png) |
| [Starting positions](site/screens/controls.png) | [Decision latency](site/screens/analysis.png) | [Learning rates](site/screens/rates.png) |
| [All 20 measurements](site/screens/metrics.png) | [Position traces](site/screens/paths.png) | [Matched transfer](site/screens/transfer.png) |

[![All 20 measurements from the dashboard](site/screens/metrics.png)](site/screens/metrics.png)

</details>

## What can I reproduce?

| Start here | What you get |
| --- | --- |
| [Open the dashboard](site/README.md) | All 250 results, a match explorer and two training studies. German interface, runs offline. |
| [Check the numbers](docs/field-notes.md#check-the-numbers) | Recalculate the two longest unchanged position readings with Python's standard library. |
| [Train on a CPU](#try-it-offline) | Five scripted teachers, a small numerical arena and a deterministic input replay. |
| [Use local models](docs/experiment.md) | Collect fresh decisions using Ollama, vLLM or llama.cpp. |

The five **students** made the selections during play. A shared planner offered
candidate moves. Each student learned from one language model and practised
through self-play. The game host, media, teacher responses and trained
checkpoints remain private. The public code lets you train new controllers
and check the aggregate results. [How the host works](docs/live.md).

## Who won?

The student trained on **Qwen 3.8 27B** decisions won **43 of 250** matches.
In match 4 the Gemma 4 31B student won from the red seat. Its final
exchange with green is available in the dashboard's input replay.

| Student by teacher | Wins | Win rate | 95% interval | Fire commands |
| --- | ---: | ---: | ---: | ---: |
| Qwen 3.8 27B | 43 | 17.2% | 12.4–22.4% | 4,617 |
| Gemma 4 31B | 36 | 14.4% | 9.6–19.6% | 3,884 |
| Gemma 4 12B | 31 | 12.4% | 8.4–16.8% | 3,324 |
| Qwen 4 35B | 30 | 12.0% | 8.0–16.0% | 3,201 |
| Llama 3.1 8B | 15 | 6.0% | 3.6–8.4% | 2,102 |

**95 draws** are included in every denominator. Each network occupied each
seat 50 times. The intervals resample complete groups of five seat rotations.
The game setup, trained networks and planner stayed fixed. The private
Amiga copy has a modified startup sequence. Its equivalence to a retail
release has not been established. These results describe the five students
under one game setup. General LLM rankings are outside the scope of this test.

### Explore every match

Clone or download the repository and open [site/index.html](site/index.html)
locally in a browser. The German dashboard works offline. Select any tile
to see the five players, starting positions and fire commands. The
[CSV guide](site/README.md) explains every field and the uncertainty calculation.

### What happened in match 219?

The Qwen 3.8 27B student usually sent 14 fire commands per game (median).
In match 219 it sent 1,049. During 236 seconds with the same detected position,
the controller issued 1,032 of them. The next highest total for that student
was 38. The count measures controller inputs. A blocked move can still
register an input.

Ten matches had at least 30 seconds with unchanged detected positions.
All ten ended in draws and remain in the table. The available measurements
cannot isolate the cause among game state, perception and control.
[Compare the two longest intervals](docs/field-notes.md).

## How did the agents play?

1. **Teach.** Each local language model saw the same 480 menus and prompt.
   A separate neural network learned from 384 labels. We reserved 96 labels
   for comparing student and teacher choices.
2. **Train.** The five networks played 5,000 training games in a separate,
   numerical survival environment. Each network has just 336 parameters.
3. **Transfer.** A private host read the emulated display, proposed legal moves
   and translated selected indices into four joystick inputs and a keyboard.
   All students acted from the same observation at 15 Hz of emulated time.
4. **Verify.** We replayed 2,479,128 recorded frames and checked 3,023,435
   seat outputs. 805,170 offered at least two distinguishable feature vectors.
   A trophy visible across six consecutive frames identified the winner.
   A draw required a confirmed draw screen.

The first 30 matches were paced to a wall clock. For the other 220 matches
we removed inter-frame waits while preserving the game clock. The largest
per-match p95 for five network selections was 0.482 ms across the
clock-paced runs. Including observation, planning and logging, that figure
was 21.632 ms. 9 of 58,680 measured decision steps exceeded the
66.7 ms budget. This excludes emulator stepping.

## What did self-play change?

With four opponents held fixed, the Llama 3.1 8B student improved from
10 to 195 wins in 1,000 paired games. These were separate numerical
evaluation matches. The [pilot study](docs/benchmark.md) includes the
controls, all student results and the limits of this comparison.

### Does longer training help?

We repeated training five times and extended each run from 5,000 to 50,000 games.
The four comparison opponents stayed at the 5,000-game checkpoint of each
run. The Llama student improved in all five runs, from 611 wins to 1,931
across 5,000 paired tests (12.22% to 38.62%). The other four also improved on average.
[See all checkpoints](site/learning.csv) and [the design](site/README.md#training-duration).

**On the emulated Amiga**, we chose the Llama student from the original run
for an exploratory test. We replaced only that student and replayed 25 matched
conditions. Both versions won four times. Three
new wins offset three lost wins. This small, exploratory sample leaves
the transfer question open. [Read the selection and pairing rules](site/README.md#matched-transfer-follow-up).

[![Four wins at each checkpoint on the emulated Amiga, one win in common](site/screens/transfer.png)](site/screens/transfer.png)

### Can we tune each student?

We gave each student another 5,000 training games against four fixed opponents.
We used validation wins to select one of three learning rates for each
student. We then compared that choice with the same amount of training at
the default rate (0.009) on **3,000 fresh games per student and variant**.

| Student by teacher | Selected rate | Default wins | Selected wins | Difference |
| --- | ---: | ---: | ---: | ---: |
| Llama 3.1 8B | 0.018 | 471 | 748 | +277 |
| Gemma 4 31B | 0.018 | 287 | 362 | +75 |
| Gemma 4 12B | 0.003 | 386 | 412 | +26 |
| Qwen 3.8 27B | 0.003 | 409 | 432 | +23 |
| Qwen 4 35B | 0.009 | 280 | 280 | 0 |

Each row is a separate substitution. The Qwen 4 student kept the default
rate, so its two columns describe the same checkpoint in each run.
The Llama student gained 603 wins and lost 326 at matched starts.
Its win rate rose from 15.70% to 24.93%, with gains in all three runs.

**On the emulated Amiga**, the Llama student won 1 of 30 at the default
rate and 2 of 30 at the selected rate. The original 5,000-game student had
also won 2 of those 30 games. One extra win over the default offers little
evidence of transfer. The 60 additional games leave the tournament unchanged.

[Validation and test results](site/rates.csv) · [Paired emulator outcomes](site/rates-transfer.csv) · [Study design](site/README.md#individual-learning-rates)

## Try it offline

From a clean checkout with Python 3.11 or later, run the same short demo as CI.
The initial installation needs NumPy and the build tools. After installation
the demo runs locally on a CPU without game files, model servers or keys.

**Linux and macOS**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/arena-distill demo --out runs/first --games 25 --layouts 3
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\arena-distill.exe demo --out runs/first --games 25 --layouts 3
```

Look for `"source": "scripted"` in the output, followed by the before and
after scores. Open `runs/first/report.json` for the teacher comparison.
Use a fresh output directory for each run. The package and command retain
the name `arena-distill` for compatibility.

<details>
<summary><strong>Run the full demo, check the tournament and replay a decision stream</strong></summary>

Activate the environment with `source .venv/bin/activate` on Linux or macOS,
or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python tools/check_report.py
arena-distill demo --out runs/demo
arena-distill compare runs/demo/distilled.json runs/demo/trained.json --layouts 20 --out runs/paired.json
python examples/record.py runs/demo/trained.json runs/actions.jsonl
arena-distill replay runs/demo/trained.json runs/actions.jsonl --temperature 0.65 --seed 41
```

The check should report `[30, 15, 31, 43, 36, 95]` in teacher order with
draws last. The full demo trains for 500 games and runs two evaluations
of 100 games each. The replay covers 30 synthetic frames and 150 seat decisions.

</details>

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

## Help investigate a match

[Share a result](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=result.yml)
with a match number and a calculation, or
[propose the next experiment](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=experiment.yml).
One open question is which signal would separate a blocked player from a stale position reading.
Keep game media and private logs out of the report.

## Go further

- [Train with five local teachers](docs/experiment.md) using Ollama, vLLM or llama.cpp.
- [Connect a live host](docs/live.md) over standard input and output or the Python API.
- [Read the pilot results](docs/benchmark.md) for a worked comparison and its limits.
- [Cite this software](CITATION.cff) and include the commit you tested.
- [Run the development checks](CONTRIBUTING.md) or [report a vulnerability](SECURITY.md).

The project contains code, tests, documentation and numerical results. Supply your own model
servers and any external game integration. Recordings, proprietary media,
teacher outputs and trained checkpoints stay outside the distribution.

[MIT license](LICENSE) for the project code and original documentation. All external products and model identifiers belong to their respective owners. This independent experiment has no publisher affiliation.
