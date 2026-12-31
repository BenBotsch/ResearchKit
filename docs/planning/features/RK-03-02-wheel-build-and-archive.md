---
id: RK-03-02
title: "Wheel build, verification and archive"
epic: RK-03
status: in_progress
priority: p1
owner: unassigned
depends_on: [RK-03-01]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-03-02 Wheel build, verification and archive

Epic [RK-03](../epics/RK-03-consumer-matrix.md) Wheels and consumer matrix

## Goal

Produce wheels that labs can install even when the registry is unavailable.

## Scope

- Build and installation in a fresh environment
- Separate job that detects a workspace import hiding a missing wheel
- Verified local archive with checksums
- SBOM and dependency check

## Not in scope

The limits of the epic apply.

## Acceptance

- [ ] A build succeeds from the local archive without the registry
- [ ] A package from an unknown supplier is rejected

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `install_without_workspace`
- `offline_archive_install`

## Expected artifacts

- `dist/`
- `sbom.json`

## Depends on

- [RK-03-01](RK-03-01-testkit.md) Test kit for consumers

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
