<a href="site/screens/overview.png">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="site/screens/cover.png">
    <img width="100%" src="site/screens/turnier.gif" alt="Arena Distill. Five neural networks on one emulated Amiga. Qwen 3.8 27B leads with 43 wins in 250 games. Each coloured tile is one result, grey means a draw.">
  </picture>
</a>

<div align="center">

**[Download the dashboard](https://github.com/Marc-Kamradt/arena-distill/archive/refs/heads/main.zip) · [250 results](site/games.csv) · [20 charts](site/screens/metrics.png) · [Training results](#can-we-tune-each-student) · [Run the demo](#try-it-offline)**

Unzip and open `site/index.html` in your browser. The entire dashboard runs offline.

</div>

<a href="site/screens/paths.gif">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="site/screens/paths.png">
    <img width="100%" src="site/screens/paths.gif" alt="Ten seconds of measured player positions and inputs from game four. The rings mark the 17 recorded fire commands.">
  </picture>
</a>

[![Ten times the training. The Llama student rose from 12.22% to 38.62% in the numerical arena. Both checkpoints won four of 25 matched games on the emulated Amiga.](site/screens/training-study.png)](site/screens/training-study.png)

[![Tuning each student separately. With an equal training budget, the Llama student won 748 games instead of 471 in 3,000 held-out numerical tests.](site/screens/rates.png)](site/screens/rates.png)

[![Tournament screenshots showing all five win trajectories, match durations, 95% intervals and teacher agreement](site/screens/charts.png)](site/screens/charts.png)

[![All 20 measurements from the dashboard, including network latency, decisions and inputs by seat](site/screens/metrics.png)](site/screens/metrics.png)

[![Longer training against four fixed opponents. Five repetitions at four training budgets in the numerical arena.](site/screens/learning.png)](site/screens/learning.png)

<table>
  <tr>
    <td width="50%" valign="top"><a href="site/screens/inputs.png"><img src="site/screens/inputs.png" alt="Input replay for match 4"></a><br><b>Match 4</b> · Green fires. Red fires 71 frames later.</td>
    <td width="50%" valign="top"><a href="site/screens/outlier.png"><img src="site/screens/outlier.png" alt="Ten long stretches of unchanged position readings"></a><br><b>Match 219</b> · 1,049 fire commands and a draw.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="site/screens/controls.png"><img src="site/screens/controls.png" alt="Match explorer and heatmap by starting seat"></a><br><b>Starting seats</b> · Red won 45 times and white won 24.</td>
    <td width="50%" valign="top"><a href="site/screens/analysis.png"><img src="site/screens/analysis.png" alt="Timing, choice counts and fire commands"></a><br><b>Real time</b> · 9 of 58,680 timed decisions ran over budget.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="site/screens/comparison.png"><img src="site/screens/comparison.png" alt="Before and after self-play against four fixed opponents"></a><br><b>Training</b> · The biggest gain came from the last-place finisher.</td>
    <td width="50%" valign="top"><a href="site/screens/overview.png"><img src="site/screens/overview.png" alt="Dashboard with the final standings"></a><br><b>Final standings</b> · 155 wins and 95 draws.</td>
  </tr>
</table>

# Arena Distill

**Four joysticks, one keyboard, five neural networks.** We asked five local
language models to choose moves in the same 480 situations. Their answers
trained five small controllers. Each used just 336 parameters to choose
among moves proposed by a shared planner in Dyna Blaster on an emulated Amiga.

[Read the data guide](site/README.md) · [Inspect the experiment](docs/experiment.md) · [Connect a host](docs/live.md)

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
release has not been established. These outcomes
describe a single experiment. They do not measure general language model ability.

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

## How did the agents play in real time?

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

In a second study we ran self-play five times, continuing to 50,000 games.
The four comparison opponents stayed at the 5,000-game checkpoint of each
run. The Llama student improved in all five runs, from 611 wins to 1,931
across 5,000 paired tests. The other four also improved on average.
[See all checkpoints](site/learning.csv) and [the design](site/README.md#training-duration).

**The emulator told a different story.** We replaced only the Llama student
and replayed 25 matched conditions. Both versions won four times. Three
new wins offset three lost wins. This small, exploratory sample leaves
the transfer question open.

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

The project contains code, tests, documentation and numerical results. Supply your own model
servers and any external game integration. Recordings, proprietary media,
teacher outputs and trained checkpoints stay outside the distribution.

[MIT license](LICENSE) for the project code and original documentation. All external products and model identifiers belong to their respective owners. This independent experiment has no publisher affiliation.
