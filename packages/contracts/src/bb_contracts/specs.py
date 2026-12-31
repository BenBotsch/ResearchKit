"""Components, protocols and runs.

A run names every input by its digest. Two runs with the same fingerprint therefore have
the same content, even if they were executed at different times.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Self

from bb_contracts.canonical import digest_of
from bb_contracts.identity import ComponentId, Digest, ProtocolId, Reference, RunId, StudyId
from bb_contracts.manifests import _LICENSE, _MAX_SEED, _NAME, _REASON, _typed, _unique
from bb_contracts.values import Quantity, _fields, _require, _text

type Setting = bool | int | float | str

_ENTRYPOINT = re.compile(
    r"(?=.{1,256}$)[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    r":[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
)


@dataclass(frozen=True, slots=True)
class ComponentSpec:
    """Resolved version of a model, a prompt, an index, a rule or a simulator.

    Attributes:
        id: Name of the component.
        version: Version of the component, starting at 1.
        kind: Kind such as `retriever`.
        entrypoint: Import path in the form `package.module:Name`.
        digest: Digest of the files, such as code or weights. It does not cover the settings.
        params: Resolved settings, sorted by name.
        capabilities: Abilities such as `offline`.
        license_ref: SPDX identifier or `LicenseRef-` name.
    """

    id: ComponentId
    version: int
    kind: str
    entrypoint: str
    digest: Digest
    params: tuple[tuple[str, Setting], ...]
    capabilities: frozenset[str]
    license_ref: str

    def __post_init__(self) -> None:
        _typed(ComponentId, self.id, "id")
        _version(self.version)
        _require(_NAME, self.kind, "kind")
        _require(_ENTRYPOINT, self.entrypoint, "entrypoint")
        _typed(Digest, self.digest, "digest")
        object.__setattr__(self, "params", _settings(self.params))
        for capability in _typed(frozenset, self.capabilities, "capabilities"):
            _require(_NAME, capability, "capability")
        _require(_LICENSE, self.license_ref, "license_ref")

    @property
    def ref(self) -> Reference:
        """Name and version of the component."""
        return Reference(self.id.value, self.version)

    @property
    def fingerprint(self) -> Digest:
        """Digest of the whole specification, including the settings and the files."""
        return digest_of(self.to_json())

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        id_, version, kind, entrypoint, digest, params, capabilities, license_ref = _fields(
            data,
            "id",
            "version",
            "kind",
            "entrypoint",
            "digest",
            "params",
            "capabilities",
            "license_ref",
        )
        return cls(
            id=ComponentId(_text(id_)),
            version=_version(version),
            kind=_text(kind),
            entrypoint=_text(entrypoint),
            digest=Digest(_text(digest)),
            params=_settings(_items(params, "params")),
            capabilities=_unique(capabilities, _text, "capabilities"),
            license_ref=_text(license_ref),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with sorted settings and capabilities."""
        return {
            "id": str(self.id),
            "version": self.version,
            "kind": self.kind,
            "entrypoint": self.entrypoint,
            "digest": str(self.digest),
            "params": dict(self.params),
            "capabilities": sorted(self.capabilities),
            "license_ref": self.license_ref,
        }


class Direction(StrEnum):
    """Desired direction of a metric."""

    HIGHER = "higher"
    LOWER = "lower"


class MissingPolicy(StrEnum):
    """Treatment of planned cases without a value. No policy drops them silently."""

    KEEP_IN_DENOMINATOR = "keep_in_denominator"
    UNDEFINED = "undefined"


@dataclass(frozen=True, slots=True)
class MetricSpec:
    """Definition of a metric. A corrected definition gets a new version.

    Attributes:
        name: Name of the metric.
        version: Version of the definition, starting at 1.
        unit: Unit of the value, `1` for a proportion.
        direction: Whether a higher or a lower value is better.
        population: Cases in the denominator, in one line.
        aggregation: Way from the cases to the value, for example `mean`.
        missing_policy: `undefined` means that one missing case leaves the metric undefined.
    """

    name: str
    version: int
    unit: str
    direction: Direction
    population: str
    aggregation: str
    missing_policy: MissingPolicy

    def __post_init__(self) -> None:
        _require(_NAME, self.name, "metric name")
        _version(self.version)
        Quantity(0, self.unit)
        _typed(Direction, self.direction, "direction")
        _require(_REASON, self.population, "population")
        _require(_NAME, self.aggregation, "aggregation")
        _typed(MissingPolicy, self.missing_policy, "missing_policy")

    @property
    def ref(self) -> Reference:
        """Name and version of the metric."""
        return Reference(self.name, self.version)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        name, version, unit, direction, population, aggregation, missing_policy = _fields(
            data,
            "name",
            "version",
            "unit",
            "direction",
            "population",
            "aggregation",
            "missing_policy",
        )
        return cls(
            name=_text(name),
            version=_version(version),
            unit=_text(unit),
            direction=Direction(_text(direction)),
            population=_text(population),
            aggregation=_text(aggregation),
            missing_policy=MissingPolicy(_text(missing_policy)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "name": self.name,
            "version": self.version,
            "unit": self.unit,
            "direction": self.direction.value,
            "population": self.population,
            "aggregation": self.aggregation,
            "missing_policy": self.missing_policy.value,
        }


@dataclass(frozen=True, slots=True)
class Protocol:
    """Rules of a comparison, fixed before the first result.

    Attributes:
        id: Name of the protocol.
        version: Version, starting at 1. Every change needs a new one.
        task: Task in one line.
        input_schema: Versioned schema of the input.
        label_schema: Versioned schema of the labels.
        metric_specs: At least one metric, sorted by name and version.
        budget: At least one limit per run, for example a number of questions.
        stop_rules: Conditions that end a run early, each in one line. May be empty.
    """

    id: ProtocolId
    version: int
    task: str
    input_schema: Reference
    label_schema: Reference
    metric_specs: tuple[MetricSpec, ...]
    budget: tuple[tuple[str, Quantity], ...]
    stop_rules: tuple[str, ...]

    def __post_init__(self) -> None:
        _typed(ProtocolId, self.id, "id")
        _version(self.version)
        _require(_REASON, self.task, "task")
        _typed(Reference, self.input_schema, "input_schema")
        _typed(Reference, self.label_schema, "label_schema")
        for metric in _typed(tuple, self.metric_specs, "metric_specs"):
            _typed(MetricSpec, metric, "metric")
        metrics = sorted(self.metric_specs, key=lambda item: (item.name, item.version))
        if not metrics or len({metric.ref for metric in metrics}) != len(metrics):
            raise ValueError("metric_specs is empty or names a metric twice")
        budget = _named(self.budget, "budget")
        if not budget:
            raise ValueError("budget names no limit")
        for _, limit in budget:
            if _typed(Quantity, limit, "limit").value < 0:
                raise ValueError("a limit is negative")
        for rule in _typed(tuple, self.stop_rules, "stop_rules"):
            _require(_REASON, rule, "stop rule")
        if len(set(self.stop_rules)) != len(self.stop_rules):
            raise ValueError("stop_rules contains a duplicate")
        object.__setattr__(self, "metric_specs", tuple(metrics))
        object.__setattr__(self, "budget", budget)

    @property
    def ref(self) -> Reference:
        """Name and version of the protocol."""
        return Reference(self.id.value, self.version)

    @property
    def digest(self) -> Digest:
        """Digest of the whole protocol."""
        return digest_of(self.to_json())

    def revise(self, **changes: object) -> Self:
        """Return a changed copy with the next version.

        Raises:
            ValueError: If the identifier or the version is set, or if nothing changes.
        """
        if changes.keys() & {"id", "version"}:
            raise ValueError("a revision keeps the identifier and sets the version itself")
        changed = replace(self, **changes)  # type: ignore[arg-type]
        if changed == self:
            raise ValueError("the revision changes nothing")
        return replace(changed, version=self.version + 1)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        id_, version, task, input_schema, label_schema, metric_specs, budget, stop_rules = _fields(
            data,
            "id",
            "version",
            "task",
            "input_schema",
            "label_schema",
            "metric_specs",
            "budget",
            "stop_rules",
        )
        return cls(
            id=ProtocolId(_text(id_)),
            version=_version(version),
            task=_text(task),
            input_schema=Reference.parse(_text(input_schema)),
            label_schema=Reference.parse(_text(label_schema)),
            metric_specs=tuple(MetricSpec.from_json(item) for item in _list(metric_specs)),
            budget=tuple(
                (name, Quantity.from_json(limit)) for name, limit in _items(budget, "budget")
            ),
            stop_rules=tuple(_text(rule) for rule in _list(stop_rules)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "id": str(self.id),
            "version": self.version,
            "task": self.task,
            "input_schema": str(self.input_schema),
            "label_schema": str(self.label_schema),
            "metric_specs": [metric.to_json() for metric in self.metric_specs],
            "budget": {name: limit.to_json() for name, limit in self.budget},
            "stop_rules": list(self.stop_rules),
        }


@dataclass(frozen=True, slots=True)
class Pin:
    """Reference together with the digest of the content that it names."""

    ref: Reference
    digest: Digest

    def __post_init__(self) -> None:
        _typed(Reference, self.ref, "ref")
        _typed(Digest, self.digest, "digest")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `ref` and `digest`.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        ref, digest = _fields(data, "ref", "digest")
        return cls(Reference.parse(_text(ref)), Digest(_text(digest)))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {"ref": str(self.ref), "digest": str(self.digest)}


@dataclass(frozen=True, slots=True)
class RunComponent:
    """Component in one role of a run, with the fingerprint of its specification."""

    role: str
    component_id: ComponentId
    digest: Digest

    def __post_init__(self) -> None:
        _require(_NAME, self.role, "role")
        _typed(ComponentId, self.component_id, "component_id")
        _typed(Digest, self.digest, "digest")

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read an object with `role`, `component_id` and `digest`.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        role, component_id, digest = _fields(data, "role", "component_id", "digest")
        return cls(_text(role), ComponentId(_text(component_id)), Digest(_text(digest)))

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "role": self.role,
            "component_id": str(self.component_id),
            "digest": str(self.digest),
        }


@dataclass(frozen=True, slots=True)
class RunSpec:
    """One planned execution with all inputs pinned.

    Attributes:
        id: Names the execution. A retry gets a new one.
        study_id: Study that the run belongs to.
        protocol_ref: Protocol with its digest.
        components: At least one component. Every role appears once.
        seed: Seed of the run.
        split_ref: Split with its digest, which also covers the digest of the data.
        environment_ref: Software environment, for example the digest of a lockfile.
        config_digest: Digest of the resolved configuration, which is archived with the run.
    """

    id: RunId
    study_id: StudyId
    protocol_ref: Pin
    components: tuple[RunComponent, ...]
    seed: int
    split_ref: Pin
    environment_ref: Pin
    config_digest: Digest

    def __post_init__(self) -> None:
        _typed(RunId, self.id, "id")
        _typed(StudyId, self.study_id, "study_id")
        _typed(Pin, self.protocol_ref, "protocol_ref")
        for component in _typed(tuple, self.components, "components"):
            _typed(RunComponent, component, "component")
        if not self.components:
            raise ValueError("a run needs at least one component")
        if len({component.role for component in self.components}) != len(self.components):
            raise ValueError("a role appears twice")
        _seed(self.seed)
        _typed(Pin, self.split_ref, "split_ref")
        _typed(Pin, self.environment_ref, "environment_ref")
        _typed(Digest, self.config_digest, "config_digest")
        object.__setattr__(
            self, "components", tuple(sorted(self.components, key=lambda item: item.role))
        )

    @property
    def fingerprint(self) -> Digest:
        """Digest of the content. It covers every field except `id` and `study_id`."""
        content = self.to_json()
        del content["id"], content["study_id"]
        return digest_of(content)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        (
            id_,
            study_id,
            protocol_ref,
            components,
            seed,
            split_ref,
            environment_ref,
            config_digest,
        ) = _fields(
            data,
            "id",
            "study_id",
            "protocol_ref",
            "components",
            "seed",
            "split_ref",
            "environment_ref",
            "config_digest",
        )
        return cls(
            id=RunId(_text(id_)),
            study_id=StudyId(_text(study_id)),
            protocol_ref=Pin.from_json(protocol_ref),
            components=tuple(RunComponent.from_json(item) for item in _list(components)),
            seed=_seed(seed),
            split_ref=Pin.from_json(split_ref),
            environment_ref=Pin.from_json(environment_ref),
            config_digest=Digest(_text(config_digest)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form with components sorted by role."""
        return {
            "id": str(self.id),
            "study_id": str(self.study_id),
            "protocol_ref": self.protocol_ref.to_json(),
            "components": [component.to_json() for component in self.components],
            "seed": self.seed,
            "split_ref": self.split_ref.to_json(),
            "environment_ref": self.environment_ref.to_json(),
            "config_digest": str(self.config_digest),
        }


def _version(value: object) -> int:
    # `bool` is a subclass of `int`, and `True` is not a version.
    if type(value) is not int or value < 1:
        raise ValueError(f"missing or invalid version: {value!r}")
    return value


def _seed(value: object) -> int:
    if type(value) is not int or not 0 <= value <= _MAX_SEED:
        raise ValueError(f"missing or invalid seed: {value!r}")
    return value


def _list(data: object) -> list[object]:
    return _typed(list, data, "value")


def _items(data: object, name: str) -> tuple[tuple[str, object], ...]:
    if not isinstance(data, dict):
        raise ValueError(f"{name} is not an object")
    return tuple(data.items())


def _named[T](pairs: Iterable[tuple[str, T]], name: str) -> tuple[tuple[str, T], ...]:
    """Sort pairs by name and reject malformed or repeated names."""
    items = tuple(pairs)
    for key, _ in items:
        _require(_NAME, key, f"name in {name}")
    if len({key for key, _ in items}) != len(items):
        raise ValueError(f"{name} contains a name twice")
    return tuple(sorted(items, key=lambda item: item[0]))


def _settings(pairs: Iterable[tuple[str, object]]) -> tuple[tuple[str, Setting], ...]:
    """Check flat settings. Nested values are written with dots in the name."""
    checked: list[tuple[str, Setting]] = []
    for name, value in _named(pairs, "settings"):
        if not isinstance(value, bool | int | float | str):
            raise ValueError(f"setting {name!r} is neither a number, a text nor a truth value")
        checked.append((name, value))
    digest_of(dict(checked))  # Rejects NaN, infinity and invalid Unicode.
    return tuple(checked)
