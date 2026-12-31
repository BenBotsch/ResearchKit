# bb-research-contracts

Versioned data contracts for reproducible AI experiments.

The package contains typed identifiers, versioned references, canonical JSON with SHA-256 digests, UTC timestamps, calendar days with a jurisdiction, quantities with a unit and amounts of money. Manifests, run specifications and result records will follow. It depends on the standard library only and imports no other package of ResearchKit.

```python
from bb_contracts import Quantity, Timestamp, digest_of

record = {
    "energy": Quantity(5, "kW.h").to_json(),
    "measured_at": Timestamp.from_json("2024-01-01T01:00:00+01:00").to_json(),
}
print(digest_of(record))
```

Equal content yields the same digest on Windows and Linux. The package has not been published.
