---
id: RK-01-04
title: "Protocol, ComponentSpec, MetricSpec and RunSpec"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-03]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-04 Protocol, ComponentSpec, MetricSpec and RunSpec

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Freeze what is compared, how it is measured and which resolved components take part.

## Scope

- ComponentSpec with resolved configuration, digest, capabilities and licence
- Protocol with task, input and label schema, metric specs, budget and stop rules
- MetricSpec with unit, direction, population, aggregation and missing policy
- RunSpec with several components through `run_components(run_id, role, component_id, digest)`
- Resolver that adds hashes, software versions and data rights before the start

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] A study plan with an unresolved reference stops before the run
- [x] Changing a protocol creates a new version
- [x] The run ID identifies the execution and the fingerprint identifies the content

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `unresolved_reference_stops`
- `protocol_is_immutable`
- `fingerprint_ignores_run_id`

## Expected artifacts

- `schemas/v1/`
- `schemas/examples/study-plan.json`

## Depends on

- [RK-01-03](RK-01-03-dataset-and-split-manifest.md) DatasetManifest and SplitManifest

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The specifications, the study plan, the resolver and four schemas were added. The open choices are recorded in [ADR-011](../../adr/ADR-011-protocols-components-and-runs.md).
- 2026-12-31: Fresh exports of the change were checked on Windows with Python 3.12 and 3.13 and in the container `python:3.12-slim` on Linux. The locked installation, ruff, mypy, the planning check and pytest with 318 passed tests succeeded in all three. pip-audit found no known vulnerability. Seven deliberate faults in the fingerprint, the revision, the resolver and the catalogue were each detected by at least one test. The workflow on GitHub has not run for this state.
- 2026-12-31: The maintainer accepted ADR-011 and the feature was closed.
