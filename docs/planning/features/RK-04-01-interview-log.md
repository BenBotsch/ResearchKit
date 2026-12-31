---
id: RK-04-01
title: "Immutable interview log and versioned projection"
epic: RK-04
status: planned
priority: p1
owner: unassigned
depends_on: [RK-01-06, LX-01-05, CL-01-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-04-01 Immutable interview log and versioned projection

Epic [RK-04](../epics/RK-04-interview.md) Interview state and policies

## Goal

Record questions and answers without silently replacing contradictions.

## Scope

- Log of question, answer, time, origin and correction
- States reported, denied, unknown, declined, not collected, contradictory and verified
- Versioned projection of the current state

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A new contradiction keeps the older statement
- [ ] The same log and projection version yield the same state

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `contradiction_is_kept`
- `projection_is_deterministic`

## Expected artifacts

- `packages/interview/`

## Depends on

- [RK-01-06](RK-01-06-schema-export-and-compatibility.md) Schema export with valid, invalid and older examples
- [LX-01-05](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/features/LX-01-05-temporal-mini-suite.md) Offline mini suite and first report
- [CL-01-01](https://github.com/BenBotsch/ClinicalReasoningLab/blob/develop/docs/planning/features/CL-01-01-clinical-interview-fixtures.md) Constructed clinical interview fixtures

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
