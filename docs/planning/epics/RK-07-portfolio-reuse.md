---
id: RK-07
title: "Reuse across the portfolio"
status: planned
priority: p1
depends_on: [RK-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07 Reuse across the portfolio

## Goal

Let the existing repositories and the new labs share code, rules and findings without depending on each other's checkout.

## Acceptance

One existing repository uses the published statistics with unchanged results, and the findings of all repositories can be read in one place.

## Not in scope

No common repository for all projects and no automatic change in another repository.

## Depends on

- [RK-01](RK-01-contracts.md)

## Features

| Feature | Title | Depends on |
|---|---|---|
| [RK-07-01](../features/RK-07-01-findings-register.md) | Findings register of the portfolio | none |
| [RK-07-02](../features/RK-07-02-first-release.md) | First release of contracts and bench | [RK-01-03](../features/RK-01-03-dataset-and-split-manifest.md), [RK-02-07](../features/RK-02-07-shared-intervals.md) |
| [RK-07-03](../features/RK-07-03-voicedesk-pilot.md) | VoiceDesk as the first consumer | [RK-07-02](../features/RK-07-02-first-release.md) |
| [RK-07-04](../features/RK-07-04-further-consumers.md) | Further consumers of the shared statistics | [RK-07-03](../features/RK-07-03-voicedesk-pilot.md) |
| [RK-07-05](../features/RK-07-05-template-drift.md) | Drift report for template files | none |

## Source

The epic comes from [ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md) and not from the guide.
