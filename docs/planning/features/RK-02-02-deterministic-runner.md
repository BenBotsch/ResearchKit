---
id: RK-02-02
title: "Deterministic offline runner"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-02-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-02 Deterministic offline runner

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Execute a resolved study and keep every planned case in the denominator.

## Scope

- Seed control, network disabled by default
- States ok, abstain and failed per case with a reason code
- Fit port separated from inference, no labels in either
- Run states from Draft to Published with checked transitions
- A retry is a new attempt with `parent_run_id` and its own artifact path

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] A technical failure stays in the denominator
- [x] Strategies cannot read reference labels
- [x] An invalid state transition fails
- [x] An out-of-memory error is stored as a resource failure

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `failed_stays_in_denominator`
- `labels_not_visible`
- `invalid_transition`
- `retry_is_new_attempt`

## Expected artifacts

- `predictions.jsonl`
- `run.json`

## Depends on

- [RK-02-01](RK-02-01-strategy-catalogue.md) Strategy discovery against an approved catalogue

## Source

[Chapter 3](../../source/03-data-contracts.md), [chapter 4](../../source/04-benchmarks.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The runner, the states and the record of a run were added with [ADR-015](../../adr/ADR-015-offline-runner.md), which needs the confirmation of the maintainer. The fit port receives the labels of training cases from other partitions, because supervised methods need them. A hard time limit and a separate process are not part of this feature.
- 2026-12-31: The maintainer accepted ADR-015.
