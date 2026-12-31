# Changelog

`bb-research-contracts` and `bb-research-bench` are released together under one version. Below 1.0, a minor version may change an interface.

## Unreleased

- `bb-research-contracts` adds `ComponentSpec`, `MetricSpec`, `Protocol`, `RunSpec` and `StudyPlan`. `resolve` pins every input of a study before the first run.
- `bb-research-contracts` adds `Prediction`, `Evidence`, `Score`, `Artifact` and `Review`.

## 0.1.0 (2026-12-31)

First release.

- `bb-research-contracts` contains identifiers, versioned references, canonical JSON with digests, timestamps, calendar days, quantities, amounts of money and the manifests of datasets and splits.
- `bb-research-bench` contains the Wilson interval and the paired comparison of two methods with a bootstrap over groups.
