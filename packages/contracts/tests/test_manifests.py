import pickle
from typing import Any

import pytest
from bb_contracts import (
    DatasetManifest,
    Exclusion,
    GroupId,
    Partition,
    Sensitivity,
    SplitManifest,
    digest_of,
)

DATASET: dict[str, Any] = {
    "id": "fictional-sales",
    "revision": "2024-01",
    "sha256": "0" * 64,
    "source_uri": "https://example.org/sales?year=2024",
    "license_ref": "CC-BY-4.0",
    "allowed_uses": ["evaluation", "training"],
    "sensitivity": "public",
    "group_key": "case_family",
    "schema_rev": "sales-case@1",
}
CONTENT: dict[str, Any] = {
    "dataset_digest": "0" * 64,
    "method": "grouped-holdout@1",
    "seed": 17,
    "partitions": {"test": ["b", "c"], "train": ["a"]},
    "exclusions": [{"group": "d", "reason": "Label is disputed."}],
}


def split(**changes: object) -> dict[str, Any]:
    """Return the JSON form of a split whose digest matches its content."""
    content = {**CONTENT, **changes}
    return {"id": "families", **content, "digest": str(digest_of(content))}


def test_dataset_round_trip() -> None:
    manifest = DatasetManifest.from_json(DATASET)
    assert manifest.to_json() == DATASET
    assert manifest.sensitivity is Sensitivity.PUBLIC


def test_order_of_uses_does_not_matter() -> None:
    swapped = DatasetManifest.from_json({**DATASET, "allowed_uses": ["training", "evaluation"]})
    assert swapped == DatasetManifest.from_json(DATASET)
    assert swapped.to_json() == DATASET


@pytest.mark.parametrize(
    "uri",
    [
        "",
        "unknown",
        "data/sales.csv",
        "file:///data/sales.csv",
        "https://",
        "https:///sales",
        "https://example.org/a b",
        "https://example.org\n",
        None,
    ],
)
def test_rejects_unknown_origin(uri: object) -> None:
    with pytest.raises(ValueError):
        DatasetManifest.from_json({**DATASET, "source_uri": uri})


@pytest.mark.parametrize("uri", ["doi:10.1000/xyz-1", "urn:example:sales", "http://a.org:80/x"])
def test_accepts_other_origins(uri: str) -> None:
    assert DatasetManifest.from_json({**DATASET, "source_uri": uri}).source_uri == uri


def test_password_in_the_origin_is_rejected_and_not_repeated() -> None:
    with pytest.raises(ValueError, match="source_uri") as caught:
        DatasetManifest.from_json({**DATASET, "source_uri": "https://user:hunter2@example.org/"})
    assert "hunter2" not in str(caught.value)


@pytest.mark.parametrize("uses", [[], ["evaluation", "evaluation"], ["Any use"], "evaluation"])
def test_rejects_unclear_use(uses: object) -> None:
    with pytest.raises(ValueError, match="use"):
        DatasetManifest.from_json({**DATASET, "allowed_uses": uses})


@pytest.mark.parametrize("license_ref", ["", "NOASSERTION", "NONE", "unknown", "MIT OR X"])
def test_rejects_unclear_licence(license_ref: str) -> None:
    with pytest.raises(ValueError, match="license_ref"):
        DatasetManifest.from_json({**DATASET, "license_ref": license_ref})


@pytest.mark.parametrize("sensitivity", ["unknown", "", "Public", "synthetic", None])
def test_rejects_unknown_sensitivity(sensitivity: object) -> None:
    with pytest.raises(ValueError):
        DatasetManifest.from_json({**DATASET, "sensitivity": sensitivity})


def test_plain_text_is_no_data_class() -> None:
    fields = {
        name: getattr(DatasetManifest.from_json(DATASET), name)
        for name in DatasetManifest.__dataclass_fields__
    }
    with pytest.raises(ValueError, match="Sensitivity"):
        DatasetManifest(**{**fields, "sensitivity": "public"})


@pytest.mark.parametrize("name", sorted(DATASET))
def test_every_dataset_field_is_required(name: str) -> None:
    with pytest.raises(ValueError, match="exactly the fields"):
        DatasetManifest.from_json({key: value for key, value in DATASET.items() if key != name})


def test_split_round_trip() -> None:
    manifest = SplitManifest.from_json(split())
    assert manifest.to_json() == split()
    assert pickle.loads(pickle.dumps(manifest)) == manifest
    assert len({manifest, SplitManifest.from_json(split())}) == 1


def test_split_digest_ignores_name_and_order() -> None:
    first = SplitManifest.from_json(split())
    second = SplitManifest.from_json(
        {**first.to_json(), "id": "other", "partitions": {"train": ["a"], "test": ["c", "b"]}}
    )
    assert second.digest == first.digest
    assert SplitManifest.from_json(split(seed=18)).digest != first.digest


@pytest.mark.parametrize(
    "changes",
    [
        {"partitions": {"test": ["a", "b"], "train": ["a"]}},
        {"exclusions": [{"group": "a", "reason": "Left out."}]},
        {"exclusions": [{"group": "d", "reason": "One."}, {"group": "d", "reason": "Two."}]},
    ],
)
def test_rejects_group_overlap(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="more than once"):
        SplitManifest.from_json(split(**changes))


def test_rejects_group_overlap_without_json() -> None:
    valid = SplitManifest.from_json(split())
    groups = frozenset({GroupId("a")})
    with pytest.raises(ValueError, match="more than once"):
        SplitManifest(
            valid.id,
            valid.dataset_digest,
            valid.method,
            valid.seed,
            (Partition("train", groups), Partition("test", groups)),
        )
    with pytest.raises(ValueError, match="name appears twice"):
        SplitManifest(
            valid.id,
            valid.dataset_digest,
            valid.method,
            valid.seed,
            (Partition("test", groups), Partition("test", frozenset({GroupId("b")}))),
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"partitions": {}},
        {"partitions": {"test": []}},
        {"partitions": {"test": ["b", "b"]}},
        {"partitions": {"Test set": ["b"]}},
        {"partitions": {"test": ["Jane Doe"]}},
        {"partitions": ["b"]},
        {"exclusions": {}},
        {"exclusions": [{"group": "d", "reason": " "}]},
        {"exclusions": [{"group": "d"}]},
        {"seed": -1},
        {"seed": True},
        {"seed": 1.0},
        {"seed": 2**53},
        {"method": "grouped-holdout"},
    ],
)
def test_rejects_malformed_splits(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        SplitManifest.from_json(split(**changes))


def test_rejects_changed_split() -> None:
    changed = {**split(), "partitions": {"test": ["b"], "train": ["a", "c"]}}
    with pytest.raises(ValueError, match="digest does not match"):
        SplitManifest.from_json(changed)


def test_exclusion_needs_a_group_identifier() -> None:
    with pytest.raises(ValueError, match="GroupId"):
        Exclusion("d", "Left out.")  # type: ignore[arg-type]
