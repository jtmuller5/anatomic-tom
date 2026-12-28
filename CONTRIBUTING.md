# Contributing

**A movement.** Add a `.toml` file to `human/examples/`. The tests build every example, and each has to pass the rules.

**A rule.** Write it in `human/rules.py` and call it from `run`. Put its number in `human/limits.toml` with the source
beside it. Then add a movement that breaks the rule to `BROKEN` in `human/test_human.py`.

**A muscle record.** See [anatomy/CONTRIBUTING.md](anatomy/CONTRIBUTING.md).

Run the tests with `uv run pytest -q`.

By sending a change you agree to license it under MIT (code) or CC BY 4.0 (everything else). Don't send motion
capture, or clips from a motion generator, unless their terms allow it to be passed on.
