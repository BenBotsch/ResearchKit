"""The JSON schemas, the example files and the Python contracts must agree."""

import copy
import json
from collections.abc import Callable, Iterable, Iterator, Set
from pathlib import Path
from typing import Any

import pytest
from bb_contracts import (
    Artifact,
    Bundle,
    ComponentSpec,
    DatasetManifest,
    Evidence,
    Prediction,
    Protocol,
    Review,
    RunSpec,
    Score,
    SplitManifest,
    StudyPlan,
    import_bundle,
    json_schemas,
)
from jsonschema import Draft202012Validator

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"
READERS: dict[str, Callable[[object], object]] = {
    "artifact": Artifact.from_json,
    "bundle": lambda data: import_bundle(json.dumps(data)),
    "component_spec": ComponentSpec.from_json,
    "dataset_manifest": DatasetManifest.from_json,
    "evidence": Evidence.from_json,
    "prediction": Prediction.from_json,
    "protocol": Protocol.from_json,
    "review": Review.from_json,
    "run_spec": RunSpec.from_json,
    "score": Score.from_json,
    "split_manifest": SplitManifest.from_json,
    "study_plan": StudyPlan.from_json,
}
FILES = {"study_plan": "study-plan"}  # The guide uses a hyphen in this name.
# JSON Schema cannot compare two parts of a document or compute a digest.
ONLY_IN_PYTHON = {
    "bundle.unknown-run.json",
    "evidence.reversed-validity.json",
    "protocol.repeated-metric.json",
    "run_spec.repeated-role.json",
    "score.reversed-bounds.json",
    "split_manifest.changed-content.json",
    "split_manifest.group-overlap.json",
    "study_plan.overridden-setting.json",
}
ERRORS = {
    "artifact.path-outside.json": "invalid uri",
    "bundle.unknown-run.json": "unknown run",
    "bundle.unknown-version.json": "unknown schema_version",
    "component_spec.missing-digest.json": "not a text",
    "component_spec.unknown-licence.json": "license_ref",
    "dataset_manifest.missing-use.json": "names no permitted use",
    "dataset_manifest.unknown-origin.json": "source_uri",
    "dataset_manifest.unknown-sensitivity.json": "not a valid Sensitivity",
    "evidence.reversed-validity.json": "not after valid_from",
    "prediction.abstention-without-reason.json": "reason_code",
    "prediction.failure-with-value.json": "neither a value",
    "protocol.dropped-cases.json": "not a valid MissingPolicy",
    "protocol.missing-budget.json": "names no limit",
    "protocol.repeated-metric.json": "names a metric twice",
    "review.without-digest.json": "invalid Digest",
    "run_spec.repeated-role.json": "role appears twice",
    "run_spec.unpinned-split.json": "ref, digest",
    "score.missing-as-zero.json": "neither an estimate",
    "score.reversed-bounds.json": "lower bound is above",
    "split_manifest.changed-content.json": "digest does not match",
    "split_manifest.group-overlap.json": "more than once",
    "study_plan.overridden-setting.json": "overrides fixed",
    "study_plan.unversioned-reference.json": "invalid reference",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def example(kind: str) -> Any:
    return load(SCHEMAS / "examples" / f"{FILES.get(kind, kind)}.json")


def validator(kind: str) -> Draft202012Validator:
    return Draft202012Validator(load(SCHEMAS / "v1" / f"{kind}.schema.json"))


def accepted_by_python(kind: str, data: object) -> bool:
    try:
        READERS[kind](data)
    except ValueError:
        return False
    return True


@pytest.mark.parametrize("path", sorted(SCHEMAS.glob("v1/*.json")), ids=lambda path: path.name)
def test_schema_is_valid(path: Path) -> None:
    Draft202012Validator.check_schema(load(path))


@pytest.mark.parametrize("kind", sorted(READERS))
def test_valid_example(kind: str) -> None:
    data = example(kind)
    validator(kind).validate(data)
    READERS[kind](data)


def test_export_is_current() -> None:
    """The files are written by `python scripts/export_schemas.py`."""
    files = {path.name: path.read_text(encoding="utf-8") for path in SCHEMAS.glob("v1/*")}
    assert files == {
        f"{name}.schema.json": json.dumps(schema, indent=2) + "\n"
        for name, schema in json_schemas().items()
    }


def test_bundle_consists_of_the_other_examples() -> None:
    bundle = example("bundle")
    lists = {
        "protocols": "protocol", "components": "component_spec", "studies": "study_plan",
        "runs": "run_spec", "predictions": "prediction", "evidence": "evidence",
        "scores": "score", "artifacts": "artifact", "reviews": "review",
    }  # fmt: skip
    for field, kind in lists.items():
        assert bundle[field] == [example(kind)]
    assert list(bundle["datasets"].values()) == [example("dataset_manifest")]
    assert list(bundle["splits"].values()) == [example("split_manifest")]


def test_bundle_uses_the_schemas_of_the_records() -> None:
    schemas = json_schemas()
    for name in READERS.keys() - {"bundle"}:
        own = {
            key: value for key, value in schemas[name].items() if key not in {"$schema", "$defs"}
        }
        assert schemas["bundle"]["$defs"][name] == own  # type: ignore[index]


def test_bundle_schema_and_python_accept_the_same_fields() -> None:
    """The records are compared on their own, so only the fields of the bundle change here."""
    schema = validator("bundle")
    data = example("bundle")
    for field in data:
        for value in (*VALUES, [data[field]], {"a@1": data[field]}):
            changed = {**data, field: value}
            try:
                Bundle.from_json(changed)
            except ValueError:
                accepted = False
            else:
                accepted = True
            assert schema.is_valid(changed) == accepted, (field, value)


@pytest.mark.parametrize("name", ["ndcg10@1", "recall@1", "f1.macro@2"])
def test_metric_names_may_contain_digits(name: str) -> None:
    data = {"run_id": "a", "metric": name, "n": 1, "estimate": 0.5, "status": "ok"}
    validator("metric_result").validate(data)
    assert accepted_by_python("score", {**example("score"), "metric_ref": name})


@pytest.mark.parametrize("name", ["ndcg10", "ndcg10@0", "NDCG@1", "_a@1", "a__b@1"])
def test_metric_pattern_equals_the_one_of_references(name: str) -> None:
    data = {"run_id": "a", "metric": name, "n": 1, "estimate": 0.5, "status": "ok"}
    assert not validator("metric_result").is_valid(data)
    assert not accepted_by_python("score", {**example("score"), "metric_ref": name})


def test_example_split_belongs_to_the_example_dataset() -> None:
    dataset = load(SCHEMAS / "examples/dataset_manifest.json")
    assert load(SCHEMAS / "examples/split_manifest.json")["dataset_digest"] == dataset["sha256"]


def test_every_invalid_example_has_an_expected_error() -> None:
    assert {path.name for path in (SCHEMAS / "invalid").iterdir()} == ERRORS.keys()


@pytest.mark.parametrize("name", sorted(ERRORS))
def test_invalid_example(name: str) -> None:
    kind = name.partition(".")[0]
    data = load(SCHEMAS / "invalid" / name)
    assert validator(kind).is_valid(data) == (name in ONLY_IN_PYTHON)
    with pytest.raises(ValueError, match=ERRORS[name]):
        READERS[kind](data)


VALUES: tuple[object, ...] = (
    None, True, 0, -1, 2**53, 1.5, "", " ", "a", "A", "a b", "a/b", "a@1", "a@0", "a" * 129,
    "a" * 128 + "@1", "a" * 129 + "@1", "0" * 64, "unknown", "Unknown", "NONE", "MIT",
    "LicenseRef-x", "public", "sensitive", "https://a.org", "https://u:p@a.org", "ftp://a.org",
    "file:///a", "doi:10.1000/a", "urn:a:b", "urn:ab:c", "https://a.org/" + "a" * 2048, "x\ny",
    "\u00e4", [], {}, ["a"], ["a", "a"], ["A"], [1], {"a": ["b"]}, {"a": []}, {"A": ["b"]},
    {"a": ["B"]}, [{"group": "z", "reason": "r"}], [{"group": "z", "reason": ""}],
    [{"group": "z", "reason": " r"}], [{"group": "z", "reason": "r" * 501}],
    [{"group": "z", "reason": "r\nr"}], [{"group": "z"}],
    "a.b:C", "a:b.C", "a.b", ":C", "1.0", "higher", "undefined", "disabled", {"a": 1}, {"a": True},
    {"a": "b"}, {"a": None}, {"a": "b@1"}, {"id": "a"}, {"id": "a", "b": 1}, {"id": "a", "b": "c"},
    {"id": "a", "b": "c@1"}, {"id": "a.b", "b": "c@1"}, {"id": "a", "B": "c@1"}, [1, 1], [1, 2],
    {"a": {"value": 1, "unit": "s"}}, {"a": {"value": -1, "unit": "s"}},
    {"ref": "a@1", "digest": "0" * 64}, {"ref": "a", "digest": "0" * 64}, {"ref": "a@1"},
    0.5, "ok", "abstain", "failed", "approved", "supports", "../a", "a/../b", "/a", "C:/a", "a/b.c",
    "2024-01-01T00:00:00Z", "2024-01-01T00:00:00", "2024-01-01", "DE", {"day": "2023-01-01"},
    {"day": "2023-01-01", "jurisdiction": "DE"}, {"day": "2023-01-01", "jurisdiction": "de"},
)  # fmt: skip


@pytest.mark.parametrize("kind", sorted(READERS.keys() - {"bundle"}))
def test_schema_and_python_accept_the_same_values(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replace every field with every value and compare both verdicts."""
    # The digest is checked separately, otherwise it would reject every changed split.
    monkeypatch.setattr(
        "bb_contracts.manifests.SplitManifest.digest",
        property(lambda self: AnyDigest()),
    )
    check_all_fields(kind, example(kind))


ANSWER = {"status": "ok", "value": "x", "confidence": 0.5, "reason_code": None}
VALUE = {"status": "ok", "n": 4, "estimate": 0.5, "reason_code": None}
BOUNDS = {"lower": 0.25, "upper": 0.75, "method": "wilson@1"}


@pytest.mark.parametrize(
    ("kind", "changes"),
    [("prediction", ANSWER), ("score", VALUE), ("score", {**VALUE, **BOUNDS})],
)
def test_successful_results_agree_as_well(kind: str, changes: dict[str, object]) -> None:
    """The example files show missing values, so the other branch is checked here."""
    data = {**example(kind), **changes}
    validator(kind).validate(data)
    assert accepted_by_python(kind, data)
    # Python alone compares the bounds, so values for one bound stay on its valid side.
    check_all_fields(kind, data, skip={"lower", "upper"} & changes.keys())


@pytest.mark.parametrize("status", ["undefined", "failed"])
def test_minimal_metric_result_keeps_the_two_states(status: str) -> None:
    data = {"run_id": "a", "metric": "recall@1", "n": 0, "estimate": None, "status": status}
    schema = validator("metric_result")
    schema.validate(data)
    assert not schema.is_valid({**data, "estimate": 0})
    assert not schema.is_valid({**data, "status": "ok"})


def check_all_fields(kind: str, data: Any, skip: Set[str] = frozenset()) -> None:
    schema = validator(kind)
    checked = 0
    for path in paths(data):
        if path[0] in skip:
            continue
        for value in VALUES:
            changed = replaced(data, path, value)
            assert schema.is_valid(changed) == accepted_by_python(kind, changed), (path, value)
            checked += 1
    assert checked >= (len(data) - len(skip)) * len(VALUES)


def paths(data: object, prefix: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Return the path of every field and every list item, at every depth."""
    items: Iterable[tuple[Any, object]] = ()
    if isinstance(data, dict):
        items = data.items()
    elif isinstance(data, list):
        items = enumerate(data)
    for key, value in items:
        yield (*prefix, key)
        yield from paths(value, (*prefix, key))


def replaced(data: Any, path: tuple[Any, ...], value: object) -> Any:
    changed = copy.deepcopy(data)
    target = changed
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return changed


class AnyDigest:
    """Compares as equal to every digest."""

    __hash__ = None  # type: ignore[assignment]

    def __eq__(self, other: object) -> bool:
        return True

    def __ne__(self, other: object) -> bool:
        return False
