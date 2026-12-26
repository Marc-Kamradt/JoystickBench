# Connecting a real-time host

The host reads one observation, proposes legal actions, and keeps the
corresponding device commands in memory. All five students receive menus
from that same observation. Apply the five selected commands together on a
subsequent tick. Do not expose future events or a winning action in a menu.

```sh
arena-distill serve runs/demo/trained.json --rotation 1 --temperature 0.65 --seed 41
```

Write one JSON object per line to standard input. Read one line from
standard output before sending the next observation. This example has
three seats with a choice and two forced actions.

```json
{"frame":24,"menus":[[["clear",2,2,34],["wait",1,0,20]],[["evade",3,1,7]],[["chase",2,1,31],["cover",3,0,12]],[["collect",1,1,27],["roam",3,1,10]],[["wait",0,0,0]]]}
```

A possible response is

```json
{"frame":24,"indices":[0,0,1,1,0],"students":[4,0,1,2,3]}
```

Both arrays are in seat order. For example, seat 0 used student 4 and its
first action. Indices start at zero. Rotation assigns student
`(seat - rotation) mod 5`. Use a fresh controller for each match. Frame
numbers must increase strictly from a nonnegative first frame. The default
temperature is zero for greedy selection. Positive values enable seeded
sampling. Each step draws one sample per student, including forced moves.

| Field | Contract |
| --- | --- |
| `intent` | `wait`, `cover`, `evade`, `approach`, `clear`, `chase`, `attack`, `collect` or `roam` |
| `exits` | Integer 0–4, estimated escape options after acting |
| `steps` | Integer 0–8, estimated path length |
| `risk` | Integer 0–100, larger means more dangerous |

Supply one to six options per seat. Send one forced wait for an inactive
seat. Two physical paths may share the same features. The network scores
them equally. Preserve the original ordering when mapping indices back to
device commands. If the controller fails, clear pending device inputs.

## In-process use and auditing

[The recording example](../examples/record.py) calls `Controller.choose`
directly. Its `elapsed_ns` covers feature encoding, the five networks and
selection. Host capture, planning, transport, logging and device input are
separate. Report their costs explicitly when claiming a real-time budget.

Save the fields `frame`, `menus` and `indices` together for every decision.
Keep the original checkpoint, seed, rotation, temperature and log checksum.

```sh
arena-distill replay runs/demo/trained.json runs/actions.jsonl --temperature 0.65 --seed 41
```

To inspect the options available at a recorded tick, use the same rotation
that was used for recording. An asterisk marks the recorded choice. Softmax
scores describe the network before temperature scaling and sampling. They
are not estimated win probabilities.

```sh
python examples/inspect_frame.py runs/demo/trained.json runs/actions.jsonl --frame 12
```

The replay fails at the first differing selection. `frames` counts controller
calls. `seats` counts all seat outputs. `distinct` counts menus with at least
two different feature vectors. Replay alone cannot prove that the log is
complete or that a game received the commands. For that, independently
retain frame hashes, the host's input acknowledgements and outcome evidence.
