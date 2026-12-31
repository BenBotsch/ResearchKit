---
id: RK-02-07
title: "Wilson interval and paired comparison of groups"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-07 Wilson interval and paired comparison of groups

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Replace the copies of two statistical functions in the existing repositories with one tested implementation.

## Scope

- Wilson interval of a proportion
- Mean paired difference of two methods with a bootstrap over groups
- Both ways to average that are in use, over groups and over cases, named explicitly

## Not in scope

McNemar, Holm, block bootstrap and non-additive metrics stay in RK-02-04.

## Acceptance

- [x] Impossible counts and zero cases are rejected
- [x] Unpaired cases, differing groups and fewer than two groups block the comparison
- [x] The reference experiment yields a mean difference of 0.5 over 3 groups and the interval from 0.0 to 1.0
- [x] The published intervals of VoiceDesk and the limits of the function in RemoteSensingVQA are reproduced exactly, and the limits of GraphRAGLab agree within the noise of the bootstrap

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `wilson_reference_values`
- `unpaired_blocked`
- `group_mismatch_blocked`
- `too_few_groups`
- `reference_experiment`

## Expected artifacts

- `packages/bench/src/bb_bench/`

## Depends on

- [RK-01-01](RK-01-01-workspace-scaffold.md) uv workspace with the first three packages

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
- 2026-12-31: Both functions were implemented. [ADR-010](../../adr/ADR-010-shared-intervals.md) describes the choices and waited for confirmation. 222 tests and 3 subtests passed on Windows with ruff, mypy and the planning check. Five deliberate faults in the interval, the direction, the group check, the weighting and the minimum number of groups were each detected.
- 2026-12-31: The last criterion first asked for equal results for GraphRAGLab as well. That is impossible, because GraphRAGLab draws its samples with another function of the random generator. On 20 simulated datasets with 300 queries the limits differed by at most 0.0020, while two seeds of GraphRAGLab itself differed by up to 0.0022. The limits of RemoteSensingVQA were identical on 20 simulated datasets.
- 2026-12-31: Fresh clones of commit 591ea08 passed all checks on Windows with Python 3.12 and 3.13 and on Linux with Python 3.12. The maintainer accepted ADR-010, and the feature was closed.
