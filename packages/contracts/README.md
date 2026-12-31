# bb-research-contracts

Versioned data contracts for reproducible AI experiments.

The package contains typed identifiers, versioned references, canonical JSON with SHA-256 digests, UTC timestamps, calendar days with a jurisdiction, quantities with a unit, amounts of money, the manifests of datasets and splits, the specifications of components, protocols, metrics and runs, and the records of predictions, evidence, scores, artifacts and reviews. It depends on the standard library only and imports no other package of ResearchKit.

```python
from bb_contracts import Quantity, Timestamp, digest_of

record = {
    "energy": Quantity(5, "kW.h").to_json(),
    "measured_at": Timestamp.from_json("2024-01-01T01:00:00+01:00").to_json(),
}
print(digest_of(record))
```

Equal content yields the same digest on Windows and Linux.

`DatasetManifest.from_json` and `SplitManifest.from_json` raise a `ValueError` when the origin, the permitted use or the data class is unclear, or when a group is assigned to two partitions.

`resolve` turns a `StudyPlan` into one `RunSpec` per variant and seed. It raises a `ValueError` before the first run when a reference is unresolved, when the data may not be used in the intended way or when the plan contradicts its protocol. The ID of a run names the execution, and its `fingerprint` names the content.

`Prediction` and `Score` keep an abstention, an undefined value and a technical failure apart, and each of them needs a reason. A `Review` approves an artifact only while its digest is unchanged.

`import_bundle` reads records that belong together from JSON text. It rejects an unknown version, a malformed record and every link that leads to no record of the bundle. `json_schemas` returns the JSON Schemas of all formats.

Versions below 1.0 may change an interface with each minor version.
