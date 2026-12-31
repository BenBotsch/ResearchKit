---
id: RK-01-06
title: "Schema export with valid, invalid and older examples"
epic: RK-01
status: in_progress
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

- [ ] All valid examples pass and all invalid ones fail with the expected error
- [ ] An unknown schema version is rejected
- [ ] The exported files match the code in CI
- [ ] A decision on digits in metric names is recorded, because the pattern in the guide rejects names such as `ndcg10@1`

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
