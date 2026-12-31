---
id: RK-01-03
title: "DatasetManifest and SplitManifest"
epic: RK-01
status: in_progress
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

- [ ] A manifest without a clear origin or permitted use is rejected
- [ ] A group that appears in two partitions is rejected
- [ ] An unknown data class keeps the dataset blocked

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
