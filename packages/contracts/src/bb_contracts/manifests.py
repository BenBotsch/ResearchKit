"""Manifests of datasets and splits.

A manifest that cannot be built blocks the dataset, so a run never starts without a
stated origin, a permitted use, a data class and separated groups.
"""

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from bb_contracts.canonical import digest_of
from bb_contracts.identity import DatasetId, Digest, GroupId, Reference, SplitId
from bb_contracts.values import _fields, _require, _text

_NAME = re.compile(r"(?=.{1,128}$)[a-z0-9]+(?:[._-][a-z0-9]+)*")
_REVISION = re.compile(r"[!-~]{1,128}")
_SOURCE = re.compile(
    r"(?=.{1,2048}$)(?:https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:[/?#][!-~]*)?"
    r"|doi:10\.[0-9]{4,9}/[!-~]+|urn:[a-z0-9][a-z0-9-]{1,31}:[!-~]+)"
)
_LICENSE = re.compile(
    r"(?!(?:NONE|NOASSERTION|UNKNOWN|Unknown|unknown)$)[A-Za-z0-9][A-Za-z0-9.+-]{0,127}"
)
_REASON = re.compile(r"(?=.{1,500}$)[^\s](?:.*[^\s])?")
_MAX_SEED = 2**53 - 1  # Larger integers lose precision in many JSON readers.


class Sensitivity(StrEnum):
    """Data class of a dataset. There is no default and no value for an unknown class."""

    PUBLIC = "public"
    SYNTHETIC_REVIEWED = "synthetic-reviewed"
    RESTRICTED = "restricted"
    SENSITIVE = "sensitive"


@dataclass(frozen=True, slots=True)
class DatasetManifest:
    """Origin, permitted use and content of one dataset revision.

    Only the form of the origin and the licence is checked. Whether the statements are
    true remains the task of a review.

    Attributes:
        id: Name of the dataset.
        revision: Revision given by the source, in visible ASCII characters.
        sha256: Digest of the data, not of this manifest.
        source_uri: `https`, `http`, `doi` or `urn` without a user name or password.
        license_ref: SPDX identifier or `LicenseRef-` name.
        allowed_uses: Permitted uses such as `evaluation`. Every other use is forbidden.
        sensitivity: Data class.
        group_key: Name of the field that assigns a case to its group.
        schema_rev: Versioned schema of the records in the dataset.
    """

    id: DatasetId
    revision: str
    sha256: Digest
    source_uri: str
    license_ref: str
    allowed_uses: frozenset[str]
    sensitivity: Sensitivity
    group_key: str
    schema_rev: Reference

    def __post_init__(self) -> None:
        _typed(DatasetId, self.id, "id")
        _require(_REVISION, self.revision, "revision")
        _typed(Digest, self.sha256, "sha256")
        # The text stays out of the message, because it may contain a password.
        if not isinstance(self.source_uri, str) or not _SOURCE.fullmatch(self.source_uri):
            raise ValueError("missing or invalid source_uri")
        _require(_LICENSE, self.license_ref, "license_ref")
        _typed(frozenset, self.allowed_uses, "allowed_uses")
        if not self.allowed_uses:
            raise ValueError("allowed_uses names no permitted use")
        for use in self.allowed_uses:
            _require(_NAME, use, "allowed use")
        _typed(Sensitivity, self.sensitivity, "sensitivity")
        _require(_NAME, self.group_key, "group_key")
        _typed(Reference, self.schema_rev, "schema_rev")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        (
            id_,
            revision,
            sha256,
            source_uri,
            license_ref,
            allowed_uses,
            sensitivity,
            group_key,
            schema_rev,
        ) = _fields(
            data,
            "id",
            "revision",
            "sha256",
            "source_uri",
            "license_ref",
            "allowed_uses",
            "sensitivity",
            "group_key",
            "schema_rev",
        )
        return cls(
            id=DatasetId(_text(id_)),
            revision=_text(revision),
            sha256=Digest(_text(sha256)),
            source_uri=_text(source_uri),
            license_ref=_text(license_ref),
            allowed_uses=_unique(allowed_uses, _text, "allowed_uses"),
            sensitivity=Sensitivity(_text(sensitivity)),
            group_key=_text(group_key),
            schema_rev=Reference.parse(_text(schema_rev)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with sorted uses."""
        return {
            "id": str(self.id),
            "revision": self.revision,
            "sha256": str(self.sha256),
            "source_uri": self.source_uri,
            "license_ref": self.license_ref,
            "allowed_uses": sorted(self.allowed_uses),
            "sensitivity": self.sensitivity.value,
            "group_key": self.group_key,
            "schema_rev": str(self.schema_rev),
        }


@dataclass(frozen=True, slots=True)
class Partition:
    """Named set of groups, for example `train` or `test`."""

    name: str
    groups: frozenset[GroupId]

    def __post_init__(self) -> None:
        _require(_NAME, self.name, "partition name")
        _typed(frozenset, self.groups, "groups")
        if not self.groups:
            raise ValueError(f"partition {self.name!r} has no groups")
        for group in self.groups:
            _typed(GroupId, group, "group")


@dataclass(frozen=True, slots=True)
class Exclusion:
    """Group that belongs to no partition, with the reason in one line."""

    group: GroupId
    reason: str

    def __post_init__(self) -> None:
        _typed(GroupId, self.group, "group")
        _require(_REASON, self.reason, "reason")


@dataclass(frozen=True, slots=True)
class SplitManifest:
    """Assignment of whole groups to partitions.

    The order of partitions and exclusions carries no meaning and is sorted.

    Attributes:
        id: Name of the split.
        dataset_digest: Field `sha256` of the dataset manifest.
        method: Versioned procedure that produced the split.
        seed: Seed of the procedure. A procedure without randomness uses 0.
        partitions: At least one partition. No group appears twice.
        exclusions: Groups that were left out.
    """

    id: SplitId
    dataset_digest: Digest
    method: Reference
    seed: int
    partitions: tuple[Partition, ...]
    exclusions: tuple[Exclusion, ...] = ()

    def __post_init__(self) -> None:
        _typed(SplitId, self.id, "id")
        _typed(Digest, self.dataset_digest, "dataset_digest")
        _typed(Reference, self.method, "method")
        if type(self.seed) is not int or not 0 <= self.seed <= _MAX_SEED:
            raise ValueError(f"missing or invalid seed: {self.seed!r}")
        for partition in _typed(tuple, self.partitions, "partitions"):
            _typed(Partition, partition, "partition")
        for exclusion in _typed(tuple, self.exclusions, "exclusions"):
            _typed(Exclusion, exclusion, "exclusion")
        if not self.partitions:
            raise ValueError("a split needs at least one partition")
        if len({partition.name for partition in self.partitions}) != len(self.partitions):
            raise ValueError("a partition name appears twice")
        uses = Counter(group for partition in self.partitions for group in partition.groups)
        uses.update(exclusion.group for exclusion in self.exclusions)
        repeated = sorted(str(group) for group, count in uses.items() if count > 1)
        if repeated:
            raise ValueError(
                f"{len(repeated)} groups are assigned more than once, for example {repeated[0]!r}"
            )
        object.__setattr__(
            self, "partitions", tuple(sorted(self.partitions, key=lambda item: item.name))
        )
        object.__setattr__(
            self, "exclusions", tuple(sorted(self.exclusions, key=lambda item: item.group.value))
        )

    @property
    def digest(self) -> Digest:
        """Fingerprint of the content. It covers every field except `id` and `digest`."""
        return digest_of(self._content())

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form and verify its digest.

        Raises:
            ValueError: If a field is missing, unknown or malformed, if a group is
                assigned more than once or if the digest does not match the content.
        """
        id_, dataset_digest, method, seed, partitions, exclusions, digest = _fields(
            data,
            "id",
            "dataset_digest",
            "method",
            "seed",
            "partitions",
            "exclusions",
            "digest",
        )
        if not isinstance(seed, int):
            raise ValueError(f"missing or invalid seed: {seed!r}")
        if not isinstance(partitions, dict):
            raise ValueError("partitions is not an object")
        if not isinstance(exclusions, list):
            raise ValueError("exclusions is not a list")
        split = cls(
            id=SplitId(_text(id_)),
            dataset_digest=Digest(_text(dataset_digest)),
            method=Reference.parse(_text(method)),
            seed=seed,
            partitions=tuple(
                Partition(_text(name), _unique(groups, _group, "groups"))
                for name, groups in partitions.items()
            ),
            exclusions=tuple(_exclusion(item) for item in exclusions),
        )
        if Digest(_text(digest)) != split.digest:
            raise ValueError("the digest does not match the content of the split")
        return split

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with sorted groups and the digest."""
        return {"id": str(self.id), **self._content(), "digest": str(self.digest)}

    def _content(self) -> dict[str, object]:
        return {
            "dataset_digest": str(self.dataset_digest),
            "method": str(self.method),
            "seed": self.seed,
            "partitions": {
                partition.name: sorted(str(group) for group in partition.groups)
                for partition in self.partitions
            },
            "exclusions": [
                {"group": str(item.group), "reason": item.reason} for item in self.exclusions
            ],
        }


def _typed[T](kind: type[T], value: object, name: str) -> T:
    if not isinstance(value, kind):
        raise ValueError(f"{name} is not a {kind.__name__}")
    return value


def _group(value: object) -> GroupId:
    return GroupId(_text(value))


def _exclusion(data: object) -> Exclusion:
    group, reason = _fields(data, "group", "reason")
    return Exclusion(_group(group), _text(reason))


def _unique[T](data: object, read: Callable[[object], T], name: str) -> frozenset[T]:
    """Read a list as a set and reject duplicates instead of dropping them."""
    if not isinstance(data, list):
        raise ValueError(f"{name} is not a list")
    items = frozenset(read(item) for item in data)
    if len(items) != len(data):
        raise ValueError(f"{name} contains a duplicate")
    return items
