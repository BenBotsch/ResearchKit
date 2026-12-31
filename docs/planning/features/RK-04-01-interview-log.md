---
id: RK-04-01
title: "Immutable interview log and versioned projection"
epic: RK-04
status: done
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

- [x] A new contradiction keeps the older statement
- [x] The same log and projection version yield the same state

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
- 2026-12-31: The package `bb-research-interview` was added with [ADR-023](../../adr/ADR-023-interview-log.md), which needs the confirmation of the maintainer. The tests `test_contradiction_is_kept` and `test_projection_is_deterministic` cover the acceptance criteria. All checks passed locally on Windows with Python 3.12 and 3.13, with 964 tests passed and one skipped that needs Unix sockets, and on Linux with Python 3.12 and 965 tests. Twenty-seven defects were built into copies of the package. The first run missed one of them, a value that is not canonical JSON, and a test was added. The repeated run found all of them.
- 2026-12-31: A script that was not kept wrote the constructed cases of both labs into logs. The 12 clinical episodes led to 150 entries, and the derived contradictions were exactly the two that the labels name. The 9 facts of the legal case `sale-017` kept their states. Neither lab uses the package yet.
- 2026-12-31: Known limits. Repeated measurements with different values under one topic count as a contradiction, and texts are compared exactly. Time, memory and very long logs were not measured. Baseline, model, memory limit and cancellation of the definition of done do not apply, because the package runs no method and writes no files. LX-01-05 is still in review, because its criterion about published wheels is open. This does not affect the log. No CI run exists yet for this change, because it was not pushed.
- 2026-12-31: The maintainer accepted ADR-023.
