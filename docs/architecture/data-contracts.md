# Data contracts and interfaces

```mermaid
erDiagram
    DATASET ||--o{ SPLIT : defines
    SPLIT ||--o{ RUN : supplies
    PROTOCOL ||--o{ RUN : governs
    COMPONENT ||--o{ RUN : implements
    RUN ||--o{ PREDICTION : produces
    RUN ||--o{ ARTIFACT : writes
    PREDICTION ||--o{ EVIDENCE : cites
    RUN ||--o{ SCORE : measures
    SCORE }o--|| METRIC : uses
    RUN ||--o{ REVIEW : receives
```

The diagram shows the primary component of a run. Further models, prompt versions, indexes and simulators are stored in `run_components(run_id, role, component_id, digest)`. A prediction can cite several pieces of evidence, and shared evidence is linked through an association table.

| Object | Required fields | Invariants |
|---|---|---|
| DatasetManifest | id, revision, sha256, source_uri, license_ref, allowed_uses[], sensitivity, group_key, schema_rev | Origin and permitted use must be clear |
| SplitManifest | id, dataset_digest, method, seed, partitions, exclusions, digest | No group appears in different partitions |
| ComponentSpec | id, version, kind, entrypoint, digest, params, capabilities[], license_ref | The resolved configuration is archived |
| Protocol | id, version, task, input_schema, label_schema, metric_specs[], budget, stop_rules | No later change while results are compared |
| RunSpec | id, study_id, protocol_ref, components[], seed, split_ref, environment_ref, config_digest | The ID names the execution, the fingerprint names the content |
| Prediction | run_id, case_id, status, value, confidence, evidence_ids[], reason_code | Abstention has an empty value and a reason, success has a well-defined value |
| Evidence | id, source_snapshot, locator, extracted_at, valid_from, valid_to, relation | The locator points to a concrete passage, region or time span |
| MetricSpec | name, version, unit, direction, population, aggregation, missing_policy | Edge cases and denominator are documented |
| Score | run_id, metric_ref, stratum, status, estimate, n, lower, upper, method, reason_code | A missing value has a reason and is never a silent zero |
| Artifact | id, uri, media_type, size_bytes, digest, access_class, retention | The confidentiality of the source material is inherited |
| Review | artifact_digest, reviewer_role, decision, rationale, reviewed_at | A change to the document cancels the approval |

Timestamps are in UTC and follow RFC 3339. Local legal data uses calendar days with a jurisdiction, and physical values always carry a unit. A confidence is called a probability only when event, reference population and calibration are defined. Money is stored in minor units or as decimal, and a rounded display value is never an input. Raw data, derived tables and publishable summaries are stored separately.

## Implemented values

`bb_contracts` contains the values that all records are built from. The details and the rejected alternatives are described in [ADR-007](../adr/ADR-007-canonical-json-and-values.md).

| Name | JSON form | Rejected |
|---|---|---|
| `RunId`, `CaseId` and eight other identifiers | `"lex-time-001"` | Capital letters, spaces, path separators |
| `Reference` | `"rrf@1"` | Missing version, version 0, leading zeros |
| `Digest` | 64 lowercase hexadecimal digits | Every other length or notation |
| `Timestamp` | `"2024-01-01T00:00:00Z"` | Missing offset, leap second, more than six fractional digits |
| `CalendarDay` | `{"day": "2024-01-01", "jurisdiction": "DE"}` | Missing jurisdiction, date with a time |
| `Quantity` | `{"unit": "kW.h", "value": 5.0}` | Missing unit, NaN, infinity |
| `Money` | `{"amount": "12.34", "currency": "EUR"}` | Float, more than 18 digits on one side of the point |

`digest_of` computes the fingerprint of any JSON value, and `canonical_json` returns the bytes behind it.

## Implemented manifests

`DatasetManifest` and `SplitManifest` can only be created when they satisfy the invariants above. The details are described in [ADR-008](../adr/ADR-008-dataset-and-split-manifests.md). This is the first version of both formats, so there is nothing to migrate.

| Contract | Schema | Valid example | Rejected examples |
|---|---|---|---|
| `DatasetManifest` | [dataset_manifest.schema.json](../../schemas/v1/dataset_manifest.schema.json) | [dataset_manifest.json](../../schemas/examples/dataset_manifest.json) | Unknown origin, missing use, unknown data class |
| `SplitManifest` | [split_manifest.schema.json](../../schemas/v1/split_manifest.schema.json) | [split_manifest.json](../../schemas/examples/split_manifest.json) | Group in two partitions, changed content |

The rejected examples are stored in `schemas/invalid/`. The example dataset is fictional, and no data belong to its digest.

## Implemented specifications

A study plan is resolved before the first run. `resolve` pins the protocol, the components, the data and the software, and it returns one `RunSpec` per variant and seed. Every open reference stops the study. The details are described in [ADR-011](../adr/ADR-011-protocols-components-and-runs.md). This is the first version of these formats, so there is nothing to migrate.

| Contract | Schema | Valid example | Rejected examples |
|---|---|---|---|
| `ComponentSpec` | [component_spec.schema.json](../../schemas/v1/component_spec.schema.json) | [component_spec.json](../../schemas/examples/component_spec.json) | Missing digest, unknown licence |
| `Protocol` with `MetricSpec` | [protocol.schema.json](../../schemas/v1/protocol.schema.json) | [protocol.json](../../schemas/examples/protocol.json) | Missing budget, dropped cases, repeated metric |
| `RunSpec` | [run_spec.schema.json](../../schemas/v1/run_spec.schema.json) | [run_spec.json](../../schemas/examples/run_spec.json) | Split without a digest, repeated role |
| `StudyPlan` | [study_plan.schema.json](../../schemas/v1/study_plan.schema.json) | [study-plan.json](../../schemas/examples/study-plan.json) | Reference without a version, overridden setting |

The component and the environment in the examples are fictional, and no run was executed with them.

## Implemented results

An abstention, a technical failure and a wrong answer remain distinct. The details are described in [ADR-012](../adr/ADR-012-results-and-reviews.md). This is the first version of these formats, so there is nothing to migrate.

| Contract | Schema | Valid example | Rejected examples |
|---|---|---|---|
| `Prediction` | [prediction.schema.json](../../schemas/v1/prediction.schema.json) | [prediction.json](../../schemas/examples/prediction.json) | Abstention without a reason, failure with a value |
| `Evidence` | [evidence.schema.json](../../schemas/v1/evidence.schema.json) | [evidence.json](../../schemas/examples/evidence.json) | End of the validity before its start |
| `Score` | [score.schema.json](../../schemas/v1/score.schema.json) | [score.json](../../schemas/examples/score.json) | Missing value stored as zero, reversed bounds |
| `Artifact` | [artifact.schema.json](../../schemas/v1/artifact.schema.json) | [artifact.json](../../schemas/examples/artifact.json) | Path outside the artifact folder |
| `Review` | [review.schema.json](../../schemas/v1/review.schema.json) | [review.json](../../schemas/examples/review.json) | Missing digest |

The examples are constructed and contain no measured result.

## Files

- [study-plan.json](../../schemas/examples/study-plan.json) shows a small study plan. The resolver adds the actual hashes, software versions and data rights before the start, and a missing resolution stops the run. Repeating a deterministic rule with other seeds adds no evidence.
- [metric_result.schema.json](../../schemas/v1/metric_result.schema.json) is the minimal format for metrics. The full format is [score.schema.json](../../schemas/v1/score.schema.json) with strata, interval method and reasons. Value ranges per metric are still missing. `undefined` means that a value has no definition, for example without positive cases, and `failed` means a technical error.
- [local-store.sql](local-store.sql) is the database core for a local experiment. `component_digest` covers the resolved strategy with configuration and environment. SQLite needs foreign keys enabled per connection, which `open_store` in `bb_bench` does. The package ships an identical copy of the file. The SQL does not enforce valid JSON, which is the task of the contract layer.

## Export and import

The files in `schemas/v1/` are written by `python scripts/export_schemas.py` and are not edited by hand. With `--check` the command only reports differences.

Records that belong together are exchanged as a [bundle](../../schemas/examples/bundle.json) with its own [schema](../../schemas/v1/bundle.schema.json). `import_bundle` checks in this order.

1. The text is strict JSON, and the version is known. An older version is converted by an adapter that the caller passes.
2. Every record satisfies its contract. The message names the place, for example `scores[3]`.
3. Every link leads to a record of the bundle with the same digest, no record appears twice, and every run is planned by its study.

A change within version 1.0 must keep every valid example valid. An incompatible change gets a new version, a new folder below `schemas/` and an adapter with a read-back test. The limits of the import are described in [ADR-013](../adr/ADR-013-schema-export-and-import.md).

## Findings from the extraction

Two details in the source material did not fit together. The reference experiment writes rows without a reason code, while the SQL requires `reason_code` for each abstention and failure. The adapter in `examples/reference_experiment/lab.py` adds the code `no_single_version` for an abstention, and the runner adds one for each failure. `demo.py` is unchanged.

The metric pattern `^[a-z_]+@[1-9][0-9]*$` of the guide rejected digits, so a metric such as `ndcg10@1` was invalid. Metric names now follow the general pattern for references, as described in [ADR-013](../adr/ADR-013-schema-export-and-import.md).

## Operations

| Operation | Interface | Meaning |
|---|---|---|
| Check a study | `POST /v1/studies/validate` | Refers to known resources, no training |
| Start a run | `POST /v1/runs` | Idempotency key per user and content, returns 202 and the run ID |
| Progress | `GET /v1/runs/{id}/events` | Server-sent events with monotonic sequence number and resume |
| Cancel | `POST /v1/runs/{id}/cancel` | Cooperative stop, no publication of partial artifacts |
| Compare | `POST /v1/comparisons` | 409 with a list of differences when protocols do not match |
| Approve | `POST /v1/reviews` | Digest, role check, rationale and expected revision |
| Report | `GET /v1/reports/{id}` | Authorised and redacted view only, no free file paths |

The command line covers the check, the start and the comparison locally with `research validate study.json`, `research run study.json --lab module:NAME --offline` and `research compare A B`. It is described in [ADR-019](../adr/ADR-019-local-command-line.md). MCP starts with `list_protocols`, `get_run_summary` and `compare_runs`. It offers no shell commands, no database queries and no free server URLs.

## States of a run

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Validated
    Validated --> Queued
    Queued --> Running
    Running --> Scored
    Running --> Failed
    Running --> Cancelled
    Scored --> Reviewed
    Reviewed --> Published
    Reviewed --> Rejected
    Failed --> [*]
    Cancelled --> [*]
    Published --> [*]
    Rejected --> [*]
```

A retry is a new attempt with `parent_run_id` and its own artifact paths. `RunRecord` in `bb_bench` checks the transitions, and [ADR-015](../adr/ADR-015-offline-runner.md) describes the files of a run. The change to `Scored` is made by a separate process, as described in [ADR-016](../adr/ADR-016-isolated-scorer.md). Two scored runs are compared through their files, as described in [ADR-017](../adr/ADR-017-comparison-of-runs.md). The time limits of a run and its file `resources.json` are described in [ADR-018](../adr/ADR-018-resource-protocol.md). Resuming requires matching inputs, checkpoint version and random generator states. Expensive jobs use a lease with expiry and heartbeat.
