---
id: RK-02
title: "Offline runner and paired comparison"
status: in_progress
priority: p0
depends_on: [RK-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-02 Offline runner and paired comparison

## Goal

Run a baseline and a candidate on identical cases without network access and compare them with honest uncertainty.

## Acceptance

The example from chapter 10 is reproduced. Missing pairs block the comparison.

## Not in scope

No distributed execution and no web service.

## Depends on

- [RK-01](RK-01-contracts.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-02-01](../features/RK-02-01-strategy-catalogue.md) | Strategy discovery against an approved catalogue | [RK-01-06](../features/RK-01-06-schema-export-and-compatibility.md) |
| [RK-02-02](../features/RK-02-02-deterministic-runner.md) | Deterministic offline runner | [RK-02-01](../features/RK-02-01-strategy-catalogue.md) |
| [RK-02-03](../features/RK-02-03-isolated-scorer.md) | Scorer isolated from the model process | [RK-02-02](../features/RK-02-02-deterministic-runner.md) |
| [RK-02-04](../features/RK-02-04-paired-statistics.md) | Paired group statistics | [RK-02-03](../features/RK-02-03-isolated-scorer.md), [RK-02-07](../features/RK-02-07-shared-intervals.md) |
| [RK-02-05](../features/RK-02-05-resource-protocol.md) | Resource and latency protocol | [RK-02-02](../features/RK-02-02-deterministic-runner.md) |
| [RK-02-06](../features/RK-02-06-cli.md) | Command line for validate, run and compare | [RK-02-04](../features/RK-02-04-paired-statistics.md), [RK-02-05](../features/RK-02-05-resource-protocol.md) |
| [RK-02-07](../features/RK-02-07-shared-intervals.md) | Wilson interval and paired comparison of groups | [RK-01-01](../features/RK-01-01-workspace-scaffold.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
