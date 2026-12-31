# ResearchKit

**Shared contracts, offline benchmarks and test tools for five applied AI research projects.**

ResearchKit is the common foundation of five separate labs. It provides versioned data contracts, a deterministic benchmark runner, paired statistics and consumer tests. The labs install it as published packages. No central service runs, and no lab needs a checkout of another repository.

> **Status.** This repository contains the plan, the first schemas and the reference experiment. The package `bb-research-contracts` contains identifiers, digests, basic values and the manifests of datasets and splits. The package `bb-research-bench` contains the runner with time limits and resource measurement, the scorer, the Wilson interval, the paired comparison of groups and stored runs and the command `research`. The package `bb-research-testkit` contains contract tests for labs, injected faults, a fake clock, mini datasets and simulated interviews. The package `bb-research-artifacts` contains a local store that publishes the files of a run completely or not at all. The package `bb-research-interview` contains the interview log, the projection of its state, the port for the rules of a lab and the ranking of permitted questions. None of them has been published. Names, versions, commands and thresholds are proposals until a release confirms them.

## Try the reference experiment

The experiment needs Python 3.12 and nothing else.

```sh
python examples/reference_experiment/demo.py
```

It compares two retrievers on four constructed questions about the version of a rule that applies on a given date. The retriever that always takes the latest version solves two of four cases, the temporal one solves all four. The mean difference over the three case families is 0.5. Three groups are far too few for a claim about effectiveness, so the example demonstrates the mechanics only.

The same experiment also runs through the whole workflow with stored runs. This needs [uv](https://docs.astral.sh/uv/) and still no model, GPU, Docker or API key. Only the installation uses the network.

```sh
uv run research run examples/reference_experiment/study.json --lab examples.reference_experiment.lab:LAB --offline
uv run research compare reference-experiment.latest.s17.a1 reference-experiment.temporal.s17.a1 --seed 17
```

The first command stores predictions, scores and a SQLite index in `runs/`. The second one writes `comparison.json` and `report.md` to `comparisons/`. The bootstrap interval of the difference reaches from 0 to 1, so the report favours neither method.

## Labs

| Repository | First question | Primary comparison |
|---|---|---|
| LexReason | When does the historical state of the law decide the case? | Hybrid search with and without validity and transitional rules |
| SyntheticDataLab | Does additional synthesis pay off when real training data is scarce? | Equal training budget with and without synthesis |
| DigitalTwinRL | When does a learned strategy save cost compared with MPC? | Rule, MPC and SAC with the same information |
| ClinicalReasoningLab | Which follow-up question avoids the most omissions? | Fixed questionnaire and adaptive selection |
| MediaForensicsLab | Does a detector remain reliable with unknown generators? | Single signals and calibrated fusion |

```mermaid
flowchart TD
    RK["ResearchKit, published packages"] --> A["Contracts and benchmarks"]
    RK --> B["Optional adapters"]
    A --> L["LexReason"]
    A --> C["ClinicalReasoningLab"]
    A --> D["DigitalTwinRL"]
    A --> M["MediaForensicsLab"]
    A --> S["SyntheticDataLab"]
    B --> L
    B --> C
    B --> M
    S -->|"approved dataset version"| D
```

The arrows show the delivery of packages and artifacts. ResearchKit imports no lab, and the labs exchange versioned data products instead of Python classes.

## Goal of the first joint release

A visitor can compare a baseline with a candidate after a fresh clone, trace an error back to its input data and add a third method without rewriting the evaluation.

## Documentation

- [Architecture](docs/architecture/overview.md)
- [Data contracts](docs/architecture/data-contracts.md), [benchmarks](docs/architecture/benchmarking.md) and [operations](docs/architecture/operations-and-security.md)
- [Research register](docs/research/register.md) and [findings of all repositories](docs/research/findings.md)
- [Backlog](docs/planning/backlog.md) with 7 epics and 33 features
- [Decisions](docs/adr/README.md)
- [All documents](docs/README.md)

## Licence

The code is available under the [MIT licence](LICENSE). Datasets, models and papers keep their own terms.
