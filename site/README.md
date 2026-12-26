# Tournament explorer

Open [index.html](index.html) in a browser from a local checkout. The report
runs offline without a server or a build step. [games.csv](games.csv) is the
portable table. [data.js](data.js) embeds the same integers plus teacher and
training summaries and a short input excerpt so the page also works from a
local file URL.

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
