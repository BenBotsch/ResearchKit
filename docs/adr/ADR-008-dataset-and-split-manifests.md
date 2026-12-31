# ADR-008 Form of the dataset and split manifests

Status: proposed

Date: 2026-12-31

## Context

The guide lists the fields of both manifests and their invariants. It does not say how origin, licence and uses are written, how a split names its groups or what its digest covers. These details decide which datasets are blocked and which digests are stored.

## Decision

- A manifest that violates a rule cannot be created. The dataset stays blocked, because no run can refer to it.
- `source_uri` is an `https`, `http`, `doi` or `urn` address. Local paths are rejected, because they mean nothing on another computer. An address with a user name or password is rejected, and the error message does not repeat it. A token in the query part is not detected.
- `license_ref` is a single SPDX identifier or a `LicenseRef-` name. `NONE`, `NOASSERTION` and `unknown` are rejected. The identifier is not compared with the SPDX list.
- `allowed_uses` is a non-empty set of names that the labs choose. Every use that is not listed is forbidden, so a spelling mistake forbids a use and never permits one.
- `sensitivity` has the four classes of the guide and no default value.
- `schema_rev` is the versioned schema of the records in the dataset, for example `temporal-case@1`. The version of the manifest format is the directory of its schema.
- A split lists groups and never single cases. The field `group_key` of the dataset manifest assigns the cases to the groups.
- An excluded group has a reason and belongs to no partition.
- `dataset_digest` of a split equals `sha256` of the dataset manifest, which is the digest of the data.
- The digest of a split covers all fields except `id` and `digest`. Two splits with the same content therefore have the same digest. The digest is verified when a split is read.

## Alternatives

A fixed list of uses would find spelling mistakes earlier. It would also put terms of the labs into ResearchKit, and the guide defines no such list. A split that lists cases together with their groups could be checked without the data. It would grow with the dataset and repeat information that the data already contain.

## Consequences

The manifests check statements and not their truth. Whether a licence covers a use remains the task of a review. Whether every group of the data occurs in the split, and whether a class or a use is permitted for a run, has to be checked by the importer and the runner. A group identifier appears in a file that may be published, so it must not reveal a person.

JSON Schema cannot compare the groups of two partitions or verify a digest. A file that satisfies the schema can therefore still be rejected by the contract layer. The schema also accepts `17.0` as an integer, while the contract layer rejects it.

## Origin

The fields, the data classes and the invariants come from chapters 3 and 11 of the guide. The details were chosen during RK-01-03, and the maintainer has not confirmed them yet.
