# Benchmarks and model changes

## Requirements for a fair comparison

Hypothesis, scope, exclusions, minimum improvement, primary metric and maximum acceptable harm are fixed before the first result. Changes to a protocol are justified in the Git history. There is no overall score across domains that offsets legal errors against lower GPU cost.

```mermaid
flowchart TD
    H["Freeze hypothesis and budget"] --> D["Check data rights and groups"]
    D --> V["Train and development"]
    V --> K["Fix candidate and threshold"]
    K --> T["Sealed test with baseline"]
    T --> P["Paired comparison and error analysis"]
    P --> G{"Criteria met?"}
    G -->|Yes| R["Review and versioned report"]
    G -->|No| N["Document negative result"]
    N --> H
```

| Suite | Purpose | Data | Execution |
|---|---|---|---|
| smoke | Installation and contract check | Small constructed edge cases | Each pull request, CPU, offline |
| regression | Reproduce known errors | Public versioned fixtures | Pull requests with affected components |
| development | Model selection and ablations | Train and dev, any number of runs, tests logged | Manual or scheduled |
| release | Final statement | Previously untouched holdout | Controlled release job |
| external | Transferability | Different source, time, institution, generator or climate | Before any broader statement |

A public test with published labels is a regression suite. New scientific statements need fresh or externally managed test cases. After failed test cases have been inspected, they move into the development set of the next generation, and the historical evaluation is kept.

## Unit of comparison

| Lab | Unit of separation in the split | Evaluation | Stress test |
|---|---|---|---|
| LexReason | Base case with variants, family of norm changes | Family bootstrap | Change of law, incomplete date |
| ClinicalReasoningLab | Patient with all visits, clinic if applicable | Patient bootstrap | Missing units, contradictory statements |
| DigitalTwinRL | Complete weather block, building, period | Scenarios and training seeds, hierarchical | Price change, sensor outage, model deviation |
| MediaForensicsLab | Connected groups of original, identity and derivatives | Origin or identity cluster | New codec, unknown generator |
| SyntheticDataLab | Real source group before any transformation | Real test groups and generator seeds | Rare class, new machine |

Cases that belong to several groups are merged through connected components. If one component covers almost the whole dataset, the task or the data basis changes and the limitation is documented. A larger number of single images does not replace independent origins.

## Statistics

For paired scores $s$ per independent unit $i$, the difference is

$$
\Delta=\frac{1}{n}\sum_{i=1}^{n}(s_{B,i}-s_{A,i}).
$$

Cost metrics state their desired direction. The bootstrap uses the same drawn groups for A and B. Non-additive metrics such as PR-AUC are recomputed from the drawn raw predictions. Time dependence calls for a block bootstrap, independent paired binary results for McNemar and many confirmatory comparisons for a correction such as Holm. Interval, effect size and number of cases are always stated. With few groups, single results and uncertainty are disclosed.

- **Error rates.** Planned cases stay in the denominator. Technical failures, abstentions and wrong answers are reported separately. Conditional quality always appears next to coverage.
- **Calibration.** The Brier score is the mean of $(p_i-y_i)^2$. Reliability diagram and ECE use bin limits fixed in advance. The calibrator is fitted on separate validation data. Temperature scaling, Platt scaling and isotonic regression are compared.
- **Uncertainty.** Ensembles, MC dropout and conformal prediction sets are optional strategies. Conformal guarantees depend on conditions such as exchangeability, so coverage is measured again after a distribution shift.
- **Performance.** Cold start is separate, warm-up is fixed, parallelism and batch size are equal and the GPU is synchronised before timing. Reports contain p50, p95, throughput, peak RAM and VRAM, tokens, model size and cost per successful case.
- **Randomness.** A pilot with several seeds comes first. The sample size then follows from the observed spread and the smallest relevant difference. Reinforcement learning also uses the interquartile mean and performance profiles from [Agarwal et al.](https://arxiv.org/abs/2108.13264).

## Example of an update decision

This rule and its numbers are invented. The minimum gain is two percentage points, the lower bound of the paired 95 percent interval lies above zero, mandatory edge cases show no regression and p95 is at most 20 percent slower. A reaches 80 percent and B reaches 83 percent, with an interval of −1 to +7 percentage points for the difference. B remains a candidate, because the better point estimate does not satisfy the rule. A study that has to show at least two points with statistical support needs a lower bound above two points.

## Adding a method

1. Record paper, licence, claimed improvement, expected errors and compute budget in `research/papers/`.
2. Write an adapter with a stable ID. Training access uses a separate fit port, and inference has no access to labels.
3. Add tests for empty input, wrong version, timeout, damaged artifact and reproducible output.
4. Replay identical data and settings on the development suite and change one component only.
5. Distinguish two modes. Equal resources answer the question of efficiency. An equal tuning budget per model answers the question of the best possible performance.
6. Lock thresholds before the final test and run baseline and candidate in the same context.
7. Document result, negative findings, cost, limits and migration. The reference configuration changes only after a domain review.
8. Keep old weights, container digests and configurations referable as far as the licence permits.

If data and model change together, a 2×2 experiment runs the old and the new model on the old and the new corpus, provided that all combinations are permitted. It shows whether better data or the new model caused the result.
