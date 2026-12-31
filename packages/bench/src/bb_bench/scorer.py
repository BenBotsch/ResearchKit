"""Comparison of the final predictions of a run with the reference labels.

The scorer runs in its own process. It asks for the labels only after the predictions of the
run turned out to be final and unchanged.
"""

import json
import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from hashlib import sha256
from math import fsum, isfinite
from pathlib import Path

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

SCORES_FILE = "scores.jsonl"
COVERAGE = Reference("coverage", 1)
ANSWERED = "answered"

_LOG = logging.getLogger(__name__)
_MEAN = "mean"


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
        grade: Gets the answer and the label of a case and returns a finite number.
        missing: Number of an abstained or failed case, for example 0 for a hit rate and 1
            for an error rate. It is required if the metric keeps such cases in the
            denominator, and not allowed otherwise.
    """

    grade: Callable[[object, object], float]
    missing: float | None = None


def score(  # noqa: PLR0913
    folder: Path,
    labels: Callable[[], Iterable[Label]],
    *,
    protocol: Protocol,
    split: SplitManifest,
    graders: Mapping[Reference, Grader],
    predictions_digest: Digest | None = None,
    clock: Callable[[], Timestamp] = now,
) -> tuple[Score, ...]:
    """Score a run and store the result as `scores.jsonl` in its folder.

    The coverage comes first. Every metric of the protocol follows with two values, one for
    all planned cases and one for the stratum `answered`. A metric without a grader is stored
    as `undefined` with the reason `not_measured`.

    Args:
        folder: Folder of the run.
        labels: Reads the labels of the evaluated partition. It is called after all checks of
            the predictions, so that a refused run never reads them.
        protocol: Protocol of the run.
        split: Split of the run.
        graders: Rules for the metrics of the protocol.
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
    _check_graders(protocol, graders)
    record = RunRecord.read(folder)
    groups = _check_record(record, folder, protocol, split)
    predictions = _read_predictions(folder, record, predictions_digest)
    pairs = _pair(predictions, labels(), groups)

    scores = _scores(record.run.id, protocol, graders, pairs)
    content = b"".join(canonical_json(item.to_json()) + b"\n" for item in scores)
    # Scores without the state `scored` come from an interrupted attempt and are replaced.
    replace_file(folder / SCORES_FILE, content)
    record.advance(RunState.SCORED, clock()).write(folder)
    _LOG.info("%s was scored on %d cases", record.run.id, len(pairs))
    return scores


def _check_graders(protocol: Protocol, graders: Mapping[Reference, Grader]) -> None:
    metrics = {metric.ref: metric for metric in protocol.metric_specs}
    if COVERAGE in graders:
        raise ValueError(f"{COVERAGE} is computed by the scorer and needs no grader")
    unknown = sorted(str(reference) for reference in graders.keys() - metrics.keys())
    if unknown:
        raise ValueError(f"the protocol does not contain the metrics {unknown}")
    for reference, grader in graders.items():
        metric = metrics[reference]
        if metric.aggregation != _MEAN:
            raise ValueError(f"{reference} needs the aggregation {metric.aggregation!r}")
        keeps = metric.missing_policy is MissingPolicy.KEEP_IN_DENOMINATOR
        if keeps != (grader.missing is not None):
            raise ValueError(f"the number for missing cases of {reference} contradicts its policy")
        if grader.missing is not None:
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


def _read_predictions(
    folder: Path, record: RunRecord, expected: Digest | None
) -> dict[CaseId, Prediction]:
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


def _scores(
    run_id: RunId,
    protocol: Protocol,
    graders: Mapping[Reference, Grader],
    pairs: Sequence[tuple[Prediction, Label]],
) -> tuple[Score, ...]:
    answered = [pair for pair in pairs if pair[0].status is PredictionStatus.OK]
    share = len(answered) / len(pairs)
    scores = [Score(run_id, COVERAGE, None, ScoreStatus.OK, len(pairs), share)]
    for metric in protocol.metric_specs:
        if metric.ref == COVERAGE:
            continue
        grader = graders.get(metric.ref)
        if grader is None:
            scores += [
                _undefined(run_id, metric, stratum, len(cases), "not_measured")
                for stratum, cases in ((None, pairs), (ANSWERED, answered))
            ]
            continue
        values = [_grade(metric, grader, *pair) for pair in answered]
        missing = len(pairs) - len(answered)
        if missing and grader.missing is None:
            scores.append(_undefined(run_id, metric, None, len(pairs), "missing_case"))
        else:
            all_values = values + [grader.missing or 0.0] * missing
            scores.append(_mean(run_id, metric, None, all_values))
        if values:
            scores.append(_mean(run_id, metric, ANSWERED, values))
        else:
            scores.append(_undefined(run_id, metric, ANSWERED, 0, "no_answered_case"))
    return tuple(scores)


def _grade(metric: MetricSpec, grader: Grader, prediction: Prediction, label: Label) -> float:
    try:
        return _finite(grader.grade(prediction.value, label.value))
    except Exception as error:
        # An error of the rule is no result of the strategy, so the run stays unscored.
        raise ValueError(f"{metric.ref} could not grade the case {label.case}") from error


def _finite(value: object) -> float:
    if not isinstance(value, int | float) or not isfinite(value):
        raise ValueError("a grade has to be a finite number")
    return float(value)


def _mean(run_id: RunId, metric: MetricSpec, stratum: str | None, values: list[float]) -> Score:
    estimate = fsum(values) / len(values)
    return Score(run_id, metric.ref, stratum, ScoreStatus.OK, len(values), estimate)


def _undefined(
    run_id: RunId, metric: MetricSpec, stratum: str | None, n: int, reason: str
) -> Score:
    return Score(run_id, metric.ref, stratum, ScoreStatus.UNDEFINED, n, reason_code=reason)
