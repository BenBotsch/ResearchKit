import json
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from bb_contracts import (
    Catalogue,
    ComponentSpec,
    DatasetManifest,
    Digest,
    Environment,
    Protocol,
    Reference,
    ResolvedStudy,
    SplitManifest,
    StudyPlan,
    resolve,
)

EXAMPLES = Path(__file__).resolve().parents[3] / "schemas/examples"
ENVIRONMENT = Environment(
    Reference("example-env", 1), Digest("e" * 64), software=(("python", "3.12.0"),)
)


def load(name: str) -> Any:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


PLAN: dict[str, Any] = load("study-plan.json")


def catalogue(
    *,
    protocols: tuple[Protocol, ...] = (Protocol.from_json(load("protocol.json")),),
    components: tuple[ComponentSpec, ...] = (ComponentSpec.from_json(load("component_spec.json")),),
    dataset: str = "fictional-sales@1",
    split: str = "paired-families@1",
) -> Catalogue:
    return Catalogue(
        protocols=protocols,
        components=components,
        datasets={
            Reference.parse(dataset): DatasetManifest.from_json(load("dataset_manifest.json"))
        },
        splits={Reference.parse(split): SplitManifest.from_json(load("split_manifest.json"))},
    )


def run(attempt: int = 1, use: str = "evaluation", **changes: object) -> ResolvedStudy:
    plan = StudyPlan.from_json({**PLAN, **changes})
    return resolve(plan, catalogue(), ENVIRONMENT, use=use, attempt=attempt)


def test_plan_round_trip() -> None:
    assert StudyPlan.from_json(PLAN).to_json() == PLAN


def test_example_plan_leads_to_the_example_run() -> None:
    study = run()
    assert len(study.runs) == len(PLAN["variants"]) * len(PLAN["seeds"])
    assert study.runs[0].to_json() == load("run_spec.json")
    assert len({item.id for item in study.runs}) == len({item.fingerprint for item in study.runs})


def test_configurations_are_archived_with_software_and_data_rights() -> None:
    study = run()
    archive = dict(study.configurations)
    assert {item.config_digest for item in study.runs} == archive.keys()
    for digest, content in archive.items():
        assert sha256(content).hexdigest() == str(digest)
    configuration = json.loads(archive[study.runs[0].config_digest])
    assert configuration["environment"]["software"] == {"python": "3.12.0"}
    assert configuration["dataset"]["allowed_uses"] == ["evaluation"]
    assert configuration["settings"] == {**PLAN["fixed"], "temporal": False}
    assert configuration["components"]["retriever"]["params"] == {"rank_constant": 60}


def test_retry_has_another_id_and_the_same_fingerprint() -> None:
    first, second = run().runs[0], run(attempt=2).runs[0]
    assert first.id != second.id
    assert first.fingerprint == second.fingerprint


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"protocol": "lex.temporal@2"}, "protocol lex.temporal@2"),
        ({"dataset": "fictional-sales@2"}, "dataset fictional-sales@2"),
        ({"split": "other@1"}, "split other@1"),
        ({"primary": "recall@1"}, "metric recall@1"),
        ({"variants": [{"id": "a", "retriever": "rrf@2"}]}, "component rrf@2"),
        ({"dataset": "x@1", "split": "y@1"}, "dataset x@1, split y@1"),
    ],
)
def test_unresolved_reference_stops(changes: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=f"unresolved references: .*{message}"):
        run(**changes)


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda: run(use="training"), "does not permit the use 'training'"),
        (lambda: run(resampling_unit="case"), "group key 'case_family'"),
        (lambda: run(failure_policy="undefined"), "failure_policy differs"),
        (lambda: run(attempt=0), "invalid version"),
        (
            lambda: run(variants=[{"id": name, "retriever": "rrf@1"} for name in "ab"]),
            "'b' has the same content",
        ),
    ],
)
def test_contradiction_stops(call: Callable[[], object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        call()


def test_split_of_other_data_stops() -> None:
    other = catalogue()
    reference = Reference.parse(PLAN["dataset"])
    changed = {**load("dataset_manifest.json"), "sha256": "0" * 64}
    other.datasets[reference] = DatasetManifest.from_json(changed)
    with pytest.raises(ValueError, match="belongs to other data"):
        resolve(StudyPlan.from_json(PLAN), other, ENVIRONMENT, use="evaluation")


@pytest.mark.parametrize(
    ("variant", "message"),
    [
        ({"id": "a", "temporal": True}, "names no component"),
        ({"id": "a", "retriever": "rrf"}, "invalid reference"),
        ({"id": "a.b", "retriever": "rrf@1"}, "variant id"),
        ({"retriever": "rrf@1"}, "not a text"),
        ({"id": "a", "retriever": "rrf@1", "top_k": 9}, "overrides fixed 'top_k'"),
    ],
)
def test_invalid_variant(variant: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        StudyPlan.from_json({**PLAN, "variants": [variant]})


@pytest.mark.parametrize(
    "changes",
    [
        {"seeds": [17, 17]},
        {"seeds": []},
        {"variants": [PLAN["variants"][0]] * 2},
        {"schema_version": "2.0"},
        {"network": True},
    ],
)
def test_invalid_plan(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        StudyPlan.from_json({**PLAN, **changes})


def test_changed_content_needs_a_new_version() -> None:
    protocol = Protocol.from_json(load("protocol.json"))
    changed = Protocol.from_json({**load("protocol.json"), "task": "Another task."})
    with pytest.raises(ValueError, match="needs a new version"):
        catalogue(protocols=(protocol, changed))
    component = ComponentSpec.from_json({**load("component_spec.json"), "params": {}})
    with pytest.raises(ValueError, match="needs a new version"):
        catalogue(components=(ComponentSpec.from_json(load("component_spec.json")), component))
    catalogue(protocols=(protocol, protocol, protocol.revise(task="Another task.")))


def test_changed_metric_needs_a_new_version() -> None:
    protocol = Protocol.from_json(load("protocol.json"))
    data = load("protocol.json")
    metric = {**data["metric_specs"][0], "unit": "%"}
    revised = Protocol.from_json({**data, "version": 2, "metric_specs": [metric]})
    with pytest.raises(ValueError, match="applicable_version_accuracy@1 has two"):
        catalogue(protocols=(protocol, revised))


def test_reference_names_its_manifest() -> None:
    with pytest.raises(ValueError, match="manifest with the id fictional-sales"):
        catalogue(dataset="other@1")
    with pytest.raises(ValueError, match="manifest with the id paired-families"):
        catalogue(split="other@1")
