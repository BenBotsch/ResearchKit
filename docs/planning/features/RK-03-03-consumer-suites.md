---
id: RK-03-03
title: "Mini suites of LexReason and SyntheticDataLab"
epic: RK-03
status: planned
priority: p1
owner: unassigned
depends_on: [RK-03-02, LX-01-05, SY-01-04]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-03-03 Mini suites of LexReason and SyntheticDataLab

Epic [RK-03](../epics/RK-03-consumer-matrix.md) Wheels and consumer matrix

## Goal

Test shared changes against two very different users.

## Scope

- `compatibility/consumers.toml` with the supported versions
- Workflow `consumer.yml` that runs the mini suites on pre-release wheels
- Extension to the other three labs when they have a first suite

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] Both suites pass without a checkout of ResearchKit
- [ ] A breaking contract change fails the matrix

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `consumer_matrix`
- `breaking_change_detected`

## Expected artifacts

- `compatibility/consumers.toml`
- `.github/workflows/consumer.yml`

## Depends on

- [RK-03-02](RK-03-02-wheel-build-and-archive.md) Wheel build, verification and archive
- [LX-01-05](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/features/LX-01-05-temporal-mini-suite.md) Offline mini suite and first report
- [SY-01-04](https://github.com/BenBotsch/SyntheticDataLab/blob/develop/docs/planning/features/SY-01-04-mini-suite.md) Offline mini suite as a ResearchKit consumer

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md), [chapter 12](../../source/12-backlog.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
