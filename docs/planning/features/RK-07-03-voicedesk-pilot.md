---
id: RK-07-03
title: "VoiceDesk as the first consumer"
epic: RK-07
status: planned
priority: p1
owner: unassigned
depends_on: [RK-07-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07-03 VoiceDesk as the first consumer

Epic [RK-07](../epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

## Goal

Show with one small repository that the shared package replaces a copy without changing published results.

## Scope

- Replace `wilson` in VoiceDesk with the shared function
- Compare all stored intervals before and after the change
- Report the paired difference between rules and model on the same cases

## Not in scope

No new model runs and no other change to VoiceDesk.

## Acceptance

- [ ] The tables in `results/` stay identical
- [ ] The tests of VoiceDesk pass on the published package
- [ ] The change is a pull request that the maintainer reviews

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- Existing tests of VoiceDesk
- Comparison of all stored runs

## Expected artifacts

- Pull request in VoiceDesk

## Depends on

- [RK-07-02](RK-07-02-first-release.md) First release of contracts and bench

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
- 2026-12-31: The change was rehearsed in a separate clone of VoiceDesk at commit 952fb15 with locally built wheels. The summaries of all nine stored runs and both report tables stayed identical, and the 60 tests, ruff and mypy passed. This needs `z=1.96`, because the exact quantile changes one limit from 0.6443 to 0.6442. The repository itself was not changed.
- 2026-12-31: The new comparison on the 49 test cases shows rules minus model. The difference is 36.7 percentage points for typed requests (22.4 to 51.0), 40.8 for clean speech (26.5 to 55.1) and 16.3 for noisy speech (2.0 to 32.7). The table of VoiceDesk did not contain these differences before.
