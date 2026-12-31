---
id: RK-01-03
title: "DatasetManifest and SplitManifest"
epic: RK-01
status: done
priority: p0
owner: unassigned
depends_on: [RK-01-02]
created_at: 2026-12-31
updated_at: 2026-12-31
---

# RK-01-03 DatasetManifest and SplitManifest

Epic [RK-01](../epics/RK-01-contracts.md) Contracts and schema export

## Goal

Make origin, permitted use and group separation explicit before any run starts.

## Scope

- DatasetManifest with id, revision, sha256, source_uri, license_ref, allowed_uses, sensitivity, group_key and schema_rev
- SplitManifest with id, dataset_digest, method, seed, partitions, exclusions and digest
- Data classes `public`, `synthetic-reviewed`, `restricted` and `sensitive`

## Not in scope

The limits of the epic apply.

## Acceptance

- [x] A manifest without a clear origin or permitted use is rejected
- [x] A group that appears in two partitions is rejected
- [x] An unknown data class keeps the dataset blocked

The [definition of done](../definition-of-done.md) applies as well.

## Tests

- `rejects_unknown_origin`
- `rejects_group_overlap`
- `rejects_unknown_sensitivity`

## Expected artifacts

- `schemas/v1/dataset_manifest.schema.json`
- `schemas/v1/split_manifest.schema.json`

## Depends on

- [RK-01-02](RK-01-02-identity-and-digest.md) Identifiers, time values and canonical digests

## Source

[Chapter 3](../../source/03-data-contracts.md) of the guide.

## History

- 2026-12-31: Created from the guide. No implementation and no measurement yet.
- 2026-12-31: Both manifests, their schemas, examples and tests were added. The tests replace every field with more than 50 values and compare the verdict of the schema with that of the Python code. The details that the guide leaves open are described in [ADR-008](../../adr/ADR-008-dataset-and-split-manifests.md), which has the status `proposed`. `jsonschema` was added as a development dependency.
- 2026-12-31: The checks were run in fresh clones of commit `15c0218` on Windows with Python 3.12.7 and 3.13.14 and in the container `python:3.12-slim` on Linux with Python 3.12.16. Lock check, ruff, mypy, the planning check, the reference experiment and pip-audit succeeded in all three environments, and pytest reported 187 passed tests in each.
- 2026-12-31: Three deliberate faults were each detected by at least one test. They removed the check for repeated groups, permitted a password in the origin and removed the upper limit of the seed from the schema.
- 2026-12-31: The commit has not been pushed, so the workflow has not run on GitHub for it. The feature stays in `review` until the maintainer has looked at ADR-008. The points of the definition of done about baselines, results and models do not apply, because the feature runs no experiment.
- 2026-12-31: The maintainer accepted ADR-008, and the feature was closed.
