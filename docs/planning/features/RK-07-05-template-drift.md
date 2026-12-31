---
id: RK-07-05
title: "Drift report for template files"
epic: RK-07
status: planned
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

## Not in scope

No automatic change in another repository. Moving the banner script into FigureKit is a decision for that repository.

## Acceptance

- [ ] The report changes no file
- [ ] An intended deviation can be recorded with its reason

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `identical_file`
- `changed_file`
- `recorded_deviation`

## Expected artifacts

- `scripts/template_drift.py`

## Depends on

No other feature.

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
