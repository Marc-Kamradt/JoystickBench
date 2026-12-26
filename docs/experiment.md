# Training protocol

## 1. Freeze a question bank

```sh
arena-distill cases runs/bank.json --count 480 --seed 31052
```

This produces 480 generated menus. A training menu contains two to six
different [actions](live.md). Each question is unique even if the candidates
are reordered. Training requires at least 20 questions.

To collect decisions from an existing planner, use a UTF-8 JSON Lines file.
Each line contains a `choices` object mapping arbitrary seats to candidate
lists. For example, a single line can look like this.

```json
{"choices":{"slot0":[{"reason":"hold","free":2,"distance":0,"risk":0.18},{"reason":"clear","free":3,"distance":2,"risk":0.36}]}}
```

The path adapter maps the reasons in [options.py](../src/arena_distill/options.py)
to intents. Free exits must be integers from 0 to 4. Nonnegative distances are
capped at 8. Fractional risk is rounded to an integer percentage. The sampler
drops forced moves and ambiguous menus, discards IDs, outcomes and extra
fields, removes duplicates and shuffles candidate order before labelling.

```sh
arena-distill cases runs/mixed.json --trace private/paths.jsonl --count 360 --seed 31052
```

Here `--count` selects 360 distinct real menus. The sampler adds one generated
practice case per three selected menus, using practice seed 2051, for 480 total.
Use one bank throughout a run. Keep source traces and outputs private.

## 2. Collect five sets of decisions

Start a trusted local server with structured JSON support. For each of five
distinct local model IDs, substitute the ID reported by the server, choose
one of the examples below, and use a separate output filename from `a.json`
through `e.json`. The loopback port must match your own service.

```sh
arena-distill collect runs/bank.json runs/a.json --backend ollama --model MODEL_A --port 11434
arena-distill collect runs/bank.json runs/b.json --backend vllm --model MODEL_B --port 8000
arena-distill collect runs/bank.json runs/c.json --backend llamacpp --model MODEL_C --port 8080
arena-distill collect runs/bank.json runs/d.json --backend ollama --model MODEL_D --port 11434
arena-distill collect runs/bank.json runs/e.json --backend ollama --model MODEL_E --port 11434
```

Teachers can be loaded sequentially. Every teacher gets the same
[system text and numbered cases](../src/arena_distill/teachers.py), in
batches of 12 by default. The sampling request uses temperature 0 and seed
137. Tokenization, quantization, chat templates and server behavior may vary.
Archive server versions, exact model revisions and hardware separately if
your experiment requires that level of provenance.

The collector rejects malformed or incomplete choices. It saves after every
valid batch. Repeat the command with the same options to resume. Never edit
a partial label set to fill missing answers. The training command checks
model IDs, prompt and bank digests, batch size and the range of each label.
A digest checks consistency. It cannot authenticate the server or its weights.

## 3. Distil and train

```sh
arena-distill train runs/bank.json runs/a.json runs/b.json runs/c.json runs/d.json runs/e.json --out runs/league --games 5000 --layouts 200 --seed 73 --epochs 45
```

All students start with identical parameters and minibatch order. The same
seeded split reserves one fifth of the cases for assessment. With 480 cases,
384 enter training and 96 remain held out, including during rehearsal. Menus
from one trace can be related. To measure transfer across matches, collect an
additional independent test bank from different sessions.

Each network scores each option with nine one-hot intent features, three
scaled numbers, 24 tanh units and a scalar output. The parameter count is
`12 × 24 + 24 + 24 = 336`. Illegal padding gets zero probability. The first
stage fits the teacher's chosen indices by cross-entropy, using Adam at
0.012 with minibatches of 32. It writes `distilled.json`.

In the second stage, the five students all play and learn together. Each
9 × 9 layout is used five times so every student plays every start. Simultaneous
moves to the same destination cancel. Timed charges resolve after three
turns, walls block pulses and crates absorb them. The perimeter closes over
time. Simultaneous final deaths and multiple survivors at the 48-turn limit
count as draws.

Rewards are +1 for sole survival, −1 for death, +0.20 per opponent hit and
+0.02 for collecting an item or cracking at least one crate. The update uses
REINFORCE with discounted returns (0.97), standardized within each student's
eligible steps, plus a 0.10 teacher cross-entropy term. Forced moves do not
contribute to the gradient. Adam uses 0.009, with one update per cohort of
up to 100 matches. The resulting team is `trained.json`.

## 4. Evaluate changes

```sh
arena-distill evaluate runs/league/trained.json --out runs/check.json --layouts 200 --seed 2000000
arena-distill compare runs/league/distilled.json runs/league/trained.json --out runs/paired.json --layouts 200 --seed 3000000
```

Evaluation is greedy, with ties going to the first option. A layout produces
five results, one per rotation, encoded as student indices 0 to 4 or −1 for
a draw. The built-in before/after test begins at the training seed plus
1,000,000. Select disjoint layout ranges for any additional tests.

`compare` plays one reference lineup and five single-student substitutions.
With 200 layouts this costs 6,000 games. Keep the same student order in both
checkpoints. `delta` is the change in wins divided by all 1,000 matched games,
including draws. Multiplying by 100 gives percentage points. The 95% percentile
interval resamples whole layouts with all five rotations 2,000 times. It
measures layout uncertainty for one trained team. Repeat training with
independent seeds before generalizing across training runs.

Reports include hashes of canonical JSON values. The checksums of the files
themselves include a final newline and can differ. Floating-point libraries
can also shift the last digits of weights across environments.
