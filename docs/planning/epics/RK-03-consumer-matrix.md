---
id: RK-03
title: "Wheels and consumer matrix"
status: in_progress
priority: p1
depends_on: [RK-02, LX-01, SY-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-03 Wheels and consumer matrix

## Goal

Prove that labs use published packages and not a neighbouring checkout.

## Acceptance

Both first consumers run without a checkout of ResearchKit, later all five.

## Not in scope

No automatic update of consumers on `main`.

## Depends on

- [RK-02](RK-02-offline-runner.md)
- [LX-01](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/epics/LX-01-applicable-version.md)
- [SY-01](https://github.com/BenBotsch/SyntheticDataLab/blob/develop/docs/planning/epics/SY-01-tabular-splits.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-03-01](../features/RK-03-01-testkit.md) | Test kit for consumers | [RK-02-06](../features/RK-02-06-cli.md) |
| [RK-03-02](../features/RK-03-02-wheel-build-and-archive.md) | Wheel build, verification and archive | [RK-03-01](../features/RK-03-01-testkit.md) |
| [RK-03-03](../features/RK-03-03-consumer-suites.md) | Mini suites of LexReason and SyntheticDataLab | [RK-03-02](../features/RK-03-02-wheel-build-and-archive.md), [LX-01-05](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/features/LX-01-05-temporal-mini-suite.md), [SY-01-04](https://github.com/BenBotsch/SyntheticDataLab/blob/develop/docs/planning/features/SY-01-04-mini-suite.md) |
| [RK-03-04](../features/RK-03-04-release-and-rollback.md) | Release process with rollback | [RK-03-03](../features/RK-03-03-consumer-suites.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
