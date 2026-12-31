---
id: RK-05-04
title: "Restore exercise with a mini study"
epic: RK-05
status: planned
priority: p2
owner: unassigned
depends_on: [RK-05-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-05-04 Restore exercise with a mini study

Epic [RK-05](../epics/RK-05-artifacts-and-tracking.md) Local artifacts and MLflow adapter

## Goal

Show that a study can be rebuilt from its manifest and the artifact archive.

## Scope

- Documented monthly procedure
- Script that restores and verifies the mini study

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] The restored study reproduces the stored digests

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `restore_mini_study`

## Expected artifacts

- `docs/architecture/restore.md`

## Depends on

- [RK-05-01](RK-05-01-local-store.md) Local artifact store with atomic publication

## Source

[Chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
