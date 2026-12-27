# Two draws, 1,042 extra fire commands

In a tournament of 250 Dyna Blaster matches on an emulated Amiga, the two
longest stretches of unchanged position readings lasted almost four minutes
each. The most striking difference between those matches was what the
controllers kept asking the game to do.

[![The two longest intervals of unchanged readings and a comparison of the fire commands](../site/screens/outlier.png)](../site/screens/outlier.png)

| Measurement | Match 219 | Match 78 |
| --- | ---: | ---: |
| Result | Draw | Draw |
| Longest unchanged position reading | 236.14 s | 234.15 s |
| Decision ticks | 4,210 | 4,211 |
| Fire commands from the black seat | 1,049 | 8 |
| Fire commands from the other four seats | 41 | 40 |
| Total fire commands | **1,090** | **48** |

All command counts cover **the whole match**. The duration is the longest
sequence of consecutive frames with the same nonempty position readings.
These matches used different seeds and seat assignments. The black seat
held a different student in each game.

## Check the numbers

Open the [public CSV](../site/games.csv) or run this in Python from the
repository root. The standard library is enough.

```python
import csv
from pathlib import Path

with Path("site/games.csv").open(newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

for row in sorted(rows, key=lambda r: int(r["same_positions"]), reverse=True)[:2]:
    shots = [int(row[f"fire_{seat}"]) for seat in range(5)]
    seconds = (int(row["same_positions"]) - 1) * 2048 / 121673
    print(row["match"], round(seconds, 2), shots[1], sum(shots), row["winner"])
```

```text
219 236.14 1049 1090 -1
78 234.15 8 48 -1
```

In this table `-1` means a confirmed draw. The [data guide](../site/README.md#reading-the-csv)
explains the seat order and the frame clock. The tournament check in
[check_report.py](../tools/check_report.py) verifies both rows against the
full table.

## What should we measure next?

A command tells us that the controller requested fire. A position reading
tells us where the vision system placed a player. Neither observation tells
us whether the game accepted that command. One useful next experiment
would log an independent visible change after each request and keep
ambiguous cases separate.

We chose these two matches after seeing the results. They are useful for
debugging and remain in the score table. Estimating how often a particular
failure occurs would require a definition fixed before testing fresh matches.

[Suggest a test](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=experiment.yml)
· [See the standings](../README.md#who-won)
· [Deutsch](de.md)
