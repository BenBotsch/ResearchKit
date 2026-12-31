"""The files of a finished run can be published together with the data class of their dataset."""

import subprocess
import sys
from pathlib import Path

from bb_artifacts import ArtifactStore, NewArtifact
from bb_bench import RunRecord
from bb_contracts import ArtifactId

from examples.reference_experiment.lab import LAB

ROOT = Path(__file__).resolve().parent.parent
MEDIA_TYPES = {".json": "application/json", ".jsonl": "application/jsonl"}


def test_files_of_a_run_are_published(tmp_path: Path) -> None:
    study = ROOT / "examples/reference_experiment/study.json"
    lab = "examples.reference_experiment.lab:LAB"
    command = ["run", study, "--lab", lab, "--offline", "--runs", tmp_path / "runs"]
    # The runner gives its process a role until the end, so it needs a process of its own.
    subprocess.run(
        [sys.executable, "-m", "bb_bench.cli", *map(str, command)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        timeout=120,
    )
    folder = tmp_path / "runs/reference-experiment.temporal.s17.a1"
    record = RunRecord.read(folder)
    files = [
        NewArtifact(ArtifactId(path.name), MEDIA_TYPES[path.suffix], path, "keep-with-study")
        for path in folder.iterdir()
    ]
    datasets = list(LAB.catalogue.datasets.values())

    store = ArtifactStore(tmp_path / "artifacts")
    published = store.publish(record.run.id, files, inputs=datasets)

    assert store.publish(record.run.id, reversed(files), inputs=datasets) == published
    assert store.find(record.run.id) == published
    digests = {str(item.id): item.digest for item in published}
    assert digests["predictions.jsonl"] == record.predictions_digest
    assert {item.access_class for item in published} == {item.sensitivity for item in datasets}
