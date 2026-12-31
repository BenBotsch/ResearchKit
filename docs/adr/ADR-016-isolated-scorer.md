# ADR-016 Isolated scorer

Status: accepted

Date: 2026-12-31

## Context

The guide wants the reference labels to be released only after the predictions are final. It asks for separate processes, separate file permissions and immutable predictions. It also counts a missing answer as not solved and reports the coverage. It does not say how a package can enforce the separation or how other metrics treat a missing answer.

## Decision

- `score` is a function that a lab calls in a second process. A process has one role until it ends. `execute` and `load_strategies` make it a strategy process, `score` makes it a scorer process, and the other role is then refused.
- `execute` takes a list `unreadable`. The run only starts if the operating system denies the process the access to these files. A missing file is an error, because its path may be wrong.
- The caller passes a function that reads the labels. It is called after the state of the run, the protocol, the split and the digest of the predictions were checked.
- The labels define the expected cases. They have to cover exactly the groups of the partition, and every labelled case needs exactly one prediction. Every deviation is refused, and nothing is written.
- `scores.jsonl` starts with `coverage@1`, the share of answered cases. Every metric of the protocol follows with two values, one for all planned cases and one for the stratum `answered`. The function has no option to leave one of them out.
- A `Grader` of the lab turns an answer and its label into a number. It also names the number of an abstained or failed case, because 0 is the worst value of a hit rate and the best one of an error rate. With the policy `undefined`, one missing case leaves the value for all cases undefined with the reason `missing_case`.
- A metric without a grader is stored as undefined with the reason `not_measured`. Without any answer, the value for `answered` is undefined with the reason `no_answered_case`.
- An error of a grader is not a result of the strategy. The run stays `running` and can be scored again after the correction.
- The only aggregation is `mean`. Another one is refused if a grader is given for it.

## Alternatives

A scorer that starts its own child process would hide the boundary, but the package would have to import the rules of a lab by name, and both processes would still run as the same user. A default of 0 for missing cases would be shorter and would reward failures in every error rate. A separate file for the coverage could be left out of a report.

## Consequences

The role protects against mistakes and not against an attack. A strategy could change it, because it shares its process with the runner. The protection of real holdouts comes from a second user or a container, and `unreadable` checks this at the start of a run. It does not cover copies of the labels in other places.

Someone who changes both `predictions.jsonl` and `run.json` is only noticed if the caller passes the digest that `execute` returned.

The scorer does not know the digest of the label file. A lab has to compare its labels with the dataset manifest. It does not notice a case that is missing in both the run and the labels.

The scores have no intervals, because the cases of a group depend on each other. RK-02-04 adds the statistics for groups. It also needs the values of single cases, which `scores.jsonl` does not contain.

ADR-015 announced a separate process and a hard time limit for this feature. The separate process is covered by the role. The hard time limit is still missing and belongs to the resource protocol in RK-02-05.

## Origin

The choices were made during RK-02-03. The maintainer accepted them on 2026-12-31.
