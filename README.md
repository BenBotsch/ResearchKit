<div align="center">

# ResearchKit

**Shared contracts, offline benchmarks and test tools for five applied AI research projects.**

[![CI](https://github.com/BenBotsch/ResearchKit/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/BenBotsch/ResearchKit/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![uv workspace](https://img.shields.io/badge/uv-workspace-de5fe9?logo=uv&logoColor=white)
![Packages not published](https://img.shields.io/badge/packages-not_published-lightgrey)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[Results](#results) · [Documentation](docs/README.md) · [Portfolio](https://portfolio.bennybotsch.workers.dev/en/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner-dark.svg">
  <img alt="The five steps of a benchmark: a study names methods, data and seeds, the runner runs them offline with limits, the scorer works in its own process, the comparison pairs the methods over groups, and the report is written as JSON and Markdown" src="docs/readme/banner.svg">
</picture>

</div>

ResearchKit is the common foundation of five separate labs. It provides versioned data contracts,
a deterministic benchmark runner, paired statistics and consumer tests. The labs are meant to
install it as published packages. No central service runs, and no lab needs a checkout of another
repository.

> **Status.** This repository contains the plan, the first schemas, the five packages and the
> reference experiment. None of the packages has been published. Names, versions, commands and
> thresholds are proposals until a release confirms them.

## Contents

- [Overview](#overview)
- [How it works](#how-it-works)
- [Installation](#installation)
- [Usage](#usage)
- [Results](#results)
- [Labs](#labs)
- [Limits](#limits)
- [Project layout](#project-layout)
- [Development](#development)
- [License](#license)

## Overview

- **The same rules for every method.** A study names the methods, the data and the seeds before the
  first run. An unresolved reference stops it.
- **Labels stay away from the strategy.** A strategy gets the input of a case and a seed. The scorer
  reads the labels in its own process after the predictions turned out to be final.
- **Groups instead of single cases.** Cases that depend on each other share a group, and the
  bootstrap of a comparison draws whole groups.
- **Failures stay visible.** An abstention, an undefined value and a technical failure are kept
  apart, and each of them needs a reason.

| Package | What it contains |
|---|---|
| [`bb-research-contracts`](packages/contracts/README.md) | Identifiers, canonical JSON with SHA-256 digests, manifests, specifications and records |
| [`bb-research-bench`](packages/bench/README.md) | Offline runner, separate scorer, Wilson interval, paired comparison and the `research` command |
| [`bb-research-testkit`](packages/testkit/README.md) | Contract tests for labs, injected faults, a fake clock, mini datasets and simulated interviews |
| [`bb-research-artifacts`](packages/artifacts/README.md) | Local store that publishes all files of a run together or none of them |
| [`bb-research-interview`](packages/interview/README.md) | Interview log with its projected state, a port for the rules of a lab and the ranking of permitted questions |

## How it works

```mermaid
flowchart LR
    study["Study<br/>methods, data, seeds"] --> run["Runner<br/>offline, with limits"]
    run --> predictions[("Predictions")]
    predictions --> scorer["Scorer<br/>own process"]
    labels[("Labels")] --> scorer
    scorer --> scores[("Scores")]
    scores --> compare["Comparison<br/>paired over groups"]
    compare --> report["comparison.json<br/>report.md"]
```

- **Resolved before the first run.** `resolve` turns a study plan into one run for every variant and
  seed and rejects data that may not be used in the intended way.
- **Runs can be repeated.** Scored runs are kept, and `--retry` starts a new attempt only for failed
  ones. All finished runs are listed in a SQLite index.
- **A comparison can refuse.** Runs with a different protocol, split, case or group are not compared,
  and the command lists every difference.

**Adaptive interviews.** The interview package keeps the questions and answers of a case in a log
that only grows. The rules of a lab decide first whether the interview stops or escalates. The
budget and the mandatory questions apply next, and a ranking orders the remaining questions by
information gain and cost. The testkit simulates a person with hidden facts, so two strategies
question the same case.

## Installation

You need Git and [uv](https://docs.astral.sh/uv/). Only the installation uses the network, and no
model, GPU, Docker or API key is needed.

```sh
git clone https://github.com/BenBotsch/ResearchKit.git
cd ResearchKit
uv sync --frozen
```

The demo below needs only Python 3.12 and no installation at all.

## Usage

**Try the reference experiment.** It compares two retrievers on four constructed questions about the
version of a rule that applies on a given date.

```sh
python examples/reference_experiment/demo.py
```

```text
{"bootstrap95": [0.0, 1.0], "groups": 3, "latest": {"coverage": 1.0, "digest": "28fb307a8b5e929df45a075f491d9faa4c666a09408922ff77515a3bf52f2ad3", "hit_rate": 0.5}, "macro_delta": 0.5, "temporal": {"coverage": 1.0, "digest": "95b2795f33d436b4ebf1b467deb3c353446f2616b67a6f16620647b2490948c3", "hit_rate": 1.0}}
```

**Run it with stored runs.** The same experiment runs through the whole workflow with the `research`
command.

```sh
uv run research run examples/reference_experiment/study.json --lab examples.reference_experiment.lab:LAB --offline
uv run research compare reference-experiment.latest.s17.a1 reference-experiment.temporal.s17.a1 --seed 17
```

```text
reference-experiment.latest.s17.a1 scored coverage@1=1.0 hit_rate@1=0.5
reference-experiment.temporal.s17.a1 scored coverage@1=1.0 hit_rate@1=1.0
baseline reference-experiment.latest.s17.a1: estimate 0.5, coverage 1
candidate reference-experiment.temporal.s17.a1: estimate 1, coverage 1
difference 0.5 in hit_rate@1 over 3 groups and 4 cases
The 95 percent bootstrap interval reaches from 0 to 1 with 2000 draws and seed 17. The comparison does not favour either run.
```

The first command stores predictions, scores and the index in `runs/`. The second one writes
`comparison.json` and `report.md` into a folder under `comparisons/`.

**Use the contracts.** Equal content gives the same digest on Windows and Linux.

```python
from bb_contracts import Quantity, Timestamp, digest_of

record = {
    "energy": Quantity(5, "kW.h").to_json(),
    "measured_at": Timestamp.from_json("2024-01-01T01:00:00+01:00").to_json(),
}
print(record)  # {'energy': {'value': 5.0, 'unit': 'kW.h'}, 'measured_at': '2024-01-01T00:00:00Z'}
print(digest_of(record))  # 173de5059eefedbc1b5f7c3d607de4f0fac175e4d3daffe5d5b5f1d04eb031df
```

**Use the statistics.** Two questions about the same image are not independent, so they share a
group.

```python
from bb_bench import Score, paired_difference, wilson_interval

print(wilson_interval(44, 49))  # (0.7824363845080409, 0.9556204532552373)

old = [Score("q1", "image-1", 0), Score("q2", "image-1", 1), Score("q3", "image-2", 0)]
new = [Score("q1", "image-1", 1), Score("q2", "image-1", 1), Score("q3", "image-2", 1)]
result = paired_difference(old, new, higher_is_better=True)
print(result.difference, result.low, result.high, result.groups)  # 0.75 0.5 1.0 2
```

**Test a lab.** A lab inherits the contract tests of the testkit and states what they apply to. The
[testkit README](packages/testkit/README.md) shows an example.

## Results

The only results so far come from the reference experiment. It has four constructed questions in
three families, so it checks the mechanics of runner, scorer and comparison and says nothing about
legal retrieval.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/results-dark.svg">
  <img alt="Hit rate by case family. The retriever that takes the latest version reaches 0.5 in family a, 0 in family b and 1 in family c, the temporal retriever reaches 1 in all three. The difference of the family means is 0.5 with a bootstrap interval from 0 to 1" src="docs/readme/results.svg">
</picture>

| Retriever | Family a | Family b | Family c | Mean of families |
|---|---:|---:|---:|---:|
| `latest`, always the newest version | 0.5 | 0.0 | 1.0 | 0.5 |
| `temporal`, the version valid on the date | 1.0 | 1.0 | 1.0 | 1.0 |

**What the numbers say.**

- The temporal retriever answers all four questions. The one that always takes the latest version
  answers two of them.
- The difference of the means is 0.5, and the 95 % bootstrap interval reaches from 0 to 1. Three
  families are far too few, so the report favours neither retriever.

The numbers are stored in [docs/readme/results.json](docs/readme/results.json). This command runs
the two `research` commands again and redraws the figure.

```sh
uv run --with "figurekit @ git+https://github.com/BenBotsch/FigureKit@d3040f8" python docs/readme/figures.py
```

## Labs

| Repository | First question | Primary comparison |
|---|---|---|
| [LexReason](https://github.com/BenBotsch/LexReason) | When does the historical state of the law decide the case? | Hybrid search with and without validity and transitional rules |
| [SyntheticDataLab](https://github.com/BenBotsch/SyntheticDataLab) | Does additional synthesis pay off when real training data is scarce? | Equal training budget with and without synthesis |
| [DigitalTwinRL](https://github.com/BenBotsch/DigitalTwinRL) | When does a learned strategy save cost compared with MPC? | Rule, MPC and SAC with the same information |
| [ClinicalReasoningLab](https://github.com/BenBotsch/ClinicalReasoningLab) | Which follow-up question avoids the most omissions? | Fixed questionnaire and adaptive selection |
| [MediaForensicsLab](https://github.com/BenBotsch/MediaForensicsLab) | Does a detector remain reliable with unknown generators? | Single signals and calibrated fusion |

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

The arrows show the planned delivery of packages and artifacts. ResearchKit imports no lab, and the
labs exchange versioned data products instead of Python classes.

The goal of the first joint release is that a visitor can compare a baseline with a candidate after
a fresh clone, trace an error back to its input data and add a third method without rewriting the
evaluation.

## Limits

- **Nothing is published.** Versions below 1.0 may change an interface with each minor version.
- **The offline mode blocks only Python sockets.** Native libraries and child processes are not
  covered, so untrusted methods need a container.
- **The command line does not protect a real holdout.** Strategies and scorer are two processes of
  the same user. A protected holdout needs a strategy that runs as a user who cannot read the labels.
- **The reference experiment is too small for a claim.** It has three case families.

## Project layout

```text
packages/contracts/   identifiers, digests, manifests, specifications and records
packages/bench/       runner, scorer, statistics, comparison and the research command
packages/testkit/     contract tests, faults, fake clock, mini datasets and simulated interviews
packages/artifacts/   local store for the files of a run
packages/interview/   interview log, rules port and question ranking
schemas/              JSON Schemas with valid and invalid examples
examples/             the reference experiment
scripts/              checks of planning, releases and shared files
tests/                tests across packages, such as import boundaries
docs/                 architecture, decisions, planning, research register and this README's figures
```

## Development

```sh
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest
uv run python scripts/validate_planning.py
```

Work happens on `develop`, `main` receives releases. The architecture is described in
[docs/architecture/overview.md](docs/architecture/overview.md), with
[data contracts](docs/architecture/data-contracts.md), [benchmarks](docs/architecture/benchmarking.md)
and [operations](docs/architecture/operations-and-security.md). The [backlog](docs/planning/backlog.md)
has 7 epics and 33 features, the [research register](docs/research/register.md) and the
[findings of all repositories](docs/research/findings.md) collect what is known. Rules for
contributors and coding agents are in [AGENTS.md](AGENTS.md).

## License

The code is available under the [MIT license](LICENSE). Datasets, models and papers keep their own
terms.
