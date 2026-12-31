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
