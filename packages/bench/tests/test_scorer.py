"""Labels are read in a separate process and only for final, unchanged predictions."""

import json
import os
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from bb_bench import (
    COVERAGE,
    Abstention,
    Answer,
    Case,
    Grader,
    Label,
    RunRecord,
    RunState,
    execute,
    isolation,
    load_strategies,
    score,
)
from bb_contracts import (
    CaseId,
    Catalogue,
    Digest,
    Direction,
    Environment,
    GroupId,
    MetricSpec,
    MissingPolicy,
    Protocol,
    Reference,
    Score,
    Timestamp,
    import_bundle,
    resolve,
)

BUNDLE = import_bundle(
    (Path(__file__).resolve().parents[3] / "schemas/examples/bundle.json").read_text("utf-8")
)
PROTOCOL = BUNDLE.protocols[0]
SPLIT = dict(BUNDLE.splits)[Reference("paired-families", 1)]
ENVIRONMENT = Environment(Reference("test", 1), Digest("a" * 64), (("python", "3.12.0"),))
START = Timestamp.from_json("2026-12-31T10:00:00Z")
ACCURACY = Reference("applicable_version_accuracy", 1)
LABELS = [
    Label(CaseId("b1"), GroupId("family-b"), "old"),
    Label(CaseId("b2"), GroupId("family-b"), "new"),
    Label(CaseId("c1"), GroupId("family-c"), "new"),
    Label(CaseId("c2"), GroupId("family-c"), "new"),
]
HIT = Grader(lambda answer, label: answer == label, missing=0)


def answers(data: Any) -> Answer | Abstention:
    """One hit, one wrong answer, one abstention and one failure."""
    if data == "b1":
        return Answer("old")
    if data == "b2":
        return Answer("old")
    if data == "c1":
        return Abstention("no_source")
    raise ValueError


class Fixed:
    def __init__(self, answer: Callable[[Any], Any]) -> None:
        self.answer = answer

    def predict(self, data: object, *, seed: int) -> Any:
        return self.answer(data)


@pytest.fixture(autouse=True)
def role(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let each test start like a new process."""
    monkeypatch.setattr(isolation._guard, "role", None)


def run(
    root: Path,
    answer: Callable[[Any], Any] = answers,
    *,
    protocol: Protocol = PROTOCOL,
    labels: Iterable[Label] = LABELS,
    **options: Any,
) -> Path:
    """Execute a run and forget the role of the process, as if it had ended."""
    catalogue = Catalogue(
        protocols=[protocol],
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    )
    primary = protocol.metric_specs[-1]
    plan = replace(BUNDLE.studies[0], primary=primary.ref, failure_policy=primary.missing_policy)
    study = resolve(plan, catalogue, ENVIRONMENT, use="evaluation")
    planned = study.runs[0]
    execute(
        RunRecord.draft(planned, "test", START),
        lambda: Fixed(answer),
        [Case(label.case, label.group, json.dumps(label.case.value)) for label in labels],
        configuration=dict(study.configurations)[planned.config_digest],
        split=SPLIT,
        environment=ENVIRONMENT,
        root=root,
        clock=lambda: START,
        **options,
    )
    isolation._guard.role = None
    return root / planned.id.value


def scored(folder: Path, labels: Iterable[Label] = LABELS, **changes: Any) -> tuple[Score, ...]:
    options = {
        "protocol": PROTOCOL,
        "split": SPLIT,
        "graders": {ACCURACY: HIT},
        "clock": lambda: START,
    }
    return score(folder, lambda: labels, **{**options, **changes})


def refused(folder: Path, message: str, **changes: Any) -> None:
    """Expect an error that leaves the folder as it was and never asks for the labels."""
    before = {path.name: path.read_bytes() for path in folder.iterdir()}

    def labels() -> Iterable[Label]:
        raise AssertionError("the labels were read")

    options = {"protocol": PROTOCOL, "split": SPLIT, "graders": {ACCURACY: HIT}}
    with pytest.raises(ValueError, match=message):
        score(folder, labels, **{**options, **changes})
    assert {path.name: path.read_bytes() for path in folder.iterdir()} == before


def summary(scores: Iterable[Score]) -> list[tuple[object, ...]]:
    return [
        (str(item.metric_ref), item.stratum, item.n, item.estimate, item.reason_code)
        for item in scores
    ]


def test_quality_is_reported_next_to_coverage(tmp_path: Path) -> None:
    folder = run(tmp_path)
    scores = scored(folder)
    assert summary(scores) == [
        ("coverage@1", None, 4, 0.5, None),
        ("applicable_version_accuracy@1", None, 4, 0.25, None),
        ("applicable_version_accuracy@1", "answered", 2, 0.5, None),
    ]
    lines = (folder / "scores.jsonl").read_bytes().splitlines()
    assert tuple(Score.from_json(json.loads(line)) for line in lines) == scores
    assert RunRecord.read(folder).state is RunState.SCORED
    assert not list(folder.glob("*.tmp"))


def test_no_answer_leaves_the_quality_among_answers_undefined(tmp_path: Path) -> None:
    scores = scored(run(tmp_path, lambda _: Abstention("no_source")))
    assert summary(scores) == [
        ("coverage@1", None, 4, 0.0, None),
        ("applicable_version_accuracy@1", None, 4, 0.0, None),
        ("applicable_version_accuracy@1", "answered", 0, None, "no_answered_case"),
    ]


def test_missing_case_counts_as_the_grader_says(tmp_path: Path) -> None:
    error = Grader(lambda answer, label: answer != label, missing=1)
    assert [item.estimate for item in scored(run(tmp_path), graders={ACCURACY: error})] == [
        0.5,
        0.75,
        0.5,
    ]


def metric(name: str, **changes: Any) -> MetricSpec:
    spec = MetricSpec(name, 1, "1", Direction.LOWER, "All cases.", "mean", MissingPolicy.UNDEFINED)
    return replace(spec, **changes)


def test_policy_undefined_and_metric_without_grader(tmp_path: Path) -> None:
    protocol = PROTOCOL.revise(
        metric_specs=(metric("coverage"), metric("error"), metric("latency"))
    )
    protocol = replace(protocol, version=1)
    folder = run(tmp_path, protocol=protocol)
    graders = {Reference("error", 1): Grader(lambda answer, label: answer != label)}
    assert summary(scored(folder, protocol=protocol, graders=graders)) == [
        ("coverage@1", None, 4, 0.5, None),
        ("error@1", None, 4, None, "missing_case"),
        ("error@1", "answered", 2, 0.5, None),
        ("latency@1", None, 4, None, "not_measured"),
        ("latency@1", "answered", 2, None, "not_measured"),
    ]

    isolation._guard.role = None
    complete = run(tmp_path / "complete", lambda _: Answer("new"), protocol=protocol)
    scores = scored(complete, protocol=protocol, graders=graders)
    assert [item.estimate for item in scores[1:3]] == [0.25, 0.25]


def test_result_does_not_depend_on_the_order_of_the_labels(tmp_path: Path) -> None:
    first, second = run(tmp_path / "a"), run(tmp_path / "b")
    scored(first)
    scored(second, reversed(LABELS))
    for name in ("scores.jsonl", "grades.jsonl"):
        assert (first / name).read_bytes() == (second / name).read_bytes()


@pytest.mark.parametrize(
    ("labels", "message"),
    [
        ([*LABELS, Label(CaseId("c3"), GroupId("family-c"), "new")], "1 cases without a pred"),
        (LABELS[:3], "1 cases without a label"),
        (LABELS[:2], "cover exactly"),
        ([*LABELS, Label(CaseId("a1"), GroupId("family-a"), "old")], "cover exactly"),
        ([*LABELS, LABELS[0]], "two labels"),
        ([], "cover exactly"),
    ],
)
def test_incomplete_predictions_refused(tmp_path: Path, labels: list[Label], message: str) -> None:
    folder = run(tmp_path)
    with pytest.raises(ValueError, match=message):
        scored(folder, labels)
    assert not (folder / "scores.jsonl").exists()
    assert RunRecord.read(folder).state is RunState.RUNNING


def test_changed_digest_refused(tmp_path: Path) -> None:
    folder = run(tmp_path)
    digest = RunRecord.read(folder).predictions_digest
    path = folder / "predictions.jsonl"
    path.write_bytes(path.read_bytes().replace(b'"old"', b'"new"'))
    refused(folder, "were changed")

    store_digest(folder)
    refused(folder, "were changed", predictions_digest=digest)
    assert scored(folder)


def store_digest(folder: Path) -> None:
    content = (folder / "predictions.jsonl").read_bytes()
    digest = Digest(sha256(content).hexdigest())
    replace(RunRecord.read(folder), predictions_digest=digest).write(folder)


def test_repeated_or_foreign_prediction_refused(tmp_path: Path) -> None:
    folder = run(tmp_path)
    path = folder / "predictions.jsonl"
    content = path.read_bytes()
    path.write_bytes(content + content.splitlines(keepends=True)[0])
    store_digest(folder)
    refused(folder, "two predictions")
    path.write_bytes(content.replace(b"s17.a1", b"s17.a2"))
    store_digest(folder)
    refused(folder, "another run")


def test_run_that_is_not_ready_refused(tmp_path: Path) -> None:
    folder = run(tmp_path)
    record = RunRecord.read(folder)
    replace(record, predictions_digest=None).write(folder)
    refused(folder, "not final")
    record.advance(RunState.FAILED, START, reason_code="crash").write(folder)
    refused(folder, "is failed")
    record.write(folder)
    scored(folder)
    refused(folder, "is scored")
    refused(folder.rename(tmp_path / "other"), "another run")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"protocol": PROTOCOL.revise(task="Other task.")}, "protocol does not match"),
        ({"protocol": replace(PROTOCOL, task="Other task.")}, "protocol does not match"),
        ({"split": replace(SPLIT, seed=18)}, "split does not match"),
        ({"graders": {Reference("other", 1): HIT}}, "does not contain"),
        ({"graders": {COVERAGE: HIT}}, "needs no grader"),
        ({"graders": {ACCURACY: replace(HIT, missing=None)}}, "contradicts its policy"),
        ({"graders": {ACCURACY: replace(HIT, missing=float("nan"))}}, "finite"),
    ],
)
def test_wrong_input_refused(tmp_path: Path, changes: dict[str, Any], message: str) -> None:
    refused(run(tmp_path), message, **changes)


def test_other_aggregation_refused(tmp_path: Path) -> None:
    protocol = replace(PROTOCOL, metric_specs=(metric("auc", aggregation="roc-auc"),))
    folder = run(tmp_path, protocol=protocol)
    graders = {Reference("auc", 1): Grader(HIT.grade)}
    refused(folder, "aggregation", protocol=protocol, graders=graders)
    for name in ("mean", "pr-auc"):
        rules = {name: lambda _: 0.5}
        refused(folder, "built in", protocol=protocol, graders=graders, aggregations=rules)


def confident(data: Any) -> Answer | Abstention:
    """Confidence that the answer is new. The case c2 has none."""
    return Abstention("no_source") if data == "c2" else Answer({"b1": 0.9, "b2": 0.8}.get(data, 0))


def test_area_is_computed_from_all_cases(tmp_path: Path) -> None:
    keep = MissingPolicy.KEEP_IN_DENOMINATOR
    protocol = replace(
        PROTOCOL,
        metric_specs=(
            metric("range", aggregation="range", missing_policy=keep),
            metric("auc", aggregation="pr-auc", missing_policy=keep),
        ),
    )

    def truth(label: object) -> float:
        return float(label == "new")

    pair = Grader(
        lambda answer, label: (answer, truth(label)), missing=lambda label: (0.0, truth(label))
    )
    options: dict[str, Any] = {
        "protocol": protocol,
        "graders": {Reference("auc", 1): pair, Reference("range", 1): pair},
        "aggregations": {"range": lambda grades: max(grades)[0] - min(grades)[0]},
    }
    scores = scored(run(tmp_path, confident, protocol=protocol), **options)
    # One of two cases is right at 0.8, and three of four are right at 0.
    assert [item.estimate for item in scores] == pytest.approx(
        [0.75, 1 / 3 * 1 / 2 + 2 / 3 * 3 / 4, 1 / 2 * 1 / 2 + 1 / 2 * 2 / 3, 0.9, 0.9]
    )

    isolation._guard.role = None
    folder = run(tmp_path / "none", confident, protocol=protocol)
    negative = Grader(lambda answer, _: (answer, 0.0), missing=lambda _: (0.0, 0.0))
    options["graders"] = {Reference("auc", 1): negative}
    assert summary(scored(folder, **options))[1:3] == [
        ("auc@1", None, 4, None, "undefined_aggregation"),
        ("auc@1", "answered", 3, None, "undefined_aggregation"),
    ]


def test_wrong_grade_for_the_aggregation_is_no_score(tmp_path: Path) -> None:
    folder = run(tmp_path)
    with pytest.raises(ValueError, match="could not be aggregated"):
        scored(folder, graders={ACCURACY: Grader(lambda *_: (0.0, 1.0), missing=0)})
    assert not (folder / "scores.jsonl").exists()


def test_grades_of_every_case_are_stored(tmp_path: Path) -> None:
    folder = run(tmp_path)
    scored(folder)
    content = (folder / "grades.jsonl").read_bytes()
    assert RunRecord.read(folder).grades_digest == Digest(sha256(content).hexdigest())
    assert [json.loads(line) for line in content.splitlines()] == [
        {"case_id": case, "group_id": group, "answered": answered, "grades": {str(ACCURACY): grade}}
        for case, group, answered, grade in (
            ("b1", "family-b", True, [1.0]),
            ("b2", "family-b", True, [0.0]),
            ("c1", "family-c", False, [0.0]),
            ("c2", "family-c", False, [0.0]),
        )
    ]


@pytest.mark.parametrize("grade", [lambda *_: 1 / 0, lambda *_: float("inf"), lambda *_: "1"])
def test_error_of_a_grader_is_no_score(tmp_path: Path, grade: Any) -> None:
    folder = run(tmp_path)
    with pytest.raises(ValueError, match="could not grade the case b1"):
        scored(folder, graders={ACCURACY: Grader(grade, missing=0)})
    assert not (folder / "scores.jsonl").exists()
    assert scored(folder)


def test_interrupted_scoring_can_be_repeated(tmp_path: Path) -> None:
    folder = run(tmp_path)
    (folder / "scores.jsonl").write_bytes(b"half a li")
    scored(folder)
    assert len((folder / "scores.jsonl").read_bytes().splitlines()) == 3


def test_label_is_not_shown() -> None:
    assert "new" not in repr(LABELS[1])


def test_one_process_has_one_role(tmp_path: Path) -> None:
    folder = run(tmp_path / "a")
    isolation.claim_process(isolation.Role.STRATEGY)
    with pytest.raises(RuntimeError, match="needs its own process"):
        scored(folder)
    isolation._guard.role = None
    scored(folder)
    with pytest.raises(RuntimeError, match="needs its own process"):
        run(tmp_path / "b")
    assert not (tmp_path / "b").exists()
    with pytest.raises(RuntimeError, match="needs its own process"):
        load_strategies([], [])


@contextmanager
def denied(path: Path) -> Iterator[None]:
    """Take the right to read a file from the current user."""
    if sys.platform == "win32":
        everyone = "*S-1-1-0"
        command = ["icacls", str(path)]
        subprocess.run([*command, "/deny", f"{everyone}:(RD)"], check=True, capture_output=True)
        try:
            yield
        finally:
            subprocess.run([*command, "/remove:d", everyone], check=True, capture_output=True)
    else:
        if os.geteuid() == 0:
            pytest.skip("root can read every file")
        path.chmod(0)
        yield
        path.chmod(0o600)


def test_run_needs_unreadable_labels(tmp_path: Path) -> None:
    labels = tmp_path / "labels.jsonl"
    labels.write_text("secret", encoding="utf-8")
    for path, error in (
        (labels, ValueError),
        (tmp_path, ValueError),
        (tmp_path / "missing", FileNotFoundError),
    ):
        with pytest.raises(error):
            run(tmp_path / "runs", unreadable=[path])
    assert not (tmp_path / "runs").exists()
    with denied(labels):
        folder = run(tmp_path / "runs", unreadable=[labels])
    assert scored(folder)


SCRIPT = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import test_scorer as lab
root = Path(sys.argv[3])
if sys.argv[2] == "run":
    lab.run(root)
    lab.isolation.claim_process(lab.isolation.Role.STRATEGY)
if sys.argv[2] != "run" or sys.argv[4:]:
    lab.scored(next(root.iterdir()))
"""


def test_scorer_runs_in_its_own_process(tmp_path: Path) -> None:
    def process(*arguments: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-c", SCRIPT, str(Path(__file__).parent), *arguments]
        return subprocess.run(command, capture_output=True, text=True, check=False)

    same = process("run", str(tmp_path / "same"), "score")
    assert "needs its own process" in same.stderr
    assert process("run", str(tmp_path / "own")).returncode == 0
    assert process("score", str(tmp_path / "own")).returncode == 0
    folder = next((tmp_path / "own").iterdir())
    assert RunRecord.read(folder).state is RunState.SCORED
