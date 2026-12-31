# ADR-025 Question selection

Status: accepted

Date: 2026-12-31

## Context

The guide gives the formulas for information gain and utility and an example. It leaves open how the gain is normalised, what happens if only some questions have an estimate, how ties are decided and how the origin of an estimate is shown.

## Decision

- `rank` orders only the questions that `next_step` returned. A mandatory question is not ranked.
- A lab passes one `Forecast` per question, the joint distribution of answer and target for the existing evidence. The entropy before the question follows from the same table, so the gain cannot be negative.
- The gain is divided by the entropy of equally likely targets, $\log_2$ of their number. The divisor is fixed during a study.
- Relevance, effort and sensitivity lie between 0 and 1. The weights are not negative and have no default value, because the study fixes them.
- The utility decides only if every permitted question has a forecast. Otherwise the priority list decides about all of them. The result names the basis.
- Utilities that agree to nine decimal places are equal, and the priority list decides between them.
- A forecast names training cases or a documented simulator as its origin. Training cases have to belong to the partition `train` of a split. The group of the interviewed case is refused, also if the priority list decides in the end.
- All forecasts of a step need the same targets and the same distribution of the target. Otherwise they describe different evidence.

## Alternatives

A division by the remaining entropy would be the share of the open uncertainty. It would raise a tiny gain to 1 when the target is almost certain, and effort would lose its influence. A gain of zero for a question without a forecast would look like a measurement. An estimator in the package would fix a model, for example naive Bayes, before a lab has shown which one it needs.

## Consequences

The lab estimates the table for the current evidence. With few matching cases the estimated gain is too high on average, and the package does not correct this. The lab reports how many cases stand behind a forecast.

Answers such as `unknown` or `declined` need their own row. Without it, the forecasts can disagree about the target and are refused. The same applies to smoothing that adds a different total to each table.

One missing forecast switches the whole step to the priority list. The report of a study counts how often each basis was used.

The package checks the named origin only. It cannot show that the numbers were calculated from these cases.

The ranking looks one question ahead. It does not find two questions that help only together.

## Origin

The choices were made during RK-04-03. The maintainer accepted them on 2026-12-31.
