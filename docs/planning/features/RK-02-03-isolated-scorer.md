---
id: RK-02-03
title: "Scorer isolated from the model process"
epic: RK-02
status: done
priority: p0
owner: unassigned
depends_on: [RK-02-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02-03 Scorer isolated from the model process

Epic [RK-02](../epics/RK-02-offline-runner.md) Offline runner and paired comparison

## Goal

Release reference labels only after the predictions are final.

## Scope

- Separate process with its own file permissions
- Immutable prediction artifact as the only input from the run
- Check that every expected case appears exactly once

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] The scorer refuses incomplete or changed predictions
- [x] Quality among answered cases is always reported next to coverage

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `incomplete_predictions_refused`
- `changed_digest_refused`

## Expected artifacts

- `scores.jsonl`

## Depends on

- [RK-02-02](RK-02-02-deterministic-runner.md) Deterministic offline runner

## Source

[Chapter 10](../../source/10-reference-experiment.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The scorer was added with [ADR-016](../../adr/ADR-016-isolated-scorer.md), which needs the confirmation of the maintainer. The separation of the file permissions is checked at the start of a run and has to be set up by the lab. A hard time limit is not part of this feature.
- 2026-12-31: The maintainer accepted ADR-016.
