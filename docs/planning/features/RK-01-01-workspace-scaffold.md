---
id: RK-01-01
title: "uv workspace with the first three packages"
epic: RK-01
status: in_progress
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

- [ ] `uv sync --frozen` works in a fresh clone on Windows and Linux
- [ ] Each package builds a wheel that installs into an empty environment
- [ ] The availability of the distribution names is checked and recorded before anything is published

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
