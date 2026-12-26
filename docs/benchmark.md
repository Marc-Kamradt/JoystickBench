# Pilot study

**Question.** Does updating one student through self-play help it win
against the same four opponents?

Five locally served teachers each labelled the same 480 menus, including
360 unique choices sampled from a private external game trace and 120
generated practice questions. Each student learned from 384 labels. The
remaining 96 were held out. Uniform random choice would match 35.8% of the
labels in expectation. Model names below are server-reported identifiers.

## One student changes

The initial five networks played 200 fresh layouts in all five seat rotations.
For each subsequent lineup, just one student was replaced by its version
after 5,000 shared training games. The other four stayed at their initial
weights. Each count has a denominator of 1,000, including drawn games.

| Teacher | Initial agreement | Initial wins | Updated wins | Change in points | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Qwen/Qwen4-35B-A3B` | 84.4% | 155 | 177 | +2.2 | −0.6 to +5.0 |
| `llama3.1:8b` | 44.8% | 10 | 195 | +18.5 | +15.9 to +21.2 |
| `gemma4:12b` | 84.4% | 105 | 174 | +6.9 | +4.2 to +9.5 |
| `qwen3.8:27b-q8_0` | 77.1% | 257 | 270 | +1.3 | −2.1 to +4.8 |
| `gemma4:31b` | 87.5% | 163 | 163 | 0.0 | −2.6 to +2.7 |

The largest gain came from the second student, which started with the
lowest teacher agreement. It gained 194 wins and lost 9 previously won
matches. Each updated column entry belongs to a different lineup. Adding
those wins across rows would be misleading.

## All students change

On a separate 200 layouts, the original lineup won 148, 8, 97, 251 and 164
games in table order, with 332 draws. The updated lineup won 89, 142, 106,
125 and 101 games, with 437 draws. Opponent changes and the additional draws
make the individual substitution test important.

## External transfer check · first five matches

A private adapter connected the five small networks to an emulated game.
All seats shared a screen reader and path planner. The planner proposed
legal moves and estimated their risk. The networks ranked the menus locally
at 15 decisions per second, with temperature 0.65 and seed 7763. The students
played one rotation each of the same starting setup, five rounds total.
The fifth student won twice, the first and third once each. The remaining
round ended on a draw screen.

Across 8,649 controller calls, each round's 95th percentile for all five
network selections was at most 0.273 ms. Including observation, planning
and logging it was at most 9.586 ms. One measured decision step exceeded
66.7 ms. The host can still incur frame lag. These timings describe one
machine and exclude emulator stepping. They do not guarantee a deadline.

## Full transfer tournament

The [250-match ledger](../site/games.csv) includes the first five matches
described above. The additional 245 games complete 50 groups with selection
seeds 7763–7812. Each group rotates the same five networks through all seats.
The [full report](../README.md#who-won) gives the final standings and
[measurement notes](../site/README.md) explain the two clock modes.

## Limits and replication

This pilot used one training seed and one group of opponents. The intervals resample layouts
and do not incorporate variation in teachers, training seeds or game versions.
The transfer results describe one fixed game setup. The position
[diagnostic](../site/README.md#reading-the-charts) flags ten draws with
long unchanged readings. The study cannot establish a model ranking. The neural policy only sees compact descriptions, so the
planner itself can do substantial work.

[The protocol](experiment.md) gives the commands and scoring procedure.
The pilot used seed 73, 45 supervised epochs, evaluation seeds starting at
1,000,073 and substitution seeds starting at 3,000,000. Repeating training
from the same labels on Python 3.12 and 3.14 reproduced the same held-out
game outcomes with small numerical differences in weights. The private
inputs and media are excluded. The public demo exercises the full numerical
pipeline on generated data and has its own results.
