# ADR-024 Policy port of the interview

Status: proposed

Date: 2026-12-31

## Context

Mandatory and escalation rules have to run before any optimisation, and each lab has its own. The guide names the order of the checks. It leaves open how a lab expresses its rules, when a question counts as repeated and what the budget counts.

## Decision

- A lab implements the protocol `Policy` with `halt`, `mandatory` and `permits`. Every method sees the projected state only.
- `next_step` applies the rules in a fixed order: stop and escalation, budget, mandatory questions, other questions. A lab cannot change this order.
- A mandatory question is returned alone, in the order of the lab. A selection strategy therefore never ranks it. Otherwise all permitted questions are returned.
- A question is asked at most once. An ordinary question is also removed as soon as its topic has an entry, whatever the state is. This prevents that a declined question returns in other words.
- A contradiction is resolved only by a question that the lab marks with `clarifies`. It is not available if a current entry of the topic is `declined`.
- The budget counts different questions in the log. Statements that nobody asked for do not count.
- Reported, denied and verified topics are settled. Every other mandatory topic is listed at the end with its state, whatever ended the interview.
- An exception of a policy is not caught, and a malformed decision raises `ValueError`. A broken rule never leads to another question.

## Alternatives

A list of rules as data would be easier to store, but it would need a small language for conditions before two labs have shown what they need. If `mandatory` only raised the score of a question, a weight could outrank a safety question. If the engine asked again after `unknown`, it would need a rule for how often, which nobody has defined.

## Consequences

An interview can end with open mandatory facts, because a person may decline or the budget may be too small. The lab decides whether it abstains in this case.

A clarification is asked once. If the topic becomes contradictory again later, the lab needs another clarifying question, otherwise the contradiction stays open.

A mandatory topic without a question in the catalogue is no error. It appears in the list of open facts. The lab checks its own catalogue.

The log does not contain the questions that were shown without an answer. The lab records `not_collected` for them, otherwise the same question is returned again and does not count towards the budget.

The package cannot check whether the rules of a lab are correct or complete.

## Origin

The choices were made during RK-04-02 and need the confirmation of the maintainer.
