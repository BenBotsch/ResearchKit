---
id: RK-05-02
title: "Optional MLflow adapter"
epic: RK-05
status: planned
priority: p2
owner: unassigned
depends_on: [RK-05-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-05-02 Optional MLflow adapter

Epic [RK-05](../epics/RK-05-artifacts-and-tracking.md) Local artifacts and MLflow adapter

## Goal

Mirror runs to MLflow while the portable manifests remain authoritative.

## Scope

- Extra dependency in `bb-research-integrations`
- Mapping of runs, scores and dataset references

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] The report is byte-identical with the adapter on and off
- [ ] A tracking failure does not change the result

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `report_equal_without_mlflow`
- `tracking_failure_isolated`

## Expected artifacts

- `packages/integrations/`

## Depends on

- [RK-05-01](RK-05-01-local-store.md) Local artifact store with atomic publication

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
