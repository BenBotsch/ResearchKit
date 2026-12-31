---
id: RK-02-07
title: "Wilson interval and paired comparison of groups"
epic: RK-02
status: ready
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

- [ ] Impossible counts and zero cases are rejected
- [ ] Unpaired cases, differing groups and fewer than two groups block the comparison
- [ ] The reference experiment yields a mean difference of 0.5 over 3 groups and the interval from 0.0 to 1.0
- [ ] The functions reproduce the published intervals of VoiceDesk and the implementations of GraphRAGLab and RemoteSensingVQA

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
