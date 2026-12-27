# Tournament explorer

Open [index.html](index.html) in a browser from a local checkout. The report
runs offline without a server or a build step. [games.csv](games.csv) is the
portable table. [data.js](data.js) embeds the same integers plus teacher and
training summaries and a short input excerpt so the page also works from a
local file URL.

Use a fragment such as `#match-219` or `#match-78` after `index.html`
to open a specific match. The link below the seat table tracks the current
selection. A local file link only works on that computer. For public
discussion use the [comparison with a Python example](../docs/field-notes.md).

- [Follow all five controllers](screens/charts.png) over 50 complete blocks of five rotations.
- [Inspect 20 series](screens/metrics.png) by clicking a chart in the dashboard.
  Move the pointer or press the arrow keys to inspect a value.
- [Replay the controls](screens/inputs.png) at quarter speed or step one command at a time.
- [Compare the starting seats](screens/controls.png) and filter the 250 results.
- [Examine unusually long stationary readings](screens/outlier.png) including match 219.
- [Check the timed runs](screens/analysis.png) and [compare training results](screens/comparison.png).

From a checkout with the package dependencies installed, run
`python tools/check_report.py` to check the table, seat schedule, clocks and
grouped intervals. This verifies consistency of the aggregate report. The
private game capture and the external host are outside the repository.

## Reading the CSV

One row records one emulated match. Rows follow seed and rotation order.
Scheduling several sessions concurrently can change the order they finish.

| Field | Meaning |
| --- | --- |
| `match` | 1-based experiment number |
| `seed` | Selection seed from 7763 through 7812, shared across five rotations |
| `rotation` | 0–4. Student `i` occupies seat `(i + rotation) mod 5` |
| `winner` | 0-based student index, or −1 for a verified draw |
| `elapsed_100us` | Last frame timestamp in units of 0.1 ms, including the result screen |
| `frames` | Number of frames including frame zero, at 121673/2048 Hz |
| `ticks` | Simultaneous five-seat controller calls |
| `distinct` | Seat outputs whose menus contain at least two distinct feature vectors |
| `network_p95_us` | Within-match 95th percentile of the five-network selection stage in µs |
| `step_p95_us` | Same percentile for observation, planning, selection and logging together |
| `over_budget` | Measured decision steps longer than 1/15 s |
| `paced` | 1 for clock-paced sessions, 0 for unrestricted emulator stepping |
| `fire_0` … `fire_4` | Fire commands by seat, counted once per decision |
| `active_0` … `active_4` | Frames with an acknowledged directional or fire input by seat |
| `same_positions` | Longest uninterrupted run of frames with identical nonempty seat-to-position readings |

Seat order is white, black, red, blue and green. Student indices follow the
order in [the pilot study](../docs/benchmark.md). The last seat uses the
keyboard. Fire commands can occur when the game cannot accept a new charge.
One controller call covers every seat, including forced actions.

## Reading the charts

The first three charts use only the 30 clock-paced matches. All 250 matches
contribute to the other 17 charts. Durations use emulated time. To calculate
a stationary interval in seconds, multiply `same_positions - 1` by
`2048 / 121673`. The 30-second cutoff is an exploratory diagnostic chosen
after observing the spike in match 219. It has no effect on the scoring.

The `excerpt` in [data.js](data.js) holds 61 consecutive samples from
match 4. Each contains the first frame after a decision and the five
acknowledged commands in seat order. Directions are U, D, L and R, F means
fire and a dash indicates neutral input. The two fire commands occurred on
frames 4366 and 4437. No game images are embedded in these data.

The [animated position plot](screens/paths.gif) covers a separate ten-second
window in match 4. It shows 150 controller steps, starting at frame 405 and
ending at frame 996. Each displayed sample includes the preceding trail
and cumulative fire count in that window. The animation displays every
other step. A gold ring marks a fire command at the measured position.

## Training duration

[learning.csv](learning.csv) reports separate numerical tests. All five runs
started from the same five supervised networks. The training split and
teacher labels stayed fixed. The self-play seed changed between runs.
Save a checkpoint after 5,000, 10,000, 25,000 and 50,000 games without
resetting the optimizer or restarting the random stream.

For each run, evaluate one student at a time against the four opponents
from that run's 5,000-game checkpoint. Use the same 200 fresh layouts and
all five seat rotations in each comparison. Test layouts start at the
listed `layout_seed` and differ between runs. Each `wins_i` column counts
wins in 1,000 matches. After the first checkpoint those columns describe
different lineups. Divide the total for one column at one checkpoint by
5,000 to obtain the displayed win rate. Training uses sampling and the
numerical evaluations use greedy selection. The emulated tournament uses
a different planner and samples actions at temperature 0.65.

## Matched transfer follow-up

After reviewing the numerical study, we selected the Llama student from the
original run (self-play seed 73) for an exploratory comparison. We sampled
five full blocks from the 44 unpaced blocks with NumPy generator seed
20261226. Each pairing keeps the emulator setup, other four agents, sampling
seed and seats fixed. Only the Llama student moves from 5,000 to 50,000
training games. In [data.js](data.js), each `transfer` pair holds the original
match number and the new winner using the same index convention as the CSV.
The original outcomes come from the corresponding rows in [games.csv](games.csv).
Those matches remain part of the 250. The additional 25 are separate.

Four wins at each checkpoint give an observed difference of zero. The
student, test and small sample were selected for exploration. These data
cannot demonstrate equivalent performance.

## Individual learning rates

This separate pilot starts with the original five students after 5,000
training games. All language model choices, the prompt and the split
remain unchanged. For each student we continued training only its policy
for 5,000 more games, in batches of 100 against the same four frozen
policies. Reset Adam for every arm. Use the existing sampled actions,
discount, reward, gradient clipping and supervised rehearsal. Slice the
recorded batch to the chosen student before applying the league update.

The [results](rates.csv) contain three repeats per student, indexed as in
the tournament CSV. Repeat seeds are 26122600, 26222600 and 26322600.
Each uses 1,000 training layouts, then separate validation and test ranges
starting at the training seed plus 40,000 and 70,000 respectively.
Every layout enters five times, once per cyclic seat assignment.

- The three `valid_*` columns count validation wins in 500 matches per
  repeat at rates 0.009, 0.003 and 0.018. Choose the largest sum across
  repeats per student. Resolve ties in that order. Divide `chosen_milli`
  by 1,000 for the selected rate. All choices were fixed before testing.
- At test time play greedily on the same 200 fresh layouts per repeat,
  for 1,000 games per row. `wins_5000` is the unchanged reference.
  `wins_009` and `wins_chosen` share the same 5,000 extra training games
  in budget and starting conditions. They can diverge as they play.
  `gained` and `lost` compare the selected rate with 0.009. Draws count
  in every denominator. Three repeats give limited information about
  variation across training runs.
- The Llama 3.1 8B student showed the largest observed gain against its
  equal-budget control. We chose this student for an exploratory emulator
  check after looking at the numerical results. The separate
  [30 matched pairs](rates-transfer.csv) keep positions, planner,
  opponents, sampling seed and temperature fixed. `match` identifies the
  original conditions in [games.csv](games.csv). The three winner columns
  follow the same student indices, with −1 for a draw. The first is the
  original result. The next two are the fresh 0.009 and 0.018 runs.
- We selected six complete five-seat blocks without replacement with
  NumPy generator seed 20261227. The pool is blocks 7–50 excluding
  the five blocks from the duration test. Each pair of consecutive
  sampled blocks uses one training repeat. The 60 additional recordings
  have separate action and result checks. Their outcomes stay outside
  the 250-game standings and the earlier 25-pair comparison.

## Uncertainty

The five student networks are fixed. Within each of the 50 blocks, every
network uses each seat once. The initial game setup is common to all
blocks. The estimator divides wins by all matches, including draws. To
calculate 95% percentile intervals we resample 50 complete blocks with
replacement, 10,000 times, with NumPy generator seed 5509. These intervals
describe variation over the sampled action streams conditional on the
policies, shared planner and fixed game setup. They do not measure variation
across independently trained teams.

## Media and attribution

The screenshots in this directory show the project's own analysis interface.
The software, documentation and original dashboard graphics are offered
under the [MIT license](../LICENSE). The report uses local server identifiers
for attribution. The license grants no rights in external games, firmware,
trademarks, third-party model weights or other third-party material. This is
an independent project with no publisher affiliation.
