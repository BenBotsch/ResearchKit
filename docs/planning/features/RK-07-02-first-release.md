---
id: RK-07-02
title: "First release of contracts and bench"
epic: RK-07
status: in_progress
priority: p1
owner: unassigned
depends_on: [RK-01-03, RK-02-07]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-07-02 First release of contracts and bench

Epic [RK-07](../epics/RK-07-portfolio-reuse.md) Reuse across the portfolio

## Goal

Let repositories outside the workspace install the shared statistics.

## Scope

- Version 0.1.0 of `bb-research-contracts` and `bb-research-bench`
- Changelog and release workflow with trusted publishing, so that no token is stored
- Repeated check of the package names directly before the upload

## Not in scope

`bb-research-testkit` is still empty and is not published. The release process of RK-03-04 is not replaced.

## Acceptance

- [ ] The maintainer has approved the publication
- [ ] A fresh environment installs both packages from the index
- [x] The way back to the previous state is documented

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `wheel_install_smoke`
- Installation from the index in a fresh environment

## Expected artifacts

- `CHANGELOG.md`
- `.github/workflows/release.yml`

## Depends on

- [RK-01-03](RK-01-03-dataset-and-split-manifest.md) DatasetManifest and SplitManifest
- [RK-02-07](RK-02-07-shared-intervals.md) Wilson interval and paired comparison of groups

## Source

[ADR-009](../../adr/ADR-009-reuse-across-the-portfolio.md)

## History

- 2026-12-31: Created after the survey of the existing repositories. No implementation and no measurement yet.
- 2026-12-31: The version, the changelog, the release check and `.github/workflows/release.yml` were prepared. Both packages were built with `uv build --no-sources`, passed `twine check --strict` and were installed together from local files in a fresh environment. actionlint reported no problem in the workflow. The workflow itself has not run yet. The approval, the GitHub environments, the pending publishers and the installation from PyPI are still open.
- 2026-12-31: Later commits carry the version `0.2.0.dev0`, so version 0.1.0 has to be tagged on the state of commit `bc0343d`.
- 2026-12-31: Commit `bc0343d` was pushed to `develop`, and pull request 1 to `main` was opened. CI succeeded for it on Ubuntu and Windows. The push to `develop` started CI without a manual run.
- 2026-12-31: Pull request 1 was merged as `fefd33e`. The content of `main` equals commit `bc0343d`, so version 0.1.0 can be tagged there.
- 2026-12-31: The GitHub environments `pypi-contracts` and `pypi-bench` were created with the maintainer as required reviewer. The PyPI JSON and simple interfaces returned 404 for both names. The pending publishers, the tag and the upload are still open.
- 2026-12-31: The maintainer approved the release, and the tag `v0.1.0` was pushed on `fefd33e`. The workflow built and tested both packages. The upload waits for the approval of the environments, so the installation from PyPI is still open.
