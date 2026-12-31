# ADR-017 Comparison of stored runs

Status: proposed

Date: 2026-12-31

## Context

RK-02-04 compares two scored runs. The [benchmark rules](../architecture/benchmarking.md) ask for the same drawn groups for both runs, a recomputation of metrics such as PR-AUC, a block bootstrap for time dependence, McNemar, Holm, an interval, an effect size and the number of cases. They do not say which effect size is meant, what happens to a draw without a defined value or which differences between two runs block a comparison.

`scores.jsonl` has no values of single cases. [ADR-016](ADR-016-isolated-scorer.md) also limits the scorer to the aggregation `mean`. This record replaces that one point of ADR-016. Everything else there stays valid.

## Decision

- The scorer also writes `grades.jsonl` with the group, the answered state and the grade of every case. A scored run stores the digest of this file in `run.json`.
- A grade is one number for `mean` and a tuple of numbers for other aggregations. `pr-auc` is built in as average precision and needs the confidence and the truth. A lab can add aggregations by name, but it cannot replace a built-in one.
- `compare` only reads the stored files. It repeats the computation of the stored score and refuses the run if the result differs.
- A different protocol, split, partition, set of cases or group of a case blocks the comparison, and so does comparing a run with itself. The error lists all differences at once. A different study, component, seed, environment or configuration does not block, but the result names it under `context`.
- A mean weights every group equally, as decided in [ADR-010](ADR-010-shared-intervals.md). Other aggregations are computed from all drawn cases, because a single group often has no value of its own.
- A draw without a defined value counts as the worst value at both ends of the interval. If there are more such draws than one tail holds, there is no interval, and the reason is `undefined_draws`.
- With fewer than two groups, the result contains the difference and the reason `too_few_groups` instead of an interval. `paired_difference` still raises an error in this case.
- The effect size is Cohen's d of the paired differences between the means of the groups. It is empty for other aggregations and if all groups have the same difference. The difference in the unit of the metric is always present.
- Time dependence is stated by the caller with the order of the groups and the length of a block. The order is closed to a circle, so that every group is drawn equally often. A block may cover at most half of the groups.
- The exact McNemar test is added if every case is its own group, every grade is 0 or 1 and no blocks are given.
- `holm` adjusts p-values that the caller collects. `compare` does not know how many comparisons a study has planned.
- `comparison.json` contains the definition of the metric with its direction. An existing file is not replaced.

## Alternatives

Leaving out undefined draws would give an interval for almost every rare class, but it would describe only the samples in which the class occurs. A comparison from `predictions.jsonl` would not need a new file, but it would read the labels again and depend on the rules of the lab. An interval of 0 to 0 for a single group would look like a precise result.

## Consequences

`grades.jsonl` can reveal the label of a case together with its prediction. For a holdout it is as confidential as the labels and must not be readable for a strategy. `comparison.json` contains no values of single cases or groups.

The bootstrap gives no p-value. Several comparisons on dependent cases can therefore not be corrected with `holm`, and their number has to be reported.

The comparison does not notice if two runs were scored with different labels or different rules under the same protocol. It also does not know whether the metric was the primary one of the study.

An aggregation other than `mean` is computed twice per draw, so the time grows with the number of cases times the number of draws.

`run.json` has a new required field. The format has not been released yet, so there is no adapter for older files.

## Origin

The choices were made during RK-02-04. They need the confirmation of the maintainer.
