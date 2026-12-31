import dataclasses
import pickle
from typing import Any

import pytest
from bb_contracts import ComponentSpec, Digest, MetricSpec, Protocol, Quantity, RunId, RunSpec

METRIC: dict[str, Any] = {
    "name": "accuracy",
    "version": 1,
    "unit": "1",
    "direction": "higher",
    "population": "All planned cases.",
    "aggregation": "mean",
    "missing_policy": "keep_in_denominator",
}
PROTOCOL: dict[str, Any] = {
    "id": "lex.temporal",
    "version": 1,
    "task": "Find the applicable version.",
    "input_schema": "question@1",
    "label_schema": "answer@1",
    "metric_specs": [METRIC, {**METRIC, "name": "latency", "unit": "ms", "direction": "lower"}],
    "budget": {"questions": {"value": 6.0, "unit": "1"}, "wall_time": {"value": 60.0, "unit": "s"}},
    "stop_rules": ["Stop when the budget is used up."],
}
COMPONENT: dict[str, Any] = {
    "id": "rrf",
    "version": 1,
    "kind": "retriever",
    "entrypoint": "example.retrieval:Fusion",
    "digest": "a" * 64,
    "params": {"k": 60, "name": "x", "normalise": True, "weight": 0.5},
    "capabilities": ["offline", "ranked"],
    "license_ref": "MIT",
}
RUN: dict[str, Any] = {
    "id": "study.hybrid.s17.a1",
    "study_id": "study",
    "protocol_ref": {"ref": "lex.temporal@1", "digest": "a" * 64},
    "components": [
        {"role": "judge", "component_id": "rules", "digest": "b" * 64},
        {"role": "retriever", "component_id": "rrf", "digest": "c" * 64},
    ],
    "seed": 17,
    "split_ref": {"ref": "families@1", "digest": "d" * 64},
    "environment_ref": {"ref": "locked@1", "digest": "e" * 64},
    "config_digest": "f" * 64,
}


@pytest.mark.parametrize(
    ("kind", "data"),
    [(ComponentSpec, COMPONENT), (MetricSpec, METRIC), (Protocol, PROTOCOL), (RunSpec, RUN)],
)
def test_round_trip(kind: Any, data: dict[str, Any]) -> None:
    spec = kind.from_json(data)
    assert spec.to_json() == data
    assert pickle.loads(pickle.dumps(spec)) == spec
    assert hash(kind.from_json(data)) == hash(spec)
    with pytest.raises(ValueError, match="exactly the fields"):
        kind.from_json({**data, "note": ""})


def test_order_without_meaning_does_not_change_the_digest() -> None:
    protocol = {
        **PROTOCOL,
        "metric_specs": PROTOCOL["metric_specs"][::-1],
        "budget": dict(reversed(PROTOCOL["budget"].items())),
    }
    assert Protocol.from_json(protocol).digest == Protocol.from_json(PROTOCOL).digest
    run = {**RUN, "components": RUN["components"][::-1]}
    assert RunSpec.from_json(run).fingerprint == RunSpec.from_json(RUN).fingerprint


@pytest.mark.parametrize(
    ("field", "value"),
    [("params", {"k": 61}), ("digest", "b" * 64), ("version", 2), ("license_ref", "Apache-2.0")],
)
def test_component_fingerprint_covers_settings_and_files(field: str, value: object) -> None:
    changed = ComponentSpec.from_json({**COMPONENT, field: value})
    assert changed.fingerprint != ComponentSpec.from_json(COMPONENT).fingerprint


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("params", {"nested": {"k": 1}}),
        ("params", {"k": float("nan")}),
        ("params", {"k": None}),
        ("entrypoint", "example.retrieval"),
        ("entrypoint", "../retrieval.py:Fusion"),
        ("digest", "latest"),
        ("license_ref", "unknown"),
    ],
)
def test_unresolved_component_is_rejected(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        ComponentSpec.from_json({**COMPONENT, field: value})


def test_protocol_is_immutable() -> None:
    protocol = Protocol.from_json(PROTOCOL)
    with pytest.raises(dataclasses.FrozenInstanceError):
        protocol.task = "Another task."  # type: ignore[misc]
    revised = protocol.revise(budget=(("questions", Quantity(8, "1")),))
    assert (protocol.version, revised.version) == (1, 2)
    assert protocol.to_json() == PROTOCOL
    assert protocol.digest != revised.digest


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"version": 5}, "sets the version"),
        ({"task": PROTOCOL["task"]}, "changes nothing"),
        ({"budget": ()}, "names no limit"),
    ],
)
def test_invalid_revision(changes: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        Protocol.from_json(PROTOCOL).revise(**changes)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("metric_specs", []),
        ("metric_specs", [METRIC, {**METRIC, "unit": "%"}]),
        ("metric_specs", [{**METRIC, "missing_policy": "drop"}]),
        ("budget", {"questions": {"value": -1, "unit": "1"}}),
        ("stop_rules", ["Stop.", "Stop."]),
        ("input_schema", "question"),
        ("version", True),
    ],
)
def test_incomplete_protocol_is_rejected(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        Protocol.from_json({**PROTOCOL, field: value})


def test_fingerprint_ignores_run_id() -> None:
    run = RunSpec.from_json(RUN)
    retry = dataclasses.replace(run, id=RunId("study.hybrid.s17.a2"))
    assert retry != run
    assert retry.fingerprint == run.fingerprint


@pytest.mark.parametrize("field", sorted(RUN.keys() - {"id", "study_id"}))
def test_fingerprint_covers_the_content(field: str) -> None:
    other: dict[str, object] = {
        "seed": 18,
        "config_digest": "0" * 64,
        "components": RUN["components"][:1],
    }
    value = other.get(field, {"ref": "other@1", "digest": "0" * 64})
    changed = RunSpec.from_json({**RUN, field: value})
    assert changed.fingerprint != RunSpec.from_json(RUN).fingerprint


@pytest.mark.parametrize("components", [[], [RUN["components"][0]] * 2])
def test_every_role_appears_once(components: list[object]) -> None:
    with pytest.raises(ValueError):
        RunSpec.from_json({**RUN, "components": components})


def test_plain_text_is_not_a_digest() -> None:
    with pytest.raises(ValueError, match="config_digest"):
        dataclasses.replace(RunSpec.from_json(RUN), config_digest="f" * 64)  # type: ignore[arg-type]
    assert RunSpec.from_json(RUN).config_digest == Digest("f" * 64)
