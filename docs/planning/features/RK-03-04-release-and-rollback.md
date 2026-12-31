---
id: RK-03-04
title: "Release process with rollback"
epic: RK-03
status: planned
priority: p1
owner: unassigned
depends_on: [RK-03-03]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-03-04 Release process with rollback

Epic [RK-03](../epics/RK-03-consumer-matrix.md) Wheels and consumer matrix

## Goal

Publish versions that every consumer can adopt or undo on its own.

## Scope

- Semantic versioning by the change table in the packaging document
- One pull request per consumer
- Migration notes with a copy of the original data and a read-back test
- Artifact attestation without long-lived publishing tokens

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] Restoring the previous lockfile and artifact manifest is tested
- [ ] A corrected metric denominator creates a new MetricSpec version and marks old values as superseded

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `rollback_previous_lockfile`
- `metric_revision_marks_old_values`

## Expected artifacts

- `.github/workflows/release.yml`
- `docs/migration/`

## Depends on

- [RK-03-03](RK-03-03-consumer-suites.md) Mini suites of LexReason and SyntheticDataLab

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
