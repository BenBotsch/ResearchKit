---
id: RK-04
title: "Interview state and policies"
status: planned
priority: p1
depends_on: [LX-01, CL-01-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-04 Interview state and policies

## Goal

Share the mechanics of adaptive questioning between LexReason and ClinicalReasoningLab while the domain rules stay local.

## Acceptance

Both labs use the same engine with separate stop rules. A declined question is not repeated.

## Not in scope

No mandatory questions, no clinical escalation rules and no function that branches on the domain.

## Depends on

- [LX-01](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/epics/LX-01-applicable-version.md)
- [CL-01-01](https://github.com/BenBotsch/ClinicalReasoningLab/blob/develop/docs/planning/features/CL-01-01-clinical-interview-fixtures.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-04-01](../features/RK-04-01-interview-log.md) | Immutable interview log and versioned projection | [RK-01-06](../features/RK-01-06-schema-export-and-compatibility.md), [LX-01-05](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/features/LX-01-05-temporal-mini-suite.md), [CL-01-01](https://github.com/BenBotsch/ClinicalReasoningLab/blob/develop/docs/planning/features/CL-01-01-clinical-interview-fixtures.md) |
| [RK-04-02](../features/RK-04-02-policy-port.md) | Policy port for mandatory questions, stop and escalation | [RK-04-01](../features/RK-04-01-interview-log.md) |
| [RK-04-03](../features/RK-04-03-question-selection.md) | Question selection by information gain and cost | [RK-04-02](../features/RK-04-02-policy-port.md) |
| [RK-04-04](../features/RK-04-04-answer-simulator.md) | Answer simulator for fair comparison | [RK-04-03](../features/RK-04-03-question-selection.md) |

## Source

The epic comes from [chapter 12](../../source/12-backlog.md) of the guide.
