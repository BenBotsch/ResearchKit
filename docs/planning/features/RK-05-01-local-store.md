---
id: RK-05-01
title: "Local artifact store with atomic publication"
epic: RK-05
status: in_progress
priority: p2
owner: unassigned
depends_on: [RK-02-06]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-05-01 Local artifact store with atomic publication

Epic [RK-05](../epics/RK-05-artifacts-and-tracking.md) Local artifacts and MLflow adapter

## Goal

Publish complete artifacts or none.

## Scope

- Content digest, access class and retention per artifact
- Atomic publication
- Idempotent handling of repeated delivery
- Cache key from schema, data, access scope, model, code and parameters

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A cancelled run leaves no half-published artifact
- [ ] Repeated delivery leaves exactly one final result
- [ ] A change of role or model leads to a separate cache entry

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `atomic_publication`
- `duplicate_delivery`
- `cache_key_scope`
- `checksum_mismatch`

## Expected artifacts

- `packages/artifacts/`

## Depends on

- [RK-02-06](RK-02-06-cli.md) Command line for validate, run and compare

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
