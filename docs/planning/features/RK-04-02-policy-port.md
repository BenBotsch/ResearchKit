---
id: RK-04-02
title: "Policy port for mandatory questions, stop and escalation"
epic: RK-04
status: done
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

- [x] A declined question is not asked again
- [x] A mandatory safety question precedes every ranked question
- [x] The two labs use different stop rules with the same engine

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
- 2026-12-31: `Policy` and `next_step` were added to `bb-research-interview` with [ADR-024](../../adr/ADR-024-interview-policy.md), which needs the confirmation of the maintainer. The tests `test_declined_not_repeated`, `test_mandatory_first` and `test_budget_end_lists_open_facts` cover the required cases. All checks passed locally on Windows with Python 3.12 and 3.13, with 1006 tests passed and one skipped that needs Unix sockets, and on Linux with Python 3.12 and 1007 tests. Thirty-two defects were built into copies of the module. The first run missed two of them, `verified` as a settled state and a single text instead of a list of topics. A test was added and another one corrected, and the repeated run found all of them.
- 2026-12-31: The third criterion is met in part. `test_same_engine_with_different_stop_rules` uses two invented policies. A script that was not kept also ran sample policies on the constructed cases of both labs. The clinical one used the triggers of the labels and escalated in exactly the 4 of 12 episodes that the labels name. This shows that the engine applies given rules, and says nothing about their quality. The legal one stopped in `sale-017` after three questions. The rules that the labs really use follow in their own repositories, so the criterion stays open until then or until the maintainer accepts this evidence.
- 2026-12-31: Known limits. A clarification is asked once, also if a new contradiction appears later. A question without a recorded answer is returned again and does not count towards the budget. Time and memory were not measured. Baseline, model, memory limit and cancellation of the definition of done do not apply, because the package runs no method and writes no files. No CI run exists yet for this change, because it was not pushed.
- 2026-12-31: The maintainer accepted ADR-024 and the evidence with sample policies for the third criterion. The rules that the labs really use are still part of their own features.
