# Changelog

`bb-research-contracts` and `bb-research-bench` are released together under one version. Below 1.0, a minor version may change an interface.

## Unreleased

- `bb-research-contracts` adds `ComponentSpec`, `MetricSpec`, `Protocol`, `RunSpec` and `StudyPlan`. `resolve` pins every input of a study before the first run.
- `bb-research-contracts` adds `Prediction`, `Evidence`, `Score`, `Artifact` and `Review`.
- `bb-research-contracts` adds `json_schemas`, `Bundle` and `import_bundle`. An import checks the version, the form of every record and the links between them.
- `bb-research-bench` adds `ApprovedStrategy` and `load_strategies`. Installed strategies are checked against an approved catalogue before the import.
- `bb-research-bench` adds `execute`, `RunRecord` and the ports `Strategy` and `Trainable`. A run keeps every planned case, blocks the network by default and stores its files per attempt.
- `bb-research-bench` adds `score`, `Label` and `Grader`. The scorer needs its own process, refuses changed or incomplete predictions and reports every quality next to the coverage.
- `execute` can check with `unreadable` that the process of a strategy cannot read the labels.
- `bb-research-bench` adds `compare`. It compares two scored runs on whole groups, refuses runs that do not fit together and stores `comparison.json`.
- `score` also stores the grades of the single cases and supports `pr-auc` and aggregations of a lab.
- `bb-research-bench` adds `average_precision`, `mcnemar` and `holm`.
- `execute` runs a strategy in its own process if it gets the protocol, and it enforces `wall_time` and `case_time` of the budget.
- `bb-research-bench` adds `Measurement`, `Resources`, `Timed` and `compare_resources`. A measured run stores time, memory, tokens and cost in `resources.json`.
- `bb-research-bench` adds `current_environment` and `digest_files`.
- `bb-research-bench` adds the command `research` with `validate`, `run` and `compare`, the class `Lab` and the SQLite index `open_store` and `add_run`.
- `bb-research-contracts` adds `parse_json`, which refuses duplicate names and numbers outside JSON.
- `bb-research-testkit` adds `StrategyContract`, `LabContract`, `Faulty`, `damage_file`, `with_version`, `FakeClock` and two mini datasets. It has its own version and is not part of the release yet.
- `bb-research-artifacts` adds `ArtifactStore`, `NewArtifact` and `CacheKey`. It has its own version and is not part of the release yet.
- `bb-research-interview` adds `InterviewLog`, `Entry`, `State` and `project`. A contradiction keeps the older statement, and the version of the projection is fixed. It has its own version and is not part of the release yet.
- `bb-research-interview` adds the port `Policy` and `next_step`. The rules of a lab about stop, escalation and mandatory questions are applied before any ranking, and no question is asked twice.
- `bb-research-interview` adds `rank`, `Forecast` and `Preferences`. Permitted questions are ordered by information gain, relevance, effort and sensitivity, or by a priority list if a forecast is missing.
- `bb-research-testkit` adds `interview`, `HiddenFacts` and `Fact`. All strategies ask for the same hidden facts and never receive them. The package now depends on `bb-research-interview`.
- Metric names in `metric_result.schema.json` may contain digits, for example `ndcg10@1`.

## 0.1.0 (2026-12-31)

First release.

- `bb-research-contracts` contains identifiers, versioned references, canonical JSON with digests, timestamps, calendar days, quantities, amounts of money and the manifests of datasets and splits.
- `bb-research-bench` contains the Wilson interval and the paired comparison of two methods with a bootstrap over groups.
