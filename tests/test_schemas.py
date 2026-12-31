"""The JSON schemas, the example files and the Python contracts must agree."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from bb_contracts import DatasetManifest, SplitManifest
from jsonschema import Draft202012Validator

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"
READERS: dict[str, Callable[[object], object]] = {
    "dataset_manifest": DatasetManifest.from_json,
    "split_manifest": SplitManifest.from_json,
}
# JSON Schema cannot compare the groups of two partitions or compute a digest.
ONLY_IN_PYTHON = {"split_manifest.changed-content.json", "split_manifest.group-overlap.json"}
ERRORS = {
    "dataset_manifest.missing-use.json": "names no permitted use",
    "dataset_manifest.unknown-origin.json": "source_uri",
    "dataset_manifest.unknown-sensitivity.json": "not a valid Sensitivity",
    "split_manifest.changed-content.json": "digest does not match",
    "split_manifest.group-overlap.json": "more than once",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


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
    data = load(SCHEMAS / "examples" / f"{kind}.json")
    validator(kind).validate(data)
    READERS[kind](data)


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
)  # fmt: skip


@pytest.mark.parametrize("kind", sorted(READERS))
def test_schema_and_python_accept_the_same_values(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replace every field with every value and compare both verdicts."""
    # The digest is checked separately, otherwise it would reject every changed split.
    monkeypatch.setattr(
        "bb_contracts.manifests.SplitManifest.digest",
        property(lambda self: AnyDigest()),
    )
    data = load(SCHEMAS / "examples" / f"{kind}.json")
    schema = validator(kind)
    for field in data:
        for value in VALUES:
            changed = {**data, field: value}
            assert schema.is_valid(changed) == accepted_by_python(kind, changed), (field, value)


class AnyDigest:
    """Compares as equal to every digest."""

    __hash__ = None  # type: ignore[assignment]

    def __eq__(self, other: object) -> bool:
        return True

    def __ne__(self, other: object) -> bool:
        return False
