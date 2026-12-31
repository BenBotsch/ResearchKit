---
id: RK-04-03
title: "Question selection by information gain and cost"
epic: RK-04
status: done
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

- [x] The worked example ranks the second question with 0.32 above the first with 0.24
- [x] Answer distributions come from training cases or a documented simulator only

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
- 2026-12-31: `rank`, `Forecast` and `Preferences` were added to `bb-research-interview` with [ADR-025](../../adr/ADR-025-question-selection.md), which needs the confirmation of the maintainer. `test_worked_example` builds two forecasts with a gain of 0.40 and 0.34 and gets the utilities 0.24 and 0.32. `test_fallback_priority_list` covers missing forecasts. `test_answer_distribution_needs_training_cases`, `test_other_origins_are_refused` and `test_interviewed_case_is_not_a_training_case` cover the second criterion. All checks passed locally on Windows with Python 3.12 and 3.13, with 1070 tests passed and one skipped that needs Unix sockets, and on Linux with Python 3.12 and 1071 tests. Forty-four defects were built into copies of the module. The first run missed four of them, among them the limit of the gain against rounding. Tests were added, and the repeated run found all of them.
- 2026-12-31: Negative finding. A script that was not kept interviewed the 12 constructed clinical episodes with 43 topics, a budget of 30, invented ratings and counts from the other episodes. It had no mandatory questions on purpose. In `intake-05`, neither the utility nor an alphabetical priority list reached the escalation within the budget. The ranking therefore does not replace mandatory safety questions. After a few answers, no matching training case was left in most episodes, and the priority list took over. The run shows the mechanics only and is no comparison of the two orders.
- 2026-12-31: Known limits. The package checks the named origin of a forecast and cannot show that the numbers were calculated from it. Gains from few cases are too high on average and are not corrected. The ranking looks one question ahead. The legal cases were not used in the probe. Time and memory were not measured. Baseline, model, memory limit and cancellation of the definition of done do not apply, because the package runs no method and writes no files. No CI run exists yet for this change, because it was not pushed.
- 2026-12-31: The maintainer accepted ADR-025.
