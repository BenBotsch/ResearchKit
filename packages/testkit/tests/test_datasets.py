"""The mini datasets are consistent, constructed and free to use."""

import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import pytest
from bb_bench import digest_files
from bb_contracts import Sensitivity
from bb_testkit import MiniDataset, grouped_questions, rare_events

pytestmark = pytest.mark.parametrize("create", [grouped_questions, rare_events])


def test_manifests_describe_the_file(create: Callable[[], MiniDataset], tmp_path: Path) -> None:
    data = create()
    path = data.write(tmp_path)
    assert digest_files(path) == data.dataset.sha256 == data.split.dataset_digest
    assert create() == data
    with pytest.raises(FileExistsError):
        data.write(tmp_path)


def test_groups_stay_in_one_partition(create: Callable[[], MiniDataset]) -> None:
    data = create()
    groups = {partition.name: partition.groups for partition in data.split.partitions}
    assert groups["train"].isdisjoint(groups["test"])
    assert {case.group for case in data.cases} == groups["test"]
    assert {example.case.group for example in data.training} == groups["train"]


def test_labels_stay_outside_the_cases(create: Callable[[], MiniDataset]) -> None:
    data = create()
    assert [(case.id, case.group) for case in data.cases] == [
        (label.case, label.group) for label in data.labels
    ]
    assert all("label" not in case.input_json for case in data.cases)
    records = json.loads(data.content)
    assert len(records) == len(data.cases) + len(data.training)


def test_data_is_declared_as_constructed(create: Callable[[], MiniDataset]) -> None:
    manifest = create().dataset
    assert manifest.sensitivity is Sensitivity.SYNTHETIC_REVIEWED
    assert manifest.source_uri.startswith("urn:example:")
    assert manifest.license_ref == "MIT"


def test_shape_fits_the_purpose(create: Callable[[], MiniDataset]) -> None:
    data = create()
    sizes = set(Counter(case.group for case in data.cases).values())
    if create is grouped_questions:
        assert sizes == {2}
    else:
        positive = sum(label.value is True for label in data.labels)
        assert sizes == {1}
        assert 0 < positive < len(data.labels) / 2
