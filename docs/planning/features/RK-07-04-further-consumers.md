---
id: RK-07-04
title: "Further consumers of the shared statistics"
epic: RK-07
status: planned
priority: p2
owner: unassigned
depends_on: [RK-07-03]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07-04 Further consumers of the shared statistics

Epic [RK-07](../epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

## Goal

Remove the remaining copies after the pilot has succeeded.

## Scope

- Wilson interval in SurfaceDefectInspection, MLOpsTemplate and PredictiveMaintenanceMLOps
- Paired comparison in GraphRAGLab and RemoteSensingVQA

## Not in scope

The bootstrap within classes in MLOpsTemplate and PredictiveMaintenanceMLOps stays local.

## Acceptance

- [ ] Each repository changes in its own pull request
- [ ] Changed digits in published results are listed and explained

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- Existing tests of each repository

## Expected artifacts

- One pull request per repository

## Depends on

- [RK-07-03](RK-07-03-voicedesk-pilot.md) VoiceDesk as the first consumer

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
