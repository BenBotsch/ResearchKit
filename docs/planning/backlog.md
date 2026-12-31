# Backlog

This file lists all features of ResearchKit. The feature files contain scope, acceptance criteria and tests. The next features are [RK-07-02](features/RK-07-02-first-release.md) and [RK-01-05](features/RK-01-05-prediction-evidence-score-review.md).

`ready` means that all dependencies are done. `idea` means that the feature needs a separate decision before it is planned. The order within an epic follows the dependencies. Dependencies between features are binding, those between epics give orientation. The [roadmap](roadmap.md) shows the order across all repositories.

## [RK-01](epics/RK-01-contracts.md) Contracts and schema export

Every lab describes data, splits, runs, predictions and scores with the same versioned records, so results stay comparable and machine-checkable.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-01-01](features/RK-01-01-workspace-scaffold.md) | uv workspace with the first three packages | done | p0 | none |
| [RK-01-02](features/RK-01-02-identity-and-digest.md) | Identifiers, time values and canonical digests | done | p0 | RK-01-01 |
| [RK-01-03](features/RK-01-03-dataset-and-split-manifest.md) | DatasetManifest and SplitManifest | done | p0 | RK-01-02 |
| [RK-01-04](features/RK-01-04-protocol-component-run.md) | Protocol, ComponentSpec, MetricSpec and RunSpec | done | p0 | RK-01-03 |
| [RK-01-05](features/RK-01-05-prediction-evidence-score-review.md) | Prediction, Evidence, Score, Artifact and Review | in_progress | p0 | RK-01-04 |
| [RK-01-06](features/RK-01-06-schema-export-and-compatibility.md) | Schema export with valid, invalid and older examples | planned | p0 | RK-01-05 |

## [RK-02](epics/RK-02-offline-runner.md) Offline runner and paired comparison

Run a baseline and a candidate on identical cases without network access and compare them with honest uncertainty.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-02-01](features/RK-02-01-strategy-catalogue.md) | Strategy discovery against an approved catalogue | planned | p0 | RK-01-06 |
| [RK-02-02](features/RK-02-02-deterministic-runner.md) | Deterministic offline runner | planned | p0 | RK-02-01 |
| [RK-02-03](features/RK-02-03-isolated-scorer.md) | Scorer isolated from the model process | planned | p0 | RK-02-02 |
| [RK-02-04](features/RK-02-04-paired-statistics.md) | Paired group statistics | planned | p0 | RK-02-03, RK-02-07 |
| [RK-02-05](features/RK-02-05-resource-protocol.md) | Resource and latency protocol | planned | p0 | RK-02-02 |
| [RK-02-06](features/RK-02-06-cli.md) | Command line for validate, run and compare | planned | p0 | RK-02-04, RK-02-05 |
| [RK-02-07](features/RK-02-07-shared-intervals.md) | Wilson interval and paired comparison of groups | done | p0 | RK-01-01 |

## [RK-03](epics/RK-03-consumer-matrix.md) Wheels and consumer matrix

Prove that labs use published packages and not a neighbouring checkout.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-03-01](features/RK-03-01-testkit.md) | Test kit for consumers | planned | p1 | RK-02-06 |
| [RK-03-02](features/RK-03-02-wheel-build-and-archive.md) | Wheel build, verification and archive | planned | p1 | RK-03-01 |
| [RK-03-03](features/RK-03-03-consumer-suites.md) | Mini suites of LexReason and SyntheticDataLab | planned | p1 | RK-03-02, LX-01-05, SY-01-04 |
| [RK-03-04](features/RK-03-04-release-and-rollback.md) | Release process with rollback | planned | p1 | RK-03-03 |

## [RK-04](epics/RK-04-interview.md) Interview state and policies

Share the mechanics of adaptive questioning between LexReason and ClinicalReasoningLab while the domain rules stay local.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-04-01](features/RK-04-01-interview-log.md) | Immutable interview log and versioned projection | planned | p1 | RK-01-06, LX-01-05, CL-01-01 |
| [RK-04-02](features/RK-04-02-policy-port.md) | Policy port for mandatory questions, stop and escalation | planned | p1 | RK-04-01 |
| [RK-04-03](features/RK-04-03-question-selection.md) | Question selection by information gain and cost | planned | p1 | RK-04-02 |
| [RK-04-04](features/RK-04-04-answer-simulator.md) | Answer simulator for fair comparison | planned | p1 | RK-04-03 |

## [RK-05](epics/RK-05-artifacts-and-tracking.md) Local artifacts and MLflow adapter

Store results safely on a local disk and make external tracking optional.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-05-01](features/RK-05-01-local-store.md) | Local artifact store with atomic publication | planned | p2 | RK-02-06 |
| [RK-05-02](features/RK-05-02-mlflow-adapter.md) | Optional MLflow adapter | planned | p2 | RK-05-01 |
| [RK-05-03](features/RK-05-03-tracing-allowlist.md) | Tracing with a field allowlist | planned | p2 | RK-05-01 |
| [RK-05-04](features/RK-05-04-restore-exercise.md) | Restore exercise with a mini study | planned | p2 | RK-05-01 |

## [RK-06](epics/RK-06-api-and-comparison-view.md) API and React comparison view

Show study results so that invalid comparisons cannot be presented as a win.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-06-01](features/RK-06-01-http-api.md) | HTTP API for studies, runs and reviews | planned | p2 | RK-03-04 |
| [RK-06-02](features/RK-06-02-comparison-view.md) | Study list and A/B comparison | planned | p2 | RK-06-01 |
| [RK-06-03](features/RK-06-03-mcp-server.md) | Read-only MCP server | planned | p2 | RK-06-01 |

## [RK-07](epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

Let the existing repositories and the new labs share code, rules and findings without depending on each other's checkout.

| Feature | Title | Status | Priority | Depends on |
|---|---|---|---|---|
| [RK-07-01](features/RK-07-01-findings-register.md) | Findings register of the portfolio | done | p1 | none |
| [RK-07-02](features/RK-07-02-first-release.md) | First release of contracts and bench | in_progress | p1 | RK-01-03, RK-02-07 |
| [RK-07-03](features/RK-07-03-voicedesk-pilot.md) | VoiceDesk as the first consumer | planned | p1 | RK-07-02 |
| [RK-07-04](features/RK-07-04-further-consumers.md) | Further consumers of the shared statistics | planned | p2 | RK-07-03 |
| [RK-07-05](features/RK-07-05-template-drift.md) | Drift report for template files | planned | p2 | none |

## Dependencies on other repositories

| Feature | Repository | Title |
|---|---|---|
| [CL-01-01](https://github.com/BenBotsch/ClinicalReasoningLab/blob/develop/docs/planning/features/CL-01-01-clinical-interview-fixtures.md) | ClinicalReasoningLab | Constructed clinical interview fixtures |
| [LX-01-05](https://github.com/BenBotsch/LexReason/blob/develop/docs/planning/features/LX-01-05-temporal-mini-suite.md) | LexReason | Offline mini suite and first report |
| [SY-01-04](https://github.com/BenBotsch/SyntheticDataLab/blob/develop/docs/planning/features/SY-01-04-mini-suite.md) | SyntheticDataLab | Offline mini suite as a ResearchKit consumer |
