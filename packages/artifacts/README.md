# bb-research-artifacts

Local artifact store of ResearchKit. It publishes all files of a run together or none of them. The package has not been published.

```python
from pathlib import Path

from bb_artifacts import ArtifactStore, NewArtifact
from bb_contracts import ArtifactId

store = ArtifactStore(Path("artifacts"))
published = store.publish(
    record.run.id,
    [NewArtifact(ArtifactId("report.md"), "text/markdown", Path("report.md"), "keep-with-study")],
    inputs=[dataset],
)
```

`dataset` is the `DatasetManifest` or another `Artifact` that the files were derived from. An artifact inherits the strictest data class of its inputs. `retention` names a rule, and the store never deletes a publication by itself.

The files may come from a generator. A cancelled or killed process leaves nothing visible. A repeated publication with the same content changes nothing, and another content under the same name is an error.

`store.find(name)` checks the digest of every file and returns the artifacts, or `None` if nothing is published. `store.path(artifact)` returns the path of a file.

## Cached results

```python
key = CacheKey.of(
    schema=Reference("embedding", 1),
    data=dataset.digest,
    access_scope="reviewer",
    model=model_digest,
    code=code_digest,
    parameters={"size": 384, "seed": 17},
)
if (cached := store.find(key)) is None:
    cached = store.publish(key, compute(), inputs=[dataset])
```

Every part of the key is required. Another role, another model or another parameter therefore leads to a separate entry. The access scope separates the entries, but the store does not check who asks for them.

A killed process can leave files in `_staging`. This folder may be deleted while no process publishes anything. [ADR-022](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-022-artifact-store.md) explains the choices and limits.
