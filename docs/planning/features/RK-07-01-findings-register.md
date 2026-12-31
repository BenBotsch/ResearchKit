---
id: RK-07-01
title: "Findings register of the portfolio"
epic: RK-07
status: done
priority: p1
owner: unassigned
depends_on: []
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07-01 Findings register of the portfolio

Epic [RK-07](../epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

## Goal

Make what one project has learned visible to all others, including what did not work.

## Scope

- Register with question, result, outcome, evidence and consequence
- First entries from the published results of the existing repositories

## Not in scope

The entries repeat published results and do not replicate them.

## Acceptance

- [x] Each entry links to its evidence at a fixed commit
- [x] Negative and unresolved findings are included
- [x] A rule says when a repository adds an entry

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `python scripts/validate_planning.py` checks the relative links

## Expected artifacts

- `docs/research/findings.md`

## Depends on

No other feature.

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: The register was created with entries from seven repositories. All numbers were taken from the README files at the linked commits and were not measured again.
- 2026-12-31: The maintainer approved the register, and the feature was closed.
