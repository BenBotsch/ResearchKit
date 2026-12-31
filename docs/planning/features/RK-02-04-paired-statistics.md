---
id: RK-02-04
title: "Paired group statistics"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-02-03, RK-02-07]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-04 Paired group statistics

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Compare two runs on independent units instead of individual rows.

## Scope

- Comparison of two stored runs with the group bootstrap of RK-02-07
- Full recomputation of non-additive metrics such as PR-AUC on each draw
- Block bootstrap for time dependence, McNemar for independent binary pairs and Holm correction for several confirmatory comparisons
- Estimate, interval, effect size and number of groups in each result

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] Unpaired cases or differing groups block the comparison
- [x] The reference experiment yields 2 and 4 hits out of 4 and a macro difference of 0.5 over 3 groups
- [x] Fewer than two groups yield no interval
- [x] Cost metrics state their direction

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `unpaired_blocked`
- `group_mismatch_blocked`
- `reference_experiment`
- `too_few_groups`

## Expected artifacts

- `comparison.json`

## Depends on

- [RK-02-03](RK-02-03-isolated-scorer.md) Scorer isolated from the model process
- [RK-02-07](RK-02-07-shared-intervals.md) Wilson interval and paired comparison of groups

## Source

[Chapter 4](../../source/04-benchmarks.md), [chapter 10](../../source/10-reference-experiment.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The group bootstrap moved to RK-02-07, so that existing repositories can use it before the runner exists. All acceptance criteria stay here, because they concern stored runs. The reason is described in [ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md).
- 2026-12-31: The comparison was added with [ADR-017](../../adr/ADR-017-comparison-of-runs.md), which needs the confirmation of the maintainer. The scorer stores the grades of the single cases for it. The bootstrap gives no p-value, so the Holm correction only covers tests such as McNemar.
- 2026-12-31: The maintainer accepted ADR-017.
