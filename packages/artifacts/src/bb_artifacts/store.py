"""Folder with complete, checked publications.

A publication is prepared in a folder that no reader looks at. It becomes visible by renaming
this folder, which the file system does completely or not at all.
"""

import os
import re
import shutil
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from uuid import uuid4

from bb_contracts import (
    Artifact,
    ArtifactId,
    DatasetManifest,
    Digest,
    RunId,
    Sensitivity,
    canonical_json,
    digest_of,
    inherited_class,
    parse_json,
)

from bb_artifacts.cache import CacheKey

# Names from the contracts never start with an underscore, so these cannot collide with them.
MANIFEST_FILE = "_artifacts.json"
_STAGING = "_staging"
_CACHE = "_cache"

_SCHEMA_VERSION = "1.0"
_CHUNK = 1024 * 1024
# Windows treats these names as devices and would lose the content without an error.
_DEVICE = re.compile(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?")


@dataclass(frozen=True, slots=True)
class NewArtifact:
    """File that is going to be published.

    Attributes:
        id: Name of the artifact and of its file.
        media_type: Media type such as `application/json`, without parameters.
        content: Content, or the path of a file that is copied.
        retention: Name of the rule that decides how long the file is kept.
        access_class: Data class, by default the strictest class of the inputs.
    """

    id: ArtifactId
    media_type: str
    content: bytes | Path
    retention: str
    access_class: Sensitivity | None = None


class ArtifactStore:
    """Artifacts of runs and cached results below one local folder.

    The store checks no permissions. Whoever can read the folder can read every artifact.
    """

    def __init__(self, root: Path) -> None:
        """Use a folder, which is created by the first publication."""
        self.root = root

    def publish(
        self,
        name: RunId | CacheKey,
        files: Iterable[NewArtifact],
        *,
        inputs: Iterable[DatasetManifest | Artifact],
    ) -> tuple[Artifact, ...]:
        """Publish all files of a run or a cached result together, or none of them.

        The files may come from a generator. If it fails or the user stops it, nothing becomes
        visible. A repeated publication with the same content changes nothing.

        Args:
            name: Run or cache key that the files belong to.
            files: All files. A later publication cannot add any.
            inputs: Everything that the files were derived from.

        Returns:
            The published artifacts in the order of their IDs.

        Raises:
            ValueError: If there is no file or no input, a file is invalid or less confidential
                than an input, or another content is already published under this name.
            OSError: If a file cannot be read or written.
        """
        target = self._folder(name)
        sources = tuple(inputs)
        inherited = inherited_class(sources)
        staging = self.root / _STAGING / uuid4().hex
        staging.mkdir(parents=True)
        try:
            artifacts: dict[str, Artifact] = {}
            for file in files:
                file_name = _checked(file.id.value)
                if file_name in artifacts:
                    raise ValueError(f"the artifact {file_name} appears twice")
                size, digest = _write(staging / file_name, _chunks(file.content))
                artifact = Artifact(
                    id=file.id,
                    uri=(target / file_name).relative_to(self.root).as_posix(),
                    media_type=file.media_type,
                    size_bytes=size,
                    digest=digest,
                    access_class=file.access_class or inherited,
                    retention=file.retention,
                )
                artifact.check_inputs(sources)
                artifacts[file_name] = artifact
            if not artifacts:
                raise ValueError("a publication needs at least one file")
            published = tuple(artifacts[key] for key in sorted(artifacts))
            _write(staging / MANIFEST_FILE, [_manifest(published)])
            _sync_folder(staging)
            target.parent.mkdir(exist_ok=True)
            try:
                staging.rename(target)
            except OSError:
                # Both systems refuse to replace a folder with content.
                if not target.exists():
                    raise
                if self.find(name) != published:
                    raise ValueError(f"another content is already published in {target}") from None
            _sync_folder(target.parent)
            return published
        finally:
            # After the renaming there is nothing left to remove.
            shutil.rmtree(staging, ignore_errors=True)

    def find(self, name: RunId | CacheKey) -> tuple[Artifact, ...] | None:
        """Return the artifacts of a run or a cached result after checking every file.

        Returns:
            The artifacts in the order of their IDs, or `None` if nothing is published.

        Raises:
            ValueError: If the manifest or a file was changed.
            OSError: If a file is missing or cannot be read.
        """
        folder = self._folder(name)
        if not folder.exists():
            return None
        artifacts = _read_manifest((folder / MANIFEST_FILE).read_bytes())
        for artifact in artifacts:
            path = folder / artifact.id.value
            if self.path(artifact) != path:
                raise ValueError(f"{artifact.uri} does not belong to {folder}")
            with path.open("rb") as file:
                digest = file_digest(file, "sha256").hexdigest()
            if path.stat().st_size != artifact.size_bytes or digest != artifact.digest.value:
                raise ValueError(f"{path} was changed after its publication")
        return artifacts

    def path(self, artifact: Artifact) -> Path:
        """Return the path of an artifact from `publish` or `find`."""
        return self.root / artifact.uri

    def _folder(self, name: RunId | CacheKey) -> Path:
        if isinstance(name, CacheKey):
            return self.root / _CACHE / name.digest.value
        return self.root / _checked(name.value)


def _checked(name: str) -> str:
    if _DEVICE.fullmatch(name):
        raise ValueError(f"{name!r} is a reserved name on Windows")
    return name


def _manifest(artifacts: tuple[Artifact, ...]) -> bytes:
    records = [artifact.to_json() for artifact in artifacts]
    return canonical_json(
        {
            "schema_version": _SCHEMA_VERSION,
            "artifacts": records,
            "digest": str(digest_of(records)),
        }
    )


def _read_manifest(content: bytes) -> tuple[Artifact, ...]:
    data = parse_json(content)
    if not isinstance(data, dict) or data.keys() != {"schema_version", "artifacts", "digest"}:
        raise ValueError("the manifest of the artifacts has an unknown form")
    if data["schema_version"] != _SCHEMA_VERSION:
        raise ValueError(f"unknown schema_version: {data['schema_version']!r}")
    records = data["artifacts"]
    if not isinstance(records, list) or str(digest_of(records)) != data["digest"]:
        raise ValueError("the manifest of the artifacts was changed")
    return tuple(Artifact.from_json(record) for record in records)


def _chunks(content: bytes | Path) -> Iterator[bytes]:
    if isinstance(content, bytes):
        yield content
        return
    with content.open("rb") as file:
        while chunk := file.read(_CHUNK):
            yield chunk


def _write(path: Path, chunks: Iterable[bytes]) -> tuple[int, Digest]:
    """Write a new file to the disk and return its size and digest."""
    size, digest = 0, sha256()
    with path.open("xb") as file:
        for chunk in chunks:
            file.write(chunk)
            digest.update(chunk)
            size += len(chunk)
        file.flush()
        os.fsync(file.fileno())
    return size, Digest(digest.hexdigest())


def _sync_folder(path: Path) -> None:
    """Write the names in a folder to the disk. Windows offers no such call."""
    if os.name == "posix":
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
