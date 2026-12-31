---
id: RK-05-03
title: "Tracing with a field allowlist"
epic: RK-05
status: planned
priority: p2
owner: unassigned
depends_on: [RK-05-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-05-03 Tracing with a field allowlist

Epic [RK-05](../epics/RK-05-artifacts-and-tracking.md) Local artifacts and MLflow adapter

## Goal

Observe runs without leaking case content.

## Scope

- Trace over resolve, load, preprocess, infer, score and publish
- Allowlist of attributes such as run ID, component ID, duration, size class and error code
- Metrics for queue length, attempts, error rate, resources and latency without case IDs

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] An artificial marker placed in a case never appears in logs, traces or reports

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `marker_not_in_telemetry`

## Expected artifacts

- `docs/architecture/operations-and-security.md`

## Depends on

- [RK-05-01](RK-05-01-local-store.md) Local artifact store with atomic publication

## Source

[Chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
