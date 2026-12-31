# ADR-010 Shared intervals and paired comparison

Status: accepted

Date: 2026-12-31

## Context

[ADR-009](ADR-009-reuse-across-the-portfolio.md) moves two statistical functions into `bb-research-bench`. The existing versions differ in details that change the result. The reference experiment averages the groups, while RemoteSensingVQA averages the cases and resamples whole images. In GraphRAGLab each query is its own group, so both ways agree there. The upper limit of the bootstrap also differs by one position between the reference experiment and the two repositories.

## Decision

- `paired_difference` weights every group equally by default, because the [benchmark rules](../architecture/benchmarking.md) define the difference per independent unit. `Weighting.CASES` selects the mean over cases, and the result names the weighting.
- The interval leaves the same number of samples out at both ends, as GraphRAGLab and RemoteSensingVQA already do.
- The desired direction has to be given with every comparison and has no default.
- Unpaired cases, repeated cases, differing groups, values that are not finite and fewer than two groups raise a `ValueError`.
- `wilson_interval` uses the exact quantile 1.959964. A repository that has published results with 1.96 can pass that value.
- The package gets no further dependency. SciPy offers both methods, but not the resampling of whole groups with the checks on pairing.

## Alternatives

A single weighting would be simpler, but it would silently change the published results of one repository. An interval with a warning below two groups would be easy to overlook in a report.

## Consequences

With few groups the percentile interval is too narrow. The function therefore returns the number of groups but does not judge whether it is sufficient. Metrics that are not a mean over cases, such as PR-AUC, are not covered and stay in RK-02-04.

## Origin

The choices were made during RK-02-07. The maintainer accepted them on 2026-12-31.
