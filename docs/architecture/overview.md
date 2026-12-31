# Architecture

ResearchKit is a public repository with independently installable packages, versioned schemas, conformance tests and reusable workflows. Each lab is a modular monolith that starts on its own. Packages are installed at build time. If the central registry fails, reproducible builds must still work from locally archived and verified wheels.

## Packages

| Proposed distribution | Contains | Explicitly outside |
|---|---|---|
| `bb-research-contracts` | Identifiers, time values, data manifest, RunSpec, MetricSpec, result status, JSON Schema | Torch, network, databases |
| `bb-research-bench` | Deterministic runners, split check, paired statistics, resource protocol | Domain gold labels, thresholds |
| `bb-research-artifacts` | Local store, checksums, atomic publication, optional S3 | Approval of external access |
| `bb-research-evidence` | Passages, sources, statements, contradictions, validity intervals | Rules of legal interpretation, medical priorities |
| `bb-research-interview` | Questions, answer states, cost budget, selection strategies | Mandatory questions, clinical escalation |
| `bb-research-retrieval` | Ports for BM25, embeddings and reranking, RRF, recall and nDCG | Norm graph, patient cohort |
| `bb-research-uncertainty` | Calibration, abstention, Brier score, risk-coverage | Domain-specific risk limits |
| `bb-research-integrations` | Separate extras for MLflow, OpenTelemetry, inference and storage | Mandatory cloud accounts |
| `bb-research-testkit` | Fake clock, mini datasets, fault injection, consumer contract tests, simulated interviews | Protected test cases |
| `@benbotsch/research-ui` | Optional generated TypeScript types, run comparison, source card | Complete interfaces of the five labs |

The first release needs contracts, bench and testkit only. The testkit uses the interview package, so both are released together. The other rows are target boundaries. A feature moves into ResearchKit when two real users share its meaning and its error cases. Immutable formats are agreed early, and a class with a single user stays in its lab.

Both interview projects know the states `unknown`, `denied`, `reported` and `verified`. Whether a statement is sufficient for a legal check or whether a clinical question is mandatory is decided by the policy of the lab. A shared method such as `decide_case(domain, ...)` with many case distinctions would break this boundary.

## Target layout of this repository

Directories are created by the feature that fills them.

```text
ResearchKit/
  pyproject.toml
  uv.lock
  packages/
    contracts/{pyproject.toml,src/bb_contracts/,tests/}
    bench/{pyproject.toml,src/bb_bench/,tests/}
    testkit/{pyproject.toml,src/bb_testkit/,tests/}
    artifacts/{pyproject.toml,src/bb_artifacts/,tests/}
    interview/{pyproject.toml,src/bb_interview/,tests/}
  schemas/{v1/,examples/,invalid/}
  compatibility/{consumers.toml,fixtures/}
  docs/{adr/,migration/,api/}
  .github/workflows/{ci.yml,consumer.yml,release.yml}
```

## Target layout of a lab

```text
<Lab>/
  apps/{api/,web/,cli/}
  src/<name>/{domain/,application/,ports/,adapters/,bootstrap/}
  protocols/<task>/v1/{protocol.yaml,metrics.yaml,splits.json}
  plugins/{baseline/,candidate/}
  data/{manifests/,synthetic_examples/}
  research/{hypotheses/,papers/,ablations/,findings/}
  tests/{unit/,contracts/,integration/,regression/,e2e/}
  reports/{figures/,tables/,limitations.md}
  docs/{architecture/,adr/,examples/}
  deploy/
```

The guide places the backlog in `docs/backlog/`. All six repositories use `docs/planning/` instead, because it holds epics, features and the definition of done next to the backlog.

## Design patterns with their acceptance test

| Problem | Pattern | Implementation and test |
|---|---|---|
| Replace a model or database | Ports and adapters, dependency inversion | The domain imports no vendor SDK. The same test runs with a fake and a real adapter. |
| Compare algorithms | Strategy | The configuration selects a registered strategy, all strategies get the same input. |
| Assemble objects | Composition root and factory | Only `bootstrap/` creates concrete clients. There is no globally editable registry. |
| Repeat expensive steps | Pipeline with immutable intermediate products | After a parser change, only dependent indexes and outputs are recomputed. |
| Domain states of a case | State machine | An invalid transition from draft to publication fails. |
| Long jobs | Command and idempotent processing | Repeated delivery creates exactly one valid publication. |
| Side effects of database writes | Transactional outbox for asynchronous operation | Status and event share a transaction, the consumer removes duplicates. |
| External formats change | Anti-corruption layer | FHIR, DICOM, legal XML and simulator formats are translated at the boundary. |
| Metrics and limits | Decorator | Time and memory are measured without changing model code. |
| Try new algorithms | Shadow mode and feature flag | The candidate writes its own result set and does not affect reference decisions. |

A single process with a command line is sufficient for local experiments. Separate workers are justified by GPU load, fragile decoders or special data rights. Untrusted media need process isolation from the start.

## Shared user interface

The interface uses React, TypeScript, Vite, a client generated from OpenAPI, React Flow for graphs, ECharts for interactive curves and FigureKit for static publications. The basic view has a list of studies, the A/B comparison, a view of single errors and a page about data and rights. Each comparison first shows the state of the data, the test population, the primary metric, the interval and the failures. Costs and resources follow in a second area, and single examples come last. Keyboard operation, text alternatives and patterns in addition to colours are required.

| Lab | Domain view | Central interaction |
|---|---|---|
| LexReason | Timeline, element matrix, source excerpt | Change the date and highlight affected statements |
| ClinicalReasoningLab | Dialogue, record history, draft | Compare hidden reference and omissions after completion |
| DigitalTwinRL | Synchronised time series | Select the same moment in all strategies |
| MediaForensicsLab | Timeline and signal tracks | Open evidence windows and missing modalities |
| SyntheticDataLab | Learning curve and distribution view | Change the real amount or the synthetic share |
