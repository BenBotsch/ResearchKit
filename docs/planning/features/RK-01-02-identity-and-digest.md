---
id: RK-01-02
title: "Identifiers, time values and canonical digests"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-02 Identifiers, time values and canonical digests

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Give every record a stable identity and a reproducible content fingerprint.

## Scope

- Typed identifiers and `name@version` references
- Canonical JSON with sorted keys, UTF-8 and no NaN, hashed with SHA-256
- UTC timestamps in RFC 3339 and calendar days with a jurisdiction for legal data
- Physical values with a unit, money in minor units or as decimal

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] Equal content yields equal digests on Windows and Linux
- [x] NaN and infinity are rejected
- [x] A naive timestamp and a value without a unit are rejected

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `digest_is_order_independent`
- `rejects_nan`
- `rejects_naive_timestamp`
- `rejects_missing_unit`

## Expected artifacts

- `packages/contracts/src/bb_contracts/`

## Depends on

- [RK-01-01](RK-01-01-workspace-scaffold.md) uv workspace with the first three packages

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: Identifiers, references, canonical JSON, digests and the value types were added in commit `e0b98dc`. The open details of the guide are decided in [ADR-007](../../adr/ADR-007-canonical-json-and-values.md), which has the status `proposed`.
- 2026-12-31: The checks were run in fresh clones of this commit on Windows with Python 3.12.7 and 3.13.14 and in the container `python:3.12-slim` on Linux with Python 3.12.16. Lock check, ruff, mypy, the planning check, the reference experiment and pip-audit succeeded in all three environments, and pytest reported 112 passed tests in each.
- 2026-12-31: The example in the README of the package printed the digest `173de5059eefedbc1b5f7c3d607de4f0fac175e4d3daffe5d5b5f1d04eb031df` in all three environments. The tests also contain fixed bytes and a fixed digest.
- 2026-12-31: The workflow has not run on GitHub, because the billing of the account is not settled and the commit has not been pushed. The feature stays in `review` until the maintainer has looked at ADR-007. The points of the definition of done about baselines, results, data and models do not apply, because the feature runs no experiment.
- 2026-12-31: The maintainer accepted ADR-007, and the feature was closed.
- 2026-12-31: The workflow succeeded on Ubuntu and Windows for commit `68c62db` in [run 52987294889](https://github.com/BenBotsch/ResearchKit/actions/runs/52987294889). It was started manually.
