# ADR-019 Local command line

Status: proposed

Date: 2026-12-31

## Context

The guide proposes `research validate study.json`, `research run study.json --offline` and `research compare A B`. A study contains only references. It does not say which code reads the cases, which rule grades an answer or how a lab connects its strategy. ADR-016 requires a separate process for the labels.

## Decision

- A lab describes its references in an object of the class `Lab`. The operator names it with `--lab module:NAME`, and a study can never choose it. A study is data and must not decide which code is imported.
- `validate` checks only the form of a study without `--lab`. With `--lab` it also resolves all references and lists the planned runs. No strategy is created.
- Before a run, the files of the dataset have to match the digest of the manifest. Components are checked if the lab names their files, and `validate` lists those without files.
- `run` executes the strategies and starts a second process that reads the labels and writes the scores. The digest of the predictions goes directly from the first process to the second.
- `run` can be repeated. It keeps scored runs and scores finished predictions that have no scores yet. A failed or cancelled run stays as it is until `--retry` starts a new attempt with `parent_run_id`.
- Another content under the same ID and an interrupted run stop the command before anything is executed. The command deletes nothing.
- `--offline` refuses a study that enables the network. The network of a run depends only on the study.
- `compare` reads the protocol from the archived configuration of the first run after checking its digest. It writes `comparison.json` and `report.md` to a new folder and never overwrites a report.
- The exit codes are 0 for success, 1 for an error or a failed run, 2 for wrong arguments, 3 for runs that cannot be compared and 130 for an interruption.
- `research.sqlite3` is an index of the finished runs and is based on `local-store.sql`. The files of a run remain the source, and `compare` does not read the database. A run is stored with all its rows or not at all.

## Alternatives

A path to the code within the study would be shorter, but a foreign study could then execute any module. Entry points for labs would need an installed package for every experiment. Overwriting failed runs would hide failures. Reading results from the database would create a second source that can differ from the files.

## Consequences

Both processes run as the same user. The command therefore does not protect the labels of a real holdout from a malicious strategy. Such a study needs two users and calls `execute` with `unreadable` and `score` separately.

The import of a lab module takes place in every process, so it must not read labels. The command cannot check this. `--offline` blocks Python sockets only, as described in ADR-015, and is no sandbox.

A changed environment, including a new version of a package, changes the content of a run. The same study then needs another folder or another ID.

The command does not measure resources, because a warm-up and a machine class need choices that a study does not contain. `execute` offers this through Python.

The digest of the components in the reference experiment covers `demo.py` and not the adapter in `lab.py`. The database has a fixed version and no migration. RK-05-01 decides on the artifact store.

## Origin

The choices were made during RK-02-06. They need the confirmation of the maintainer.
