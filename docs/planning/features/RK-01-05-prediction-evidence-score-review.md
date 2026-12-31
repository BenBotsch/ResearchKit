---
id: RK-01-05
title: "Prediction, Evidence, Score, Artifact and Review"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-04]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-05 Prediction, Evidence, Score, Artifact and Review

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Represent results so that abstention, failure and wrong answers never look the same.

## Scope

- Prediction with the states ok, abstain and failed plus a reason code
- Evidence with source snapshot, locator and validity interval
- Score with stratum, n, estimate, bounds and method
- Artifact that inherits the access class of its input
- Review bound to an artifact digest

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] An abstention carries no value and always a reason
- [x] A missing score carries a reason and is never stored as zero
- [x] Changing a reviewed artifact invalidates the review
- [x] `undefined` and `failed` remain distinct in metric results

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `abstain_requires_reason`
- `undefined_has_null_estimate`
- `review_bound_to_digest`

## Expected artifacts

- `schemas/v1/metric_result.schema.json`

## Depends on

- [RK-01-04](RK-01-04-protocol-component-run.md) Protocol, ComponentSpec, MetricSpec and RunSpec

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The five result records and their schemas were added. The open choices are recorded in [ADR-012](../../adr/ADR-012-results-and-reviews.md).
- 2026-12-31: Fresh exports of the change were checked on Windows with Python 3.12.7 and 3.13.14 and in the container `python:3.12-slim` on Linux with Python 3.12.16. The locked installation, ruff, mypy, the planning check and pytest with 395 passed tests succeeded in all three. Seven deliberate faults in the result records were each detected. The dependencies are unchanged since the last audit. CI on GitHub has not run for this state.
- 2026-12-31: The maintainer accepted ADR-012 and the feature was closed.
