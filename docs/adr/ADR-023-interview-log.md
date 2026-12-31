# ADR-023 Interview log and projection

Status: accepted

Date: 2026-12-31

## Context

LexReason and ClinicalReasoningLab need the same record of an interview. The guide names its fields and the states of an answer. It leaves open which states are recorded, what counts as a contradiction and how a correction differs from one.

## Decision

- The package `bb-research-interview` contains the log and its projection. It depends on `bb-research-contracts` only and writes no files.
- The log only grows. The number of an entry is its position. A new entry must not be earlier than the last one.
- `contradictory` is derived and never recorded. This matches ADR-006 of ClinicalReasoningLab. `not_collected` can be recorded, and it is also the state of a topic without an entry.
- `reported`, `verified` and `denied` have a value, and the value of `denied` is `false`. The other states have none.
- Two current entries of a topic with different values are a contradiction, also if one of them is verified. `5` and `5.0` are equal. A quantity without a unit differs from one with a unit.
- An entry loses its effect only when a later one names it in `corrects`. One entry can correct several older ones, so an answer to a clarification question can resolve a contradiction. It may come from another origin, and the log shows both.
- A later answer without a value, for example `declined`, does not remove an earlier statement. Both stay current. Without a statement, the last answer counts.
- `project` requires a version of its rules, and the result names it together with the digest of the log. A published version is never changed.

## Alternatives

A state that is updated in place would be simpler, but it would lose the earlier statement. If the last statement always counted, a contradiction would disappear silently. If a verified value always counted more, the package would rate sources, which is a decision of the lab. A stored state `contradictory` could disagree with the entries behind it.

## Consequences

The package treats every topic as a fact that does not change during the interview. Repeated measurements with different values under one topic appear as a contradiction. The lab gives them separate topics or records only the one that it needs.

Texts are compared exactly. The lab has to structure free text before it records it, otherwise two spellings contradict each other.

The log does not restrict who may correct a verified value. A lab that needs such a rule checks it before it appends the entry.

The format `interview-log@1` belongs to this package and is not part of the schemas in `schemas/`. The digest shows a change only if it is stored somewhere else. The log contains personal answers, so the lab decides about access, storage and deletion.

## Origin

The choices were made during RK-04-01. The maintainer accepted them on 2026-12-31.
