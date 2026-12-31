---
id: RK-01-01
title: "uv workspace with the first three packages"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: []
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-01 uv workspace with the first three packages

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Create the workspace that contracts, bench and testkit are built in.

## Scope

- Root `pyproject.toml` with `[tool.uv.workspace]` and `members = ["packages/*"]`
- Packages `contracts`, `bench` and `testkit` with build backend and metadata
- One `uv.lock` for the workspace
- Lint, type check and tests in CI on Windows and Ubuntu

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] `uv sync --frozen` works in a fresh clone on Windows and Linux
- [x] Each package builds a wheel that installs into an empty environment
- [x] The availability of the distribution names is checked and recorded before anything is published

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `wheel_install_smoke`
- `import_boundaries`

## Expected artifacts

- `pyproject.toml`
- `uv.lock`
- `packages/`

## Depends on

This feature has no dependencies.

## Source

[Chapter 2](../../source/02-researchkit.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: Workspace, three empty packages, lockfile, tests and the CI matrix were added in commit `a7668b5`. The commands of the CI workflow were run in fresh clones of this commit with uv 0.11.28, on Windows 11 with Python 3.12.7 and in the container `python:3.12-slim` on Linux with Python 3.12.16. `uv lock --check`, `uv sync --frozen`, ruff, mypy, the planning check, the reference experiment and pip-audit succeeded on both systems. pytest reported 20 passed tests on both, and pip-audit found no known vulnerabilities.
- 2026-12-31: `wheel_install_smoke` builds the wheels and installs each one without a package index into an empty environment. `import_boundaries` failed as intended when `import torch` was added to `bb_contracts` for a trial. The trial change was removed.
- 2026-12-31: The check of the distribution names is recorded in [packaging and release](../../architecture/packaging-and-release.md).
- 2026-12-31: The workflow has not run on GitHub. Earlier runs were not started because of the billing settings of the account, and this commit has not been pushed. Python 3.13 is permitted by the metadata but has not been tested. The feature stays in `review` until the workflow succeeds on Ubuntu and Windows.
- 2026-12-31: The points of the definition of done about baselines, results, data and models do not apply, because the packages contain no functions yet. Migration and rollback do not apply before the first release.
- 2026-12-31: The maintainer accepted the local runs on Windows and Linux in place of the CI run and closed the feature. The first run on GitHub remains open until the billing of the account is settled.
- 2026-12-31: The workflow succeeded on Ubuntu and Windows for commit `68c62db` in [run 52987294889](https://github.com/BenBotsch/ResearchKit/actions/runs/52987294889). It was started manually.
