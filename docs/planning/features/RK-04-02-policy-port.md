---
id: RK-04-02
title: "Policy port for mandatory questions, stop and escalation"
epic: RK-04
status: planned
priority: p1
owner: unassigned
depends_on: [RK-04-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-04-02 Policy port for mandatory questions, stop and escalation

Epic [RK-04](../epics/RK-04-interview.md) Interview state and policies

## Goal

Let each lab decide what must be asked and when to stop.

## Scope

- Port that is evaluated before any optimisation
- Removal of answered, declined and prohibited questions
- Explicit clarification question for contradictions
- Visible list of open mandatory facts at the end of the budget

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A declined question is not asked again
- [ ] A mandatory safety question precedes every ranked question
- [ ] The two labs use different stop rules with the same engine

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `declined_not_repeated`
- `mandatory_first`
- `budget_end_lists_open_facts`

## Expected artifacts

- `packages/interview/src/bb_interview/policy.py`

## Depends on

- [RK-04-01](RK-04-01-interview-log.md) Immutable interview log and versioned projection

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
