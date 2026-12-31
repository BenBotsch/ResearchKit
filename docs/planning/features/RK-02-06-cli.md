---
id: RK-02-06
title: "Command line for validate, run and compare"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-02-04, RK-02-05]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-06 Command line for validate, run and compare

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Offer the whole local workflow through one documented command.

## Scope

- `research validate study.json`
- `research run study.json --offline`
- `research compare A B`
- SQLite store based on `docs/architecture/local-store.sql` with foreign keys enabled per connection

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] A fresh clone runs the reference experiment without a model, GPU, Docker or API key
- [x] Comparing runs with different protocols returns the list of differences
- [x] Rows with status failed carry a reason code, which the original demo does not provide

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `cli_reference_experiment`
- `incompatible_protocols`
- `sqlite_constraints`

## Expected artifacts

- `report.md`
- `comparison.json`

## Depends on

- [RK-02-04](RK-02-04-paired-statistics.md) Paired group statistics
- [RK-02-05](RK-02-05-resource-protocol.md) Resource and latency protocol

## Source

[Chapter 3](../../source/03-data-contracts.md), [chapter 10](../../source/10-reference-experiment.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The command `research`, the class `Lab` and the SQLite index were added with [ADR-019](../../adr/ADR-019-local-command-line.md), which needs the confirmation of the maintainer. The reference experiment gives the same scores, difference and interval as `demo.py`. All tests passed locally on Windows with Python 3.12 and 3.13 and on Linux with Python 3.12. The wheel test now ignores the cache of uv, because it had installed an older wheel with the same version. No CI run exists yet, because nothing was pushed.
- 2026-12-31: The maintainer accepted ADR-019.
