# Findings register

The register collects what the repositories of the portfolio have learned, so that a new study starts from it. Negative and unresolved findings count as much as positive ones.

All results are statements of the linked repositories at the linked commit. They were not measured again. The last column is a consequence for new studies and not a proven general rule, because most results come from one dataset and one model.

| ID | Question | Result | Outcome | Evidence | Consequence |
|---|---|---|---|---|---|
| F-001 | Does a keyphrase graph improve hybrid search? | No gain in nDCG@10 on SciFact with 300 queries or on HotpotQA with 500 questions. The tuned weight of the graph was zero on both. | negative | [GraphRAGLab](https://github.com/BenBotsch/GraphRAGLab/blob/871725ca7a14721ea4badd61af73887df6c9b56d/README.md) | Test a domain graph against hybrid search without a graph, and allow the weight zero. |
| F-002 | Is hybrid search always the better baseline? | On SciFact it gained 0.030 over BM25 (0.007 to 0.054). On HotpotQA dense search alone reached 0.872 and hybrid search 0.851. | mixed | [GraphRAGLab](https://github.com/BenBotsch/GraphRAGLab/blob/871725ca7a14721ea4badd61af73887df6c9b56d/README.md) | Report BM25, dense and hybrid search for each corpus. |
| F-003 | Should the language model or code decide a request? | Rules in code decided 44 of 49 typed requests correctly, the model alone 26 of 49. | positive | [VoiceDesk](https://github.com/BenBotsch/VoiceDesk/blob/952fb1524b003f6de539e6cce230784dc409c767/README.md) | Let the model extract and let code apply binding rules. |
| F-004 | Does the design survive noisy speech? | With strong noise the rules decided 25 of 49 correctly, compared with 43 of 49 for clean speech. | negative | [VoiceDesk](https://github.com/BenBotsch/VoiceDesk/blob/952fb1524b003f6de539e6cce230784dc409c767/README.md) | Include a disturbed input in the evaluation from the start. |
| F-005 | Does the base model use the image? | It was 8.1 percentage points (6.1 to 10.0) worse than the most frequent answer without an image. | negative | [RemoteSensingVQA](https://github.com/BenBotsch/RemoteSensingVQA/blob/d0413ed188c217a8b7480ab91d4d136a285d93fe/README.md) | Always include a control group without the main input. |
| F-006 | Does learned tactic selection beat tactic frequency? | Not shown. It solved 82 to 83 of 92 problems compared with 79, with p = 0.25. | unresolved | [MathLab](https://github.com/BenBotsch/MathLab/blob/e11781d3935e453158f1d30e3dbef16c27cb82ff/README.md) | Estimate the detectable difference before the experiment. |
| F-007 | Which part of the system helps? | Every variant with the model solved all 24 samples, so the 12 problems cannot separate the variants. | unresolved | [MathLab](https://github.com/BenBotsch/MathLab/blob/e11781d3935e453158f1d30e3dbef16c27cb82ff/README.md) | Check in a pilot that the baseline neither fails nor solves everything. |
| F-008 | Can small local models prove the same problems? | `qwen3:8b` and `llama3` with 8B solved 0 of 24 problems with one attempt each. | negative | [MathLab](https://github.com/BenBotsch/MathLab/blob/e11781d3935e453158f1d30e3dbef16c27cb82ff/README.md) | Test a small model on the actual task before a design depends on it. |
| F-009 | Is the test set still informative? | ResNet18 made no error on 180 test images with two of three seeds, and the Wilson interval still reaches down to 0.979. | unresolved | [SurfaceDefectInspection](https://github.com/BenBotsch/SurfaceDefectInspection/blob/aa61ca17c207947ed35ea2db66c6caf982f3f8da/README.md) | Add harder groups once a model reaches the ceiling, and state the interval for a perfect score. |
| F-010 | Do features from domain knowledge help? | On validation data the PR-AUC of gradient boosting rose from 0.775 to 0.859, and that of logistic regression fell from 0.421 to 0.394. | mixed | [PredictiveMaintenanceMLOps](https://github.com/BenBotsch/PredictiveMaintenanceMLOps/blob/6ad9db03749901cef8bc9e5c6c0dd864f4fbfd91/README.md) | Test features for each model family separately. |
| F-011 | Does an agent find what code rules miss? | Recall rose from 28 to 72 percent on 26 requirements without false alarms, but none of the four missing conditions was found. | mixed | [ReviewGate](https://github.com/BenBotsch/ReviewGate/blob/5e1b40f2239942e2929fe4606f208e03bf002875/README.md) | Report results per rule and not only in total. |
| F-012 | Can proposals of the model be adopted unchecked? | Five of ten proposals contained a number that the model had made up. | negative | [ReviewGate](https://github.com/BenBotsch/ReviewGate/blob/5e1b40f2239942e2929fe4606f208e03bf002875/README.md) | Compare the numbers of a proposal with its source and keep the approval step. |

## Outcomes

- `positive` means that the tested idea was better than its baseline.
- `negative` means that it was not better, or that the approach failed.
- `mixed` means that the answer depends on the data, the model or the rule.
- `unresolved` means that the experiment could not decide the question.

## Adding an entry

A repository adds an entry when a study is finished, whatever its outcome. The entry names the number of cases or an interval, and it links to the evidence at a fixed commit. An ID is never reused. A result that is corrected later gets a new entry, and the old one refers to it.

Before a new study starts, its protocol names the entries that concern the same question.
