---
id: RK-04-03
title: "Question selection by information gain and cost"
epic: RK-04
status: planned
priority: p1
owner: unassigned
depends_on: [RK-04-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-04-03 Question selection by information gain and cost

Epic [RK-04](../epics/RK-04-interview.md) Interview state and policies

## Goal

Rank permitted questions by a documented utility.

## Scope

- Information gain IG(q) from an estimated answer distribution
- Utility U(q) from gain, relevance, effort and sensitivity
- Priority list as fallback when no distribution is available

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] The worked example ranks the second question with 0.32 above the first with 0.24
- [ ] Answer distributions come from training cases or a documented simulator only

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `worked_example`
- `fallback_priority_list`

## Expected artifacts

- `packages/interview/src/bb_interview/selection.py`

## Depends on

- [RK-04-02](RK-04-02-policy-port.md) Policy port for mandatory questions, stop and escalation

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
