---
id: RK-01
title: "Contracts and schema export"
status: in_progress
priority: p0
depends_on: []
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01 Contracts and schema export

## Goal

Every lab describes data, splits, runs, predictions and scores with the same versioned records, so results stay comparable and machine-checkable.

## Acceptance

Valid examples are accepted. Unknown versions and invalid combinations are rejected.

## Not in scope

No Torch, network or database dependency. No domain labels and no thresholds.

## Depends on

This epic has no dependencies.

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-01-01](../features/RK-01-01-workspace-scaffold.md) | uv workspace with the first three packages | none |
| [RK-01-02](../features/RK-01-02-identity-and-digest.md) | Identifiers, time values and canonical digests | [RK-01-01](../features/RK-01-01-workspace-scaffold.md) |
| [RK-01-03](../features/RK-01-03-dataset-and-split-manifest.md) | DatasetManifest and SplitManifest | [RK-01-02](../features/RK-01-02-identity-and-digest.md) |
| [RK-01-04](../features/RK-01-04-protocol-component-run.md) | Protocol, ComponentSpec, MetricSpec and RunSpec | [RK-01-03](../features/RK-01-03-dataset-and-split-manifest.md) |
| [RK-01-05](../features/RK-01-05-prediction-evidence-score-review.md) | Prediction, Evidence, Score, Artifact and Review | [RK-01-04](../features/RK-01-04-protocol-component-run.md) |
| [RK-01-06](../features/RK-01-06-schema-export-and-compatibility.md) | Schema export with valid, invalid and older examples | [RK-01-05](../features/RK-01-05-prediction-evidence-score-review.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
