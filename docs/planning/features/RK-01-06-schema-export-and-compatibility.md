---
id: RK-01-06
title: "Schema export with valid, invalid and older examples"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-05]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-06 Schema export with valid, invalid and older examples

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Publish the contracts as JSON Schema and prove their compatibility rules.

## Scope

- Export to `schemas/v1/`
- Example files in `schemas/examples/` and `schemas/invalid/`
- Importer that checks the schema first, then foreign keys and cross-domain invariants
- Version adapters for older readers

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] All valid examples pass and all invalid ones fail with the expected error
- [x] An unknown schema version is rejected
- [x] The exported files match the code in CI
- [x] A decision on digits in metric names is recorded, because the pattern in the guide rejects names such as `ndcg10@1`

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `examples_valid`
- `examples_invalid`
- `unknown_version`
- `export_is_current`

## Expected artifacts

- `schemas/v1/`
- `schemas/examples/`
- `schemas/invalid/`

## Depends on

- [RK-01-05](RK-01-05-prediction-evidence-score-review.md) Prediction, Evidence, Score, Artifact and Review

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The export, the bundle and its importer were added. Nine of twelve schema files kept their content, two changed only in the use of shared definitions, and the pattern for metric names was extended. The open choices are recorded in [ADR-013](../../adr/ADR-013-schema-export-and-import.md).
- 2026-12-31: `ruff`, `mypy`, `scripts/validate_planning.py`, `scripts/export_schemas.py --check` and 460 tests with 3 subtests passed in fresh exports with Python 3.12.7 and 3.13.14 on Windows and 3.12.16 on Linux. Ten deliberate faults were detected, and the unchanged copy passed. The GitHub CI has not run for this state yet.
- 2026-12-31: The maintainer accepted ADR-013 and the feature was closed. All features of the epic are done.
