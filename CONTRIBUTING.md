# Contributing

`develop` is the working branch and `main` contains releases. Commits follow [Conventional Commits](https://www.conventionalcommits.org/).

1. Choose a feature with the status `ready` in the [backlog](docs/planning/backlog.md).
2. Set its status to `in_progress` in the feature file and in the backlog in the same commit.
3. Work according to [AGENTS.md](AGENTS.md) and the [definition of done](docs/planning/definition-of-done.md).
4. Run the checks.

```sh
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python scripts/validate_planning.py
uv run python examples/reference_experiment/demo.py
```

The checks need [uv](https://docs.astral.sh/uv/), which installs Python 3.12 if it is missing. The wheel test downloads the build backend, so it needs network access or a filled uv cache. The CI workflow runs the checks on Ubuntu and Windows and also audits the locked dependencies.

A new package gets its own folder in `packages/`, an entry in the root `pyproject.toml` and a boundary in `tests/test_import_boundaries.py`. A new third-party import has to be added to that boundary as well.
