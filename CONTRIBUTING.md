# Contributing

Start with a small, reproducible example using generated cases. Keep game
assets, local paths, private logs, checkpoints and credentials out of patches.
When changing the rules, include a test for simultaneous events. For changes
to training or evaluation, include seeds, budgets and paired results.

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
