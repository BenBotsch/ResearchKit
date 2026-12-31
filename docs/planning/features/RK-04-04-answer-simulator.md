---
id: RK-04-04
title: "Answer simulator for fair comparison"
epic: RK-04
status: planned
priority: p1
owner: unassigned
depends_on: [RK-04-03]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-04-04 Answer simulator for fair comparison

Epic [RK-04](../epics/RK-04-interview.md) Interview state and policies

## Goal

Let all strategies query the same hidden facts.

## Scope

- Simulator with frozen facts per case
- Budget for the number of questions
- Separation of the reference label from the interviewing model

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] The same question returns a consistent answer
- [ ] The interviewing model never sees the reference label

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `consistent_answers`
- `label_not_visible`

## Expected artifacts

- `packages/testkit/src/bb_testkit/answers.py`

## Depends on

- [RK-04-03](RK-04-03-question-selection.md) Question selection by information gain and cost

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
