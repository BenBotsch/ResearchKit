---
id: RK-07-05
title: "Drift report for template files"
epic: RK-07
status: done
priority: p2
owner: unassigned
depends_on: []
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07-05 Drift report for template files

Epic [RK-07](../epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

## Goal

Show where a repository has drifted away from the template that a file came from.

## Scope

- List of shared files with their template and their consumers
- Report that names identical, changed and missing files
- First candidates are the hook `guard.py`, the banner script and the CI steps
- The planning check and three functions that PredictiveMaintenanceMLOps shares with MLOpsTemplate

## Not in scope

No automatic change in another repository. Moving the banner script into FigureKit is a decision for that repository.

## Acceptance

- [x] The report changes no file
- [x] An intended deviation can be recorded with its reason

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `identical_file`
- `changed_file`
- `recorded_deviation`

## Expected artifacts

- `scripts/template_drift.py`
- `scripts/template_drift.toml`

## Depends on

No other feature.

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
- 2026-12-31: The maintainer approved the start and the addition of the planning check, `BodyLimit`, `psi` and `write_atomic` to the scope.
- 2026-12-31: The report compares whole files, named Python definitions or selected CI steps. The tests cover identical, changed, missing, recorded and unavailable copies, an outdated record, a wrong list and the unchanged files.
- 2026-12-31: The first run at `origin/develop` found 12 identical and 8 changed copies, and 3 were unavailable. The five labs have an older planning check than ResearchKit. The banners of ReviewGate and UniversalProjectTemplate differ, and MathLab pins an older version of `setup-uv`. VoiceDesk has no local clone, and the local folder of RemoteSensingVQA has no commits, so both were not compared. No deviation has been recorded, because the reasons need a decision by the maintainer.
- 2026-12-31: The report compares text and structure and not behaviour. A renamed variable counts as a change. The points of the definition of done about models, data, splits and results do not apply, because the script produces none.
- 2026-12-31: The five labs took over the current planning check. The report at `origin/develop` found 17 identical and 3 changed copies, and 3 were unavailable. The banners of ReviewGate and UniversalProjectTemplate and the `setup-uv` pin of MathLab still differ and are not recorded as intended.
- 2026-12-31: The check before the acceptance found that the fingerprint of a definition depended on the Python version. Commit `58ee81d` corrects this. Python 3.12, 3.13 and 3.14 now give the same report. `ruff check`, `ruff format --check`, `mypy`, `validate_planning.py` and `pytest` passed with 636 tests and 1 skipped. CI has not run on this commit yet.
- 2026-12-31: The maintainer accepted the feature.
