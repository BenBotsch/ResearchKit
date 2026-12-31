# bb-research-contracts

Versioned data contracts for reproducible AI experiments.

The package contains typed identifiers, versioned references, canonical JSON with SHA-256 digests, UTC timestamps, calendar days with a jurisdiction, quantities with a unit, amounts of money and the manifests of datasets and splits. Run specifications and result records will follow. It depends on the standard library only and imports no other package of ResearchKit.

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

Versions below 1.0 may change an interface with each minor version.
