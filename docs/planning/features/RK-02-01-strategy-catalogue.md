---
id: RK-02-01
title: "Strategy discovery against an approved catalogue"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-06]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-01 Strategy discovery against an approved catalogue

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Load competing methods without importing unknown code.

## Scope

- Entry point group `bb_research.strategies.v1`
- Check of distribution, version, name and expected target before the import
- Composition root in `bootstrap/` as the only place that creates concrete clients

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] Unknown and duplicate entries stop the run
- [x] No import path is ever taken from user text
- [x] Fake and real adapter pass the same contract test

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `unknown_entry_stops`
- `duplicate_entry_stops`
- `wrong_target_stops`

## Expected artifacts

- `packages/bench/src/bb_bench/catalogue.py`

## Depends on

- [RK-01-06](RK-01-06-schema-export-and-compatibility.md) Schema export with valid, invalid and older examples

## Source

[Chapter 2](../../source/02-researchkit.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The catalogue was added with [ADR-014](../../adr/ADR-014-approved-strategies.md), which needs the confirmation of the maintainer. ADR-004 is still proposed as well. ResearchKit creates no concrete clients, so the composition root is shown by a small lab in the tests.
- 2026-12-31: The maintainer accepted ADR-004 and ADR-014 and the feature was closed.
