# Contributing

Start with a small, reproducible example using generated cases. Keep game
assets, local paths, private logs, checkpoints and credentials out of patches.
When changing the rules, include a test for simultaneous events. For changes
to training or evaluation, include seeds, budgets and paired results.

## Start with one observation

[Check a result](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=result.yml)
with a match number and a calculation, or
[propose an experiment](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=experiment.yml)
with a baseline and a measurable outcome. For example, what extra signal
would help distinguish a stationary player from a stale position reading in
[matches 78 and 219](docs/field-notes.md)?

## Local checks

With uv installed, run the following from the repository root. The lockfile
pins a development environment. The wheel accepts the NumPy range in
`pyproject.toml`.

```sh
uv sync --locked --extra dev
uv run --no-sync ruff format --check .
uv run --no-sync ruff check .
uv run --no-sync mypy src examples tools
uv run --no-sync python tools/test_checks.py
uv run --no-sync python tools/check_report.py
uv run --no-sync pytest -q --cov --cov-report=term-missing --cov-fail-under=95
uv run --no-sync python -m build
```

Alternatively install `python -m pip install -e ".[dev]"` in a clean virtual
environment and run the same checks without the `uv run --no-sync` prefix.
The tests substitute local responses and require no live teacher.

## README badges

The build status comes directly from GitHub Actions. The other four badges
are tracked SVGs. If the Python requirement, coverage gate, tournament size
or license changes, run `python tools/badges.py` and review the resulting diff,
including the alt text in the README. The repository checks compare each
badge with its source.

## Review checklist

- Keep training, held-out decisions and test layouts separate.
- Preserve seat balance and synchronous ticks. Report draws.
- Use explicit per-run random generators and record the seed.
- Cover malformed data and interruption recovery for new file formats.
- Verify a clean install from the wheel and run the README example.
- Inspect staged files with `python tools/check_tree.py` and review archive contents separately.
- See [the report schema](site/README.md) before updating the transfer results.

Submit a focused change with its tests and documentation. By contributing
you agree to release your contribution under the project's MIT license.
