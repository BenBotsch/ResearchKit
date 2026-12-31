"""Small constructed datasets with their manifests.

All records are invented for tests and stand in this file. They say nothing about the quality
of a method.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from bb_bench import Case, Example, Label
from bb_contracts import (
    DatasetId,
    DatasetManifest,
    Partition,
    Reference,
    Sensitivity,
    SplitId,
    SplitManifest,
    canonical_json,
    digest_of,
)


@dataclass(frozen=True)
class MiniDataset:
    """Constructed dataset with a partition `train` and a partition `test`.

    Attributes:
        dataset: Manifest. Its digest belongs to the file that `write` creates.
        split: Split that keeps every group together.
        cases: Cases of the partition `test` without their labels.
        labels: Reference labels of the partition `test`.
        training: Labelled cases of the partition `train`.
        content: Content of the file as JSON.
    """

    dataset: DatasetManifest
    split: SplitManifest
    cases: tuple[Case, ...]
    labels: tuple[Label, ...]
    training: tuple[Example, ...]
    content: bytes

    def write(self, folder: Path) -> Path:
        """Write the records to a new file and return its path.

        Raises:
            FileExistsError: If the file exists already.
        """
        path = folder / _file_name(self.dataset.id)
        with path.open("xb") as file:
            file.write(self.content)
        return path


def grouped_questions() -> MiniDataset:
    """Return sums that are asked in two ways each.

    The two questions about one sum depend on each other and share a group. The input is
    `question`, and the label is a whole number.
    """
    sums = {"train": [(1, 1), (2, 5)], "test": [(2, 3), (4, 4), (7, 1)]}
    records = [
        {
            "id": f"sum-{left}-{right}-{form}",
            "group": f"sum-{left}-{right}",
            "partition": partition,
            "question": question.format(left, right),
            "label": left + right,
        }
        for partition, pairs in sums.items()
        for left, right in pairs
        for form, question in (("a", "What is {} plus {}?"), ("b", "Add {1} to {0}."))
    ]
    return _build("mini-grouped-questions", records, ("question",))


def rare_events() -> MiniDataset:
    """Return independent rows with few positive labels.

    The input is the number `signal`, and the label is a truth value. The signal does not
    separate the two classes, so no threshold is always right.
    """
    rows = {
        "train": [(0.1, False), (0.3, False), (0.2, False), (0.8, True), (0.6, False)],
        "test": [
            (0.2, False),
            (0.9, True),
            (0.4, False),
            (0.7, False),
            (0.1, False),
            (0.5, True),
            (0.3, False),
            (0.2, False),
        ],
    }
    records = [
        {
            "id": f"{partition}-{number}",
            "group": f"{partition}-{number}",
            "partition": partition,
            "signal": signal,
            "label": label,
        }
        for partition, values in rows.items()
        for number, (signal, label) in enumerate(values, start=1)
    ]
    return _build("mini-rare-events", records, ("signal",))


def _build(
    name: str, records: Sequence[Mapping[str, object]], inputs: Sequence[str]
) -> MiniDataset:
    content = canonical_json([dict(record) for record in records])
    dataset_id = DatasetId(name)
    # This is the digest that `digest_files` calculates for the written file.
    digest = digest_of({_file_name(dataset_id): sha256(content).hexdigest()})
    parts: dict[str, list[tuple[Case, object]]] = {"train": [], "test": []}
    for record in records:
        case = Case.from_record(dict(record), id_field="id", group_field="group", inputs=inputs)
        parts[str(record["partition"])].append((case, record["label"]))
    return MiniDataset(
        dataset=DatasetManifest(
            id=dataset_id,
            revision="1",
            sha256=digest,
            source_uri=f"urn:example:{name}",
            license_ref="MIT",
            allowed_uses=frozenset({"evaluation", "training"}),
            sensitivity=Sensitivity.SYNTHETIC_REVIEWED,
            group_key="group",
            schema_rev=Reference(name, 1),
        ),
        split=SplitManifest(
            id=SplitId(f"{name}-split"),
            dataset_digest=digest,
            method=Reference("constructed", 1),
            seed=0,
            partitions=tuple(
                Partition(part, frozenset(case.group for case, _ in items))
                for part, items in parts.items()
            ),
        ),
        cases=tuple(case for case, _ in parts["test"]),
        labels=tuple(Label(case.id, case.group, label) for case, label in parts["test"]),
        training=tuple(Example(case, label) for case, label in parts["train"]),
        content=content,
    )


def _file_name(dataset: DatasetId) -> str:
    return f"{dataset}.json"
