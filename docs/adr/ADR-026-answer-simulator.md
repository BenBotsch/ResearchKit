# ADR-026 Answer simulator

Status: accepted

Date: 2026-12-31

## Context

A comparison of question strategies is fair only if all of them ask for the same hidden facts under the same rules and budget. The interviewing model must never see the reference label. The guide does not say how the strategy is kept away from the facts or what the simulator answers if it has no fact.

## Decision

- `interview` in `bb-research-testkit` runs the whole interview with `next_step`. The strategy is a function that gets the permitted questions and the projected state and returns the reference of one question. It never receives the facts, the simulator or the case number.
- A mandatory question is asked without the strategy. Any other choice than a permitted question ends the call with an error.
- An answer depends on the question only, not on the order, the time or a random number. Several facts about one topic are given together, so a contradiction appears in the log.
- A question without a fact leads to `not_collected`, and a clarifying one to `unknown`. The simulator does not invent an answer, and the question counts towards the budget.
- An answer to a clarifying question is a separate fact. If it has a value, it corrects all current entries of the topic. Otherwise the contradiction stays.
- The result contains the log, the end and the digest of the facts.

## Alternatives

If the strategy got a simulator with a method `ask`, it could also read the facts behind it. A choice by a language model as the simulated person would sound more natural, but the same question could lead to different answers. A lab can still change the wording outside this package.

## Consequences

The testkit now depends on `bb-research-interview`, so a release of the testkit needs both. The simulator belongs to benchmark code of a lab as well and not only to its tests.

The separation applies to the arguments of the strategy. Code in the same process could still search the memory or read a file. A strategy that is not trusted needs its own process and no access to the files with the facts.

The package cannot recognise a label among the facts. The lab builds the facts without it. The lab also leaves out what was not known yet at the time of the interview.

A misspelled topic in the catalogue looks like a missing fact. The lab checks its catalogue against its facts.

A result covers the simulator only. It says nothing about real conversations.

## Origin

The choices were made during RK-04-04 and were accepted by the maintainer on 2026-12-31.
