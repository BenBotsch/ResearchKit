# ADR-013 Schema export and import of bundles

Status: proposed

Date: 2026-12-31

## Context

The files in `schemas/v1/` were written by hand and could drift from the code. The guide asks for an importer that checks the schema first and then foreign keys and invariants across domains, but it names no format for records that belong together. Only the study plan has a `schema_version`. The metric pattern of the guide rejects digits, so a name such as `ndcg10@1` was invalid.

## Decision

- `json_schemas` in `bb_contracts` builds every schema from the patterns, limits and enumerations of the Python contracts. `scripts/export_schemas.py` writes the files, and a test compares them with the code in CI.
- Every schema file is complete on its own. A shared definition is repeated in each file, so a reader needs no resolver and no network.
- A metric name follows the general pattern for references, so digits are allowed. The minimal format `metric_result` uses the same pattern as `Score`.
- Records are exchanged as a `Bundle` with a `schema_version`, now `1.0`. The version covers the form of all records in it. The records themselves get no version field, because that would change their digests.
- A bundle contains everything that its records refer to. An open link is an error.
- `import_bundle` checks the version, then the form of each record and then the links. It reads strict JSON and rejects repeated names and `NaN`.
- The readers of the contracts check the form. `jsonschema` stays a test dependency, because the contracts use the standard library only. A test replaces every field with many values and compares the verdicts of both sides.
- An unknown version is rejected, also a newer minor version. An older version needs an adapter, which the caller passes explicitly. The adapter converts a copy, and the result passes all checks.

## Alternatives

Data classes could generate the schemas without a separate description, but the rules between fields would be missing. A version field in every record would work without a bundle, but every digest and fingerprint would change. References between the schema files would be shorter, but each validator would need a registry. A pattern such as `^[a-z0-9_]+@[1-9][0-9]*$` would only have added digits and would still differ from the names that `Score` accepts.

## Consequences

The new metric pattern accepts digits, dots and hyphens. It rejects names with an underscore at the start or the end and names with two underscores in a row, which the pattern of the guide allowed. No file in this repository uses such a name.

The digests of the environment and of the configuration of a run are not followed, because these files are not part of the bundle. The importer cannot check whether a case belongs to the split, because the split lists groups and not cases. It also cannot compare the access class of an artifact with its inputs, because an artifact does not list them. RK-02 and RK-05 have to check these points where the information exists.

No older version was published, so the package contains no adapter. The conversion is tested with constructed versions.

## Origin

The choices were made during RK-01-06 and need the confirmation of the maintainer.
