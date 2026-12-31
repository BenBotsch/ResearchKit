"""Comparison of the final predictions of a run with the reference labels.

The scorer runs in its own process. It asks for the labels only after the predictions of the
run turned out to be final and unchanged.
"""

import json
import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from hashlib import sha256
from math import isfinite
from pathlib import Path
from typing import Any, Self

from bb_contracts import (
    CaseId,
    Digest,
    GroupId,
    MetricSpec,
    MissingPolicy,
    Prediction,
    PredictionStatus,
    Protocol,
    Reference,
    RunId,
    Score,
    ScoreStatus,
    SplitManifest,
    Timestamp,
    canonical_json,
)

from bb_bench.isolation import Role, claim_process
from bb_bench.runner import PREDICTIONS_FILE, now
from bb_bench.runs import RunRecord, RunState, replace_file
from bb_bench.statistics import Aggregation, Grade, average_precision, mean

SCORES_FILE = "scores.jsonl"
GRADES_FILE = "grades.jsonl"
COVERAGE = Reference("coverage", 1)
ANSWERED = "answered"

_LOG = logging.getLogger(__name__)
_AGGREGATIONS: Mapping[str, Aggregation] = {"mean": mean, "pr-auc": average_precision}


@dataclass(frozen=True, slots=True)
class Label:
    """Reference answer of one case. The value never appears in a message."""

    case: CaseId
    group: GroupId
    value: object = field(repr=False)


@dataclass(frozen=True, slots=True)
class Grader:
    """Rule of a lab that turns one answer into a number.

    Attributes:
        grade: Gets the answer and the label of a case and returns a finite number. For an
            aggregation such as `pr-auc` it returns a tuple of finite numbers.
        missing: Number of an abstained or failed case, for example 0 for a hit rate and 1
            for an error rate, or a function that gets the label and returns the grade. It is
            required if the metric keeps such cases in the denominator, and not allowed
            otherwise.
    """

    grade: Callable[[object, object], float | Grade]
    missing: float | Callable[[object], float | Grade] | None = None


@dataclass(frozen=True, slots=True)
class CaseGrades:
    """Stored grades of one case.

    Attributes:
        case: Case.
        group: Group of the case.
        answered: Whether the strategy gave an answer.
        grades: Grade per measured metric. None means that the policy of the metric leaves a
            missing case undefined.
    """

    case: CaseId
    group: GroupId
    answered: bool
    grades: Mapping[Reference, Grade | None]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Self:
        """Read one line of `grades.jsonl`. The caller has checked the digest of the file."""
        return cls(
            CaseId(data["case_id"]),
            GroupId(data["group_id"]),
            data["answered"],
            {
                Reference.parse(name): None if grade is None else tuple(grade)
                for name, grade in data["grades"].items()
            },
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "case_id": self.case.value,
            "group_id": self.group.value,
            "answered": self.answered,
            "grades": {
                str(reference): None if grade is None else list(grade)
                for reference, grade in self.grades.items()
            },
        }


def score(  # noqa: PLR0913
    folder: Path,
    labels: Callable[[], Iterable[Label]],
    *,
    protocol: Protocol,
    split: SplitManifest,
    graders: Mapping[Reference, Grader],
    aggregations: Mapping[str, Aggregation] | None = None,
    predictions_digest: Digest | None = None,
    clock: Callable[[], Timestamp] = now,
) -> tuple[Score, ...]:
    """Score a run and store `scores.jsonl` and `grades.jsonl` in its folder.

    The coverage comes first. Every metric of the protocol follows with two values, one for
    all planned cases and one for the stratum `answered`. A metric without a grader is stored
    as `undefined` with the reason `not_measured`. The grades of the single cases are the
    input of `compare` and as confidential as the labels.

    Args:
        folder: Folder of the run.
        labels: Reads the labels of the evaluated partition. It is called after all checks of
            the predictions, so that a refused run never reads them.
        protocol: Protocol of the run.
        split: Split of the run.
        graders: Rules for the metrics of the protocol.
        aggregations: Rules for aggregations other than `mean` and `pr-auc`.
        predictions_digest: Digest that `execute` returned. It also detects a change of both
            the predictions and `run.json`.
        clock: Source of the time in the record.

    Returns:
        The stored scores.

    Raises:
        RuntimeError: If this process has already loaded or executed a strategy.
        ValueError: If the run is not ready, the predictions are changed or incomplete, or an
            input does not match the run. Nothing was written in this case.
        OSError: If a file cannot be read or written.
    """
    claim_process(Role.SCORER)
    rules = known_aggregations(aggregations)
    check_graders(protocol, graders, rules)
    record = RunRecord.read(folder)
    groups = _check_record(record, folder, protocol, split)
    predictions = read_predictions(folder, record, predictions_digest)
    pairs = _pair(predictions, labels(), groups)

    cases = _grade_cases(protocol, graders, pairs)
    scores = _scores(record.run.id, protocol, rules, cases)
    grades = b"".join(canonical_json(case.to_json()) + b"\n" for case in cases)
    content = b"".join(canonical_json(item.to_json()) + b"\n" for item in scores)
    # Files without the state `scored` come from an interrupted attempt and are replaced.
    replace_file(folder / GRADES_FILE, grades)
    replace_file(folder / SCORES_FILE, content)
    digest = Digest(sha256(grades).hexdigest())
    record.advance(RunState.SCORED, clock(), grades_digest=digest).write(folder)
    _LOG.info("%s was scored on %d cases", record.run.id, len(pairs))
    return scores


def known_aggregations(added: Mapping[str, Aggregation] | None) -> dict[str, Aggregation]:
    """Return the built-in aggregations together with the ones of a lab.

    Raises:
        ValueError: If a built-in aggregation would be replaced.
    """
    added = added or {}
    if repeated := sorted(_AGGREGATIONS.keys() & added.keys()):
        raise ValueError(f"the aggregations {repeated} are built in and cannot be replaced")
    return {**_AGGREGATIONS, **added}


def aggregate(rule: Aggregation, grades: Sequence[Grade]) -> float | None:
    """Apply an aggregation and check that its result is a finite number or None."""
    value = rule(grades)
    return None if value is None else _finite(value)


def check_graders(
    protocol: Protocol,
    graders: Mapping[Reference, Grader],
    aggregations: Mapping[str, Aggregation],
) -> None:
    """Compare the graders with the metrics of the protocol.

    Raises:
        ValueError: If a grader has no metric or contradicts its definition.
    """
    metrics = {metric.ref: metric for metric in protocol.metric_specs}
    if COVERAGE in graders:
        raise ValueError(f"{COVERAGE} is computed by the scorer and needs no grader")
    unknown = sorted(str(reference) for reference in graders.keys() - metrics.keys())
    if unknown:
        raise ValueError(f"the protocol does not contain the metrics {unknown}")
    for reference, grader in graders.items():
        metric = metrics[reference]
        if metric.aggregation not in aggregations:
            raise ValueError(f"{reference} needs the aggregation {metric.aggregation!r}")
        keeps = metric.missing_policy is MissingPolicy.KEEP_IN_DENOMINATOR
        if keeps != (grader.missing is not None):
            raise ValueError(f"the number for missing cases of {reference} contradicts its policy")
        if grader.missing is not None and not callable(grader.missing):
            _finite(grader.missing)


def _check_record(
    record: RunRecord, folder: Path, protocol: Protocol, split: SplitManifest
) -> frozenset[GroupId]:
    """Compare the inputs with the run and return the groups of its partition."""
    run = record.run
    if folder.resolve().name != run.id.value:
        raise ValueError(f"the folder belongs to another run than {run.id}")
    if record.state is not RunState.RUNNING:
        raise ValueError(f"{run.id} is {record.state} and cannot be scored")
    if (protocol.ref, protocol.digest) != (run.protocol_ref.ref, run.protocol_ref.digest):
        raise ValueError("the protocol does not match the run")
    if split.digest != run.split_ref.digest:
        raise ValueError("the split does not match the run")
    for partition in split.partitions:
        if partition.name == record.partition:
            return partition.groups
    raise ValueError(f"the split has no partition {record.partition!r}")


def read_predictions(
    folder: Path, record: RunRecord, expected: Digest | None = None
) -> dict[CaseId, Prediction]:
    """Return the final predictions of a run by case.

    Raises:
        ValueError: If the predictions are missing, changed or belong to another run.
        OSError: If the file cannot be read.
    """
    if record.predictions_digest is None:
        raise ValueError(f"the predictions of {record.run.id} are not final")
    content = (folder / PREDICTIONS_FILE).read_bytes()
    actual = Digest(sha256(content).hexdigest())
    if actual != record.predictions_digest or expected not in {None, actual}:
        raise ValueError(f"the predictions of {record.run.id} were changed")
    predictions = [Prediction.from_json(json.loads(line)) for line in content.splitlines()]
    if any(prediction.run_id != record.run.id for prediction in predictions):
        raise ValueError("a prediction belongs to another run")
    by_case = {prediction.case_id: prediction for prediction in predictions}
    if len(by_case) != len(predictions):
        raise ValueError("a case has two predictions")
    return by_case


def read_scores(folder: Path) -> list[Score]:
    """Return the stored scores of a run.

    Raises:
        ValueError: If a line is malformed.
        OSError: If the file cannot be read.
    """
    lines = (folder / SCORES_FILE).read_bytes().splitlines()
    return [Score.from_json(json.loads(line)) for line in lines]


def _pair(
    predictions: Mapping[CaseId, Prediction], labels: Iterable[Label], groups: frozenset[GroupId]
) -> list[tuple[Prediction, Label]]:
    """Connect every expected case with its prediction. The labels define the expected cases."""
    expected = list(labels)
    cases = {label.case for label in expected}
    if len(cases) != len(expected):
        raise ValueError("a case has two labels")
    if {label.group for label in expected} != groups:
        raise ValueError("the labels do not cover exactly the partition")
    for text, difference in (
        ("without a prediction", cases - predictions.keys()),
        ("without a label", predictions.keys() - cases),
    ):
        if difference:
            example = min(case.value for case in difference)
            raise ValueError(f"{len(difference)} cases {text}, for example {example!r}")
    return [(predictions[label.case], label) for label in expected]


def _grade_cases(
    protocol: Protocol,
    graders: Mapping[Reference, Grader],
    pairs: Sequence[tuple[Prediction, Label]],
) -> list[CaseGrades]:
    """Grade every case. The order follows the names of the cases."""
    metrics = [metric for metric in protocol.metric_specs if metric.ref in graders]
    return [
        CaseGrades(
            label.case,
            label.group,
            prediction.status is PredictionStatus.OK,
            {
                metric.ref: _grade(metric, graders[metric.ref], prediction, label)
                for metric in metrics
            },
        )
        for prediction, label in sorted(pairs, key=lambda pair: pair[1].case.value)
    ]


def _scores(
    run_id: RunId,
    protocol: Protocol,
    aggregations: Mapping[str, Aggregation],
    cases: Sequence[CaseGrades],
) -> tuple[Score, ...]:
    answered = [case for case in cases if case.answered]
    share = len(answered) / len(cases)
    scores = [Score(run_id, COVERAGE, None, ScoreStatus.OK, len(cases), share)]
    for metric in protocol.metric_specs:
        if metric.ref == COVERAGE:
            continue
        for stratum, chosen in ((None, cases), (ANSWERED, answered)):
            if not all(metric.ref in case.grades for case in cases):
                value, reason = None, "not_measured"
            elif not chosen:
                value, reason = None, "no_answered_case"
            else:
                grades = [case.grades[metric.ref] for case in chosen]
                present = [grade for grade in grades if grade is not None]
                if len(present) < len(grades):
                    value, reason = None, "missing_case"
                else:
                    value = _aggregate(metric, aggregations, present)
                    reason = "undefined_aggregation"
            status = ScoreStatus.UNDEFINED if value is None else ScoreStatus.OK
            scores.append(
                Score(
                    run_id,
                    metric.ref,
                    stratum,
                    status,
                    len(chosen),
                    value,
                    reason_code=reason if value is None else None,
                )
            )
    return tuple(scores)


def _aggregate(
    metric: MetricSpec, aggregations: Mapping[str, Aggregation], grades: Sequence[Grade]
) -> float | None:
    try:
        return aggregate(aggregations[metric.aggregation], grades)
    except Exception as error:
        raise ValueError(f"{metric.ref} could not be aggregated") from error


def _grade(
    metric: MetricSpec, grader: Grader, prediction: Prediction, label: Label
) -> Grade | None:
    try:
        if prediction.status is PredictionStatus.OK:
            grade = grader.grade(prediction.value, label.value)
        elif grader.missing is None:
            return None
        else:
            missing = grader.missing
            grade = missing(label.value) if callable(missing) else missing
        numbers = grade if isinstance(grade, tuple) else (grade,)
        return tuple(_finite(number) for number in numbers)
    except Exception as error:
        # An error of the rule is no result of the strategy, so the run stays unscored.
        raise ValueError(f"{metric.ref} could not grade the case {label.case}") from error


def _finite(value: object) -> float:
    if not isinstance(value, int | float) or not isfinite(value):
        raise ValueError("a grade has to be a finite number")
    return float(value)
