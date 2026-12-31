---
id: RK-04-04
title: "Answer simulator for fair comparison"
epic: RK-04
status: done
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

- [x] The same question returns a consistent answer
- [x] The interviewing model never sees the reference label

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
- 2026-12-31: `interview`, `HiddenFacts` and `Fact` were added to `bb-research-testkit` with [ADR-026](../../adr/ADR-026-answer-simulator.md), which needs the confirmation of the maintainer. `test_consistent_answers` runs two strategies in opposite order and compares the answers. `test_label_not_visible` searches everything that is reachable from the arguments of a strategy for a label that was stored among the facts by mistake. All checks passed locally on Windows with Python 3.12 and 3.13, with 1093 tests passed and one skipped that needs Unix sockets, and on Linux with Python 3.12 and 1094 tests. Twenty-two defects were built into copies of the module, and the tests found all of them. A first run was worthless, because the unchanged module was broken at that time. The script now checks the unchanged module first. The next run showed a condition without effect, which was removed.
- 2026-12-31: A script that was not kept ran the 12 constructed clinical episodes as a strategy of the benchmark runner, with sample rules from the labels, a budget of 12 and two opposite orders. Both orders escalated in exactly the 4 episodes that the labels name, and all 33 questions that both had asked led to the same answers. The legal case `sale-017` ended after three questions with sample rules. This shows the mechanics and is no comparison of strategies.
- 2026-12-31: Known limits. The separation applies to the arguments of the strategy. Code in the same process could still search the memory or read a file, so a strategy that is not trusted needs its own process. The package cannot recognise a label among the facts, and a misspelled topic looks like a missing fact. The testkit now depends on the interview package. Time and memory were not measured. Baseline, model, memory limit and cancellation of the definition of done do not apply, because the module compares no method and writes no files. No CI run exists yet for this change, because it was not pushed.
- 2026-12-31: The maintainer accepted ADR-026. The feature is done.
