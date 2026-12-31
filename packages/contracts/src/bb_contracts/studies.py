"""Study plans and their resolution into pinned runs.

The resolver runs before the first execution. It returns either every planned run with
all digests or an error, so a study never starts with an open reference.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Self

from bb_contracts.canonical import canonical_json, digest_of
from bb_contracts.identity import Digest, Reference, RunId, StudyId
from bb_contracts.manifests import _NAME, DatasetManifest, SplitManifest, _typed
from bb_contracts.specs import (
    ComponentSpec,
    MissingPolicy,
    Pin,
    Protocol,
    RunComponent,
    RunSpec,
    Setting,
    _items,
    _list,
    _named,
    _seed,
    _settings,
    _version,
)
from bb_contracts.values import _fields, _require, _text

_SCHEMA_VERSION = "1.0"
# Without dots, so that a run ID can be split into study, variant, seed and attempt.
_VARIANT = re.compile(r"(?=.{1,128}$)[a-z0-9]+(?:[_-][a-z0-9]+)*")
_SOFTWARE_VERSION = re.compile(r"[!-~]{1,128}")


class Network(StrEnum):
    """Network access of the runs."""

    DISABLED = "disabled"
    ENABLED = "enabled"


@dataclass(frozen=True, slots=True)
class Variant:
    """One of the compared configurations.

    In the JSON form a text is always a reference to a component, and its key is the role.
    Numbers and truth values are settings.
    """

    id: str
    components: tuple[tuple[str, Reference], ...]
    settings: tuple[tuple[str, bool | int | float], ...]

    def __post_init__(self) -> None:
        _require(_VARIANT, self.id, "variant id")
        components = _named(self.components, "components")
        if not components:
            raise ValueError(f"variant {self.id!r} names no component")
        for _, reference in components:
            _typed(Reference, reference, "component")
        settings = _settings(self.settings)
        if any(isinstance(value, str) for _, value in settings):
            raise ValueError("a text in a variant has to be a reference to a component")
        names = {name for name, _ in components} | {name for name, _ in settings}
        if "id" in names or len(names) != len(components) + len(settings):
            raise ValueError(f"variant {self.id!r} uses a name twice")
        object.__setattr__(self, "components", components)
        object.__setattr__(self, "settings", settings)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `id`, references and settings.

        Raises:
            ValueError: If a value is malformed or a text is not a versioned reference.
        """
        items = dict(_items(data, "variant"))
        id_ = _text(items.pop("id", None))
        components = tuple(
            (name, Reference.parse(value)) for name, value in items.items() if type(value) is str
        )
        settings = _settings(
            (name, value) for name, value in items.items() if type(value) is not str
        )
        return cls(id_, components, settings)  # type: ignore[arg-type]

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        components = {role: str(reference) for role, reference in self.components}
        return {"id": self.id, **components, **dict(self.settings)}


@dataclass(frozen=True, slots=True)
class StudyPlan:
    """Planned comparison, written before the first run.

    Attributes:
        study_id: Name of the study.
        protocol: Protocol of all runs.
        dataset: Dataset of all runs.
        split: Split of this dataset.
        variants: At least one variant. The order is kept.
        fixed: Settings that all variants share.
        seeds: At least one seed. Every variant runs once per seed.
        primary: Metric that decides the study.
        resampling_unit: Name of the group for the intervals, equal to the dataset's group key.
        failure_policy: Treatment of missing cases, equal to the policy of the primary metric.
        network: Network access of the runs.
    """

    study_id: StudyId
    protocol: Reference
    dataset: Reference
    split: Reference
    variants: tuple[Variant, ...]
    fixed: tuple[tuple[str, Setting], ...]
    seeds: tuple[int, ...]
    primary: Reference
    resampling_unit: str
    failure_policy: MissingPolicy
    network: Network

    def __post_init__(self) -> None:
        _typed(StudyId, self.study_id, "study_id")
        for name in ("protocol", "dataset", "split", "primary"):
            _typed(Reference, getattr(self, name), name)
        for variant in _typed(tuple, self.variants, "variants"):
            _typed(Variant, variant, "variant")
        if not self.variants:
            raise ValueError("a study needs at least one variant")
        if len({variant.id for variant in self.variants}) != len(self.variants):
            raise ValueError("a variant id appears twice")
        object.__setattr__(self, "fixed", _settings(self.fixed))
        fixed = {name for name, _ in self.fixed}
        for variant in self.variants:
            repeated = fixed & {name for name, _ in (*variant.components, *variant.settings)}
            if repeated:
                raise ValueError(f"variant {variant.id!r} overrides fixed {min(repeated)!r}")
        for seed in _typed(tuple, self.seeds, "seeds"):
            _seed(seed)
        if not self.seeds or len(set(self.seeds)) != len(self.seeds):
            raise ValueError("seeds is empty or contains a duplicate")
        _require(_NAME, self.resampling_unit, "resampling_unit")
        _typed(MissingPolicy, self.failure_policy, "failure_policy")
        _typed(Network, self.network, "network")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        (
            schema_version,
            study_id,
            protocol,
            dataset,
            split,
            variants,
            fixed,
            seeds,
            primary,
            resampling_unit,
            failure_policy,
            network,
        ) = _fields(
            data,
            "schema_version",
            "study_id",
            "protocol",
            "dataset",
            "split",
            "variants",
            "fixed",
            "seeds",
            "primary",
            "resampling_unit",
            "failure_policy",
            "network",
        )
        if schema_version != _SCHEMA_VERSION:
            raise ValueError(f"unknown schema_version: {schema_version!r}")
        return cls(
            study_id=StudyId(_text(study_id)),
            protocol=Reference.parse(_text(protocol)),
            dataset=Reference.parse(_text(dataset)),
            split=Reference.parse(_text(split)),
            variants=tuple(Variant.from_json(item) for item in _list(variants)),
            fixed=_settings(_items(fixed, "fixed")),
            seeds=tuple(_seed(seed) for seed in _list(seeds)),
            primary=Reference.parse(_text(primary)),
            resampling_unit=_text(resampling_unit),
            failure_policy=MissingPolicy(_text(failure_policy)),
            network=Network(_text(network)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "schema_version": _SCHEMA_VERSION,
            "study_id": str(self.study_id),
            "protocol": str(self.protocol),
            "dataset": str(self.dataset),
            "split": str(self.split),
            "variants": [variant.to_json() for variant in self.variants],
            "fixed": dict(self.fixed),
            "seeds": list(self.seeds),
            "primary": str(self.primary),
            "resampling_unit": self.resampling_unit,
            "failure_policy": self.failure_policy.value,
            "network": self.network.value,
        }


@dataclass(frozen=True, slots=True)
class Environment:
    """Software of a run.

    Attributes:
        ref: Name and version of the environment.
        lock_digest: Digest of the lockfile.
        software: Versions by name, for example of Python and the installed packages.
    """

    ref: Reference
    lock_digest: Digest
    software: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        _typed(Reference, self.ref, "ref")
        _typed(Digest, self.lock_digest, "lock_digest")
        software = _named(self.software, "software")
        if not software:
            raise ValueError("software names no version")
        for _, version in software:
            _require(_SOFTWARE_VERSION, version, "software version")
        object.__setattr__(self, "software", software)

    @property
    def pin(self) -> Pin:
        """Reference with the digest of the whole environment."""
        return Pin(self.ref, digest_of(self.to_json()))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "ref": str(self.ref),
            "lock_digest": str(self.lock_digest),
            "software": dict(self.software),
        }


class Catalogue:
    """Known protocols, components, datasets and splits by reference.

    One reference always means one content. Two protocols, components or metrics with the
    same reference and different content are rejected.
    """

    def __init__(
        self,
        *,
        protocols: Iterable[Protocol],
        components: Iterable[ComponentSpec],
        datasets: Mapping[Reference, DatasetManifest],
        splits: Mapping[Reference, SplitManifest],
    ) -> None:
        """Index the entries.

        Raises:
            ValueError: If a reference has two contents or does not name its manifest.
        """
        self.protocols: dict[Reference, Protocol] = {}
        self.components: dict[Reference, ComponentSpec] = {}
        self.datasets = dict(datasets)
        self.splits = dict(splits)
        metrics: dict[Reference, Digest] = {}
        for protocol in protocols:
            known = self.protocols.setdefault(protocol.ref, protocol)
            _same(protocol.ref, known.digest, protocol.digest)
            for metric in protocol.metric_specs:
                digest = digest_of(metric.to_json())
                _same(metric.ref, metrics.setdefault(metric.ref, digest), digest)
        for component in components:
            entry = self.components.setdefault(component.ref, component)
            _same(component.ref, entry.fingerprint, component.fingerprint)
        names = [(reference, dataset.id.value) for reference, dataset in self.datasets.items()]
        names += [(reference, split.id.value) for reference, split in self.splits.items()]
        for reference, name in names:
            if reference.name != name:
                raise ValueError(f"{reference} refers to a manifest with the id {name}")


@dataclass(frozen=True, slots=True)
class ResolvedStudy:
    """Runs of a study and the configurations behind their `config_digest`.

    Attributes:
        runs: One run per variant and seed, in the order of the plan.
        configurations: Canonical JSON by digest, to be archived with the runs.
    """

    runs: tuple[RunSpec, ...]
    configurations: tuple[tuple[Digest, bytes], ...]


def resolve(
    plan: StudyPlan,
    catalogue: Catalogue,
    environment: Environment,
    *,
    use: str,
    attempt: int = 1,
) -> ResolvedStudy:
    """Pin every input of a study before the first run.

    Args:
        plan: Planned comparison.
        catalogue: Known protocols, components and data.
        environment: Software of the runs.
        use: Intended use of the data, such as `evaluation`.
        attempt: Number of the attempt. A retry has another run ID and the same fingerprint.

    Returns:
        All runs with their configurations.

    Raises:
        ValueError: If a reference is unresolved, if the data may not be used in this way
            or if the plan contradicts its protocol, dataset or split.
    """
    _version(attempt)
    _check(plan, catalogue)
    protocol = catalogue.protocols[plan.protocol]
    dataset = catalogue.datasets[plan.dataset]
    split = catalogue.splits[plan.split]
    if use not in dataset.allowed_uses:
        raise ValueError(f"{plan.dataset} does not permit the use {use!r}")

    runs: list[RunSpec] = []
    configurations: dict[Digest, bytes] = {}
    for variant in plan.variants:
        components = {role: catalogue.components[ref] for role, ref in variant.components}
        configuration = {
            "protocol": protocol.to_json(),
            "dataset": dataset.to_json(),
            "split": Pin(plan.split, split.digest).to_json(),
            "components": {role: spec.to_json() for role, spec in components.items()},
            "settings": dict((*plan.fixed, *variant.settings)),
            "environment": environment.to_json(),
            "use": use,
            "network": plan.network.value,
        }
        config_digest = digest_of(configuration)
        if config_digest in configurations:
            raise ValueError(f"variant {variant.id!r} has the same content as another one")
        configurations[config_digest] = canonical_json(configuration)
        runs.extend(
            RunSpec(
                id=RunId(f"{plan.study_id}.{variant.id}.s{seed}.a{attempt}"),
                study_id=plan.study_id,
                protocol_ref=Pin(plan.protocol, protocol.digest),
                components=tuple(
                    RunComponent(role, spec.id, spec.fingerprint)
                    for role, spec in components.items()
                ),
                seed=seed,
                split_ref=Pin(plan.split, split.digest),
                environment_ref=environment.pin,
                config_digest=config_digest,
            )
            for seed in plan.seeds
        )
    return ResolvedStudy(tuple(runs), tuple(configurations.items()))


def _unresolved(plan: StudyPlan, catalogue: Catalogue) -> list[str]:
    """Return all open references at once, so that one attempt shows every gap."""
    missing: dict[str, None] = {}
    if plan.protocol not in catalogue.protocols:
        missing[f"protocol {plan.protocol}"] = None
    elif plan.primary not in {m.ref for m in catalogue.protocols[plan.protocol].metric_specs}:
        missing[f"metric {plan.primary}"] = None
    if plan.dataset not in catalogue.datasets:
        missing[f"dataset {plan.dataset}"] = None
    if plan.split not in catalogue.splits:
        missing[f"split {plan.split}"] = None
    for variant in plan.variants:
        for _, reference in variant.components:
            if reference not in catalogue.components:
                missing[f"component {reference}"] = None
    return list(missing)


def _check(plan: StudyPlan, catalogue: Catalogue) -> None:
    """Raise an error if the plan has an open reference or contradicts its entries."""
    unresolved = _unresolved(plan, catalogue)
    if unresolved:
        raise ValueError(f"unresolved references: {', '.join(unresolved)}")
    protocol = catalogue.protocols[plan.protocol]
    dataset = catalogue.datasets[plan.dataset]
    split = catalogue.splits[plan.split]
    if split.dataset_digest != dataset.sha256:
        raise ValueError(f"{plan.split} belongs to other data than {plan.dataset}")
    if plan.resampling_unit != dataset.group_key:
        raise ValueError(f"resampling_unit differs from the group key {dataset.group_key!r}")
    primary = next(metric for metric in protocol.metric_specs if metric.ref == plan.primary)
    if plan.failure_policy != primary.missing_policy:
        raise ValueError(f"failure_policy differs from the policy of {plan.primary}")


def _same(reference: Reference, known: Digest, digest: Digest) -> None:
    if known != digest:
        raise ValueError(f"{reference} has two different contents, a change needs a new version")
