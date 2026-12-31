---
id: RK-03-02
title: "Wheel build, verification and archive"
epic: RK-03
status: done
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

- [x] A build succeeds from the local archive without the registry
- [x] A package from an unknown supplier is rejected

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `install_without_workspace`
- `offline_archive_install`

## Expected artifacts

- `scripts/wheel_archive.py`
- `dist/archive/` with `sbom.json`, not committed

## Depends on

- [RK-03-01](RK-03-01-testkit.md) Test kit for consumers

## Source

[Chapter 2](../../source/02-researchkit.md), [chapter 11](../../source/11-operations.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: The script `wheel_archive.py` and a CI job without the workspace were added with [ADR-021](../../adr/ADR-021-wheel-archive.md), which needs the confirmation of the maintainer. The archive had 482 KB. `offline_archive_install` builds and installs a small lab without a registry and without a cache. A forged wheel, an unknown supplier in `uv.lock` and a changed download are refused. All tests passed locally on Windows with Python 3.12 and 3.13 and on Linux with Python 3.12. The commands of the new CI job passed in a Linux container, and `pip-audit` found no known vulnerability. Ten defects were built into copies of the script. Nine made the tests fail, and the tenth led to an additional test. No CI run exists yet, because nothing was pushed.
- 2026-12-31: The maintainer accepted ADR-021.
