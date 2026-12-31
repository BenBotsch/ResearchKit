# Adaptive interviews

LexReason and ClinicalReasoningLab both keep an immutable log of question, answer, time, origin and corrections. A new contradiction does not silently replace the old statement. The current state is a versioned projection of the log. Answers have several states, for example reported, denied, unknown, declined, not collected or contradictory.

The log and the projection are implemented in [`bb-research-interview`](../../packages/interview/README.md) and described in [ADR-023](../adr/ADR-023-interview-log.md). The port for the rules of a lab and the removal of questions follow [ADR-024](../adr/ADR-024-interview-policy.md). The ranking follows [ADR-025](../adr/ADR-025-question-selection.md). The answer simulator belongs to [`bb-research-testkit`](../../packages/testkit/README.md) and follows [ADR-026](../adr/ADR-026-answer-simulator.md).

For existing evidence $E$, target variable $Y$, question $q$ and answers $a$, the information gain is

$$
IG(q)=H(Y\mid E)-\sum_a P(a\mid E,q)H(Y\mid E,q,a).
$$

Normalised information gain, relevance $R$, effort $C$ and sensitivity $S$ give the optional ranking

$$
U(q)=\alpha IG(q)+\beta R(q)-\gamma C(q)-\delta S(q).
$$

1. Domain rules check stop, escalation and mandatory questions before any optimisation.
2. Questions that were answered, declined or are not permitted are removed. A contradiction may trigger an explicit clarification question.
3. Answer distributions are estimated from training cases or a documented simulator. Without them, a priority list from the domain is used.
4. A question is shown with its reason, selectable answers and the option "unknown". Free text is structured as a proposal that needs confirmation.
5. At the end of the budget, unresolved mandatory facts stay visible. The system may abstain.
6. In the benchmark, all strategies query the same hidden facts. The answer simulator sees the gold label only when the simulation cannot work without it. The interviewing model never sees it.

An example with invented values shows the effect of effort. Two questions have a normalised information gain of 0.40 and 0.34. With an effort of 0.8 and 0.1, a weight of 0.2 and otherwise equal values, the second question scores 0.32 and the first 0.24. A mandatory safety question takes precedence regardless of the score.
