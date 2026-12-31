"""Comparison of two scored runs on independent groups."""

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from hashlib import sha256
from math import fsum, sqrt
from pathlib import Path

from bb_contracts import (
    CaseId,
    Digest,
    Direction,
    GroupId,
    MetricSpec,
    MissingPolicy,
    Pin,
    Protocol,
    Reference,
    RunId,
    Score,
    ScoreStatus,
)

from bb_bench.isolation import Role, claim_process
from bb_bench.runs import RunRecord, replace_file
from bb_bench.scorer import (
    COVERAGE,
    GRADES_FILE,
    SCORES_FILE,
    CaseGrades,
    aggregate,
    known_aggregations,
)
from bb_bench.statistics import (
    Aggregation,
    Grade,
    McNemar,
    Weighting,
    bootstrap_interval,
    mcnemar,
    units_of,
    weighted_mean,
)

COMPARISON_FILE = "comparison.json"

_SCHEMA_VERSION = "1.0"
_ROUNDING = 1e-12
_COVERAGE = MetricSpec(
    COVERAGE.name,
    COVERAGE.version,
    "1",
    Direction.HIGHER,
    "All planned cases.",
    "mean",
    MissingPolicy.KEEP_IN_DENOMINATOR,
)
# A difference in one of these fields does not block, but it limits what the result can explain.
_CONTEXT = ("study_id", "components", "seed", "environment_ref", "config_digest")


class ComparisonBlockedError(ValueError):
    """Two runs do not fit together.

    Attributes:
        differences: Every reason, so that all of them can be shown at once.
    """

    def __init__(self, differences: Sequence[str]) -> None:
        super().__init__(f"the runs cannot be compared: {'; '.join(differences)}")
        self.differences = tuple(differences)


@dataclass(frozen=True, slots=True)
class Blocks:
    """Order of groups that depend on their neighbours in time.

    Attributes:
        order: Every group once, from the earliest to the latest.
        length: Number of neighbouring groups that are drawn together.
    """

    order: tuple[GroupId, ...]
    length: int


@dataclass(frozen=True, slots=True)
class Side:
    """One of the compared runs.

    Attributes:
        run_id: Run.
        grades_digest: Digest of its grades.
        estimate: Value of the metric with the weighting of the comparison.
        score: Value of the metric over all planned cases, as stored by the scorer.
        coverage: Share of the answered cases.
    """

    run_id: RunId
    grades_digest: Digest
    estimate: float
    score: float
    coverage: float

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "run_id": str(self.run_id),
            "grades_digest": str(self.grades_digest),
            "estimate": self.estimate,
            "score": self.score,
            "coverage": self.coverage,
        }


@dataclass(frozen=True, slots=True)
class Comparison:
    """Difference between two runs, candidate minus baseline.

    Attributes:
        metric: Definition of the metric with its unit and its direction.
        protocol_ref: Protocol of both runs.
        split_ref: Split of both runs.
        partition: Evaluated partition.
        baseline: Run that the candidate is compared with.
        candidate: Compared run.
        difference: Difference of the estimates in the unit of the metric.
        interval: Bounds of the 95 percent bootstrap interval, if there is one.
        reason_code: Reason for a missing interval, `too_few_groups` or `undefined_draws`.
        effect_size: Mean difference of the groups divided by its standard deviation. It is
            missing for an aggregation other than `mean`, for fewer than two groups and
            if all groups have the same difference.
        groups: Number of independent groups.
        cases: Number of planned cases.
        weighting: What counts equally in the estimates.
        block_length: Number of neighbouring groups that were drawn together.
        seed: Seed of the bootstrap.
        draws: Number of bootstrap samples.
        undefined_draws: Samples without a defined value. They count against the interval.
        mcnemar: Exact test, if every case is its own group and every result is 0 or 1.
        context: Fields of the runs that differ, for example `environment_ref`.
    """

    metric: MetricSpec
    protocol_ref: Pin
    split_ref: Pin
    partition: str
    baseline: Side
    candidate: Side
    difference: float
    interval: tuple[float, float] | None
    reason_code: str | None
    effect_size: float | None
    groups: int
    cases: int
    weighting: Weighting
    block_length: int
    seed: int
    draws: int
    undefined_draws: int
    mcnemar: McNemar | None
    context: tuple[str, ...]

    @property
    def better(self) -> str | None:
        """Name the better run, or None if the interval contains zero or is missing."""
        if self.interval is None or self.interval[0] <= 0 <= self.interval[1]:
            return None
        rises = self.interval[0] > 0
        return "candidate" if rises == (self.metric.direction is Direction.HIGHER) else "baseline"

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        lower, upper = self.interval or (None, None)
        test = self.mcnemar
        return {
            "schema_version": _SCHEMA_VERSION,
            "metric": self.metric.to_json(),
            "protocol_ref": self.protocol_ref.to_json(),
            "split_ref": self.split_ref.to_json(),
            "partition": self.partition,
            "baseline": self.baseline.to_json(),
            "candidate": self.candidate.to_json(),
            "difference": self.difference,
            "lower": lower,
            "upper": upper,
            "reason_code": self.reason_code,
            "effect_size": self.effect_size,
            "better": self.better,
            "groups": self.groups,
            "cases": self.cases,
            "weighting": self.weighting.value,
            "block_length": self.block_length,
            "seed": self.seed,
            "draws": self.draws,
            "undefined_draws": self.undefined_draws,
            "mcnemar": None
            if test is None
            else {
                "baseline_only": test.baseline_only,
                "candidate_only": test.candidate_only,
                "p_value": test.p_value,
            },
            "context": list(self.context),
        }

    def write(self, folder: Path) -> None:
        """Store the result as `comparison.json` in an existing folder.

        Raises:
            FileExistsError: If the folder already contains a comparison.
        """
        path = folder / COMPARISON_FILE
        if path.exists():
            raise FileExistsError(f"{path} already exists")
        replace_file(path, f"{json.dumps(self.to_json(), indent=2, allow_nan=False)}\n".encode())


@dataclass(frozen=True, slots=True)
class _Scored:
    """Content of the folder of a scored run."""

    record: RunRecord
    digest: Digest
    cases: Mapping[CaseId, CaseGrades]
    scores: Mapping[Reference, Score]


def compare(  # noqa: PLR0913 - the options are keyword-only
    baseline: Path,
    candidate: Path,
    *,
    protocol: Protocol,
    metric: Reference,
    weighting: Weighting | None = None,
    blocks: Blocks | None = None,
    aggregations: Mapping[str, Aggregation] | None = None,
    seed: int = 0,
    draws: int = 2000,
) -> Comparison:
    """Compare two scored runs on the same cases and resample whole groups.

    Both runs use the same drawn groups. With few groups the interval is unreliable, so the
    number of groups belongs in every report.

    Args:
        baseline: Folder of the baseline run.
        candidate: Folder of the candidate run.
        protocol: Protocol of both runs.
        metric: Metric of the protocol, or `coverage@1`.
        weighting: Whether every group or every case counts equally. A mean weights the groups
            by default. Every other aggregation is computed from all drawn cases and only
            permits `Weighting.CASES`.
        blocks: Order of the groups if they depend on their neighbours in time.
        aggregations: Rules for aggregations other than `mean` and `pr-auc`. They have to be
            the ones that scored the runs.
        seed: Seed of the bootstrap.
        draws: Number of bootstrap samples.

    Raises:
        RuntimeError: If this process has already loaded or executed a strategy.
        ComparisonBlockedError: If the runs differ in protocol, split, partition, cases or
            groups.
        ValueError: If a run is not scored, its files were changed, the metric has no value in
            one of the runs, or an option is out of range.
        OSError: If a file cannot be read.
    """
    claim_process(Role.SCORER)
    rules = known_aggregations(aggregations)
    spec = _metric(protocol, metric)
    if spec.aggregation not in rules:
        raise ValueError(f"{metric} needs the aggregation {spec.aggregation!r}")
    rule, additive = rules[spec.aggregation], spec.aggregation == "mean"
    weighting = Weighting(weighting or (Weighting.GROUPS if additive else Weighting.CASES))
    if not additive and weighting is Weighting.GROUPS:
        raise ValueError(f"the aggregation {spec.aggregation!r} has no value per group")

    first, second = _read(baseline), _read(candidate)
    _check_match(first, second, protocol)
    names = _ordered_groups(first.cases.values(), blocks)
    graded = [_grades(run, metric) for run in (first, second)]
    left, right = (
        _by_group(run, names, grades) for run, grades in zip((first, second), graded, strict=True)
    )
    scores = [
        _stored(run, spec, rule, grades)
        for run, grades in zip((first, second), graded, strict=True)
    ]

    if additive:
        units = [
            units_of([[value for (value,) in grades] for grades in side], weighting)
            for side in (left, right)
        ]
        estimates = [weighted_mean(side) for side in units]
        changes = [(b - a, size) for (a, size), (b, _) in zip(*units, strict=True)]
        difference = weighted_mean(changes)
    else:
        estimates = scores
        difference = scores[1] - scores[0]

    def statistic(drawn: Sequence[int]) -> float | None:
        if additive:
            return weighted_mean([changes[group] for group in drawn])
        values = [
            aggregate(rule, [grade for group in drawn for grade in side[group]])
            for side in (left, right)
        ]
        return None if values[0] is None or values[1] is None else values[1] - values[0]

    interval, undefined, reason = None, 0, "too_few_groups"
    if len(names) > 1:
        interval, undefined = bootstrap_interval(
            len(names),
            statistic,
            seed=seed,
            draws=draws,
            block_length=blocks.length if blocks else 1,
        )
        reason = "undefined_draws"
    return Comparison(
        metric=spec,
        protocol_ref=first.record.run.protocol_ref,
        split_ref=first.record.run.split_ref,
        partition=first.record.partition,
        baseline=_side(first, estimates[0], scores[0]),
        candidate=_side(second, estimates[1], scores[1]),
        difference=difference,
        interval=interval,
        reason_code=reason if interval is None else None,
        effect_size=_effect_size(left, right) if additive else None,
        groups=len(names),
        cases=len(first.cases),
        weighting=weighting,
        block_length=blocks.length if blocks else 1,
        seed=seed,
        draws=draws,
        undefined_draws=undefined,
        mcnemar=_test(left, right) if additive and blocks is None else None,
        context=tuple(
            name
            for name in _CONTEXT
            if getattr(first.record.run, name) != getattr(second.record.run, name)
        ),
    )


def _metric(protocol: Protocol, reference: Reference) -> MetricSpec:
    if reference == COVERAGE:
        return _COVERAGE
    for metric in protocol.metric_specs:
        if metric.ref == reference:
            return metric
    raise ValueError(f"the protocol does not contain the metric {reference}")


def _read(folder: Path) -> _Scored:
    record = RunRecord.read(folder)
    run_id = record.run.id
    if folder.resolve().name != run_id.value:
        raise ValueError(f"the folder belongs to another run than {run_id}")
    if record.grades_digest is None:
        raise ValueError(f"{run_id} is {record.state} and has no scores")
    content = (folder / GRADES_FILE).read_bytes()
    if Digest(sha256(content).hexdigest()) != record.grades_digest:
        raise ValueError(f"the grades of {run_id} were changed")
    cases = [CaseGrades.from_json(json.loads(line)) for line in content.splitlines()]
    lines = (folder / SCORES_FILE).read_bytes().splitlines()
    scores = [Score.from_json(json.loads(line)) for line in lines]
    return _Scored(
        record,
        record.grades_digest,
        {case.case: case for case in cases},
        {score.metric_ref: score for score in scores if score.stratum is None},
    )


def _check_match(first: _Scored, second: _Scored, protocol: Protocol) -> None:
    """Collect every difference that makes the values incomparable."""
    runs = first.record.run, second.record.run
    differences = []
    if runs[0].id == runs[1].id:
        differences.append("both folders contain the same run")
    for name in ("protocol_ref", "split_ref"):
        if getattr(runs[0], name) != getattr(runs[1], name):
            differences.append(f"the {name} differs")
    if first.record.partition != second.record.partition:
        differences.append("the partition differs")
    if unpaired := first.cases.keys() ^ second.cases.keys():
        example = min(case.value for case in unpaired)
        differences.append(f"{len(unpaired)} cases are unpaired, for example {example!r}")
    moved = [
        case.value
        for case in first.cases.keys() & second.cases.keys()
        if first.cases[case].group != second.cases[case].group
    ]
    if moved:
        differences.append(f"the group of {len(moved)} cases differs, for example {min(moved)!r}")
    if differences:
        raise ComparisonBlockedError(differences)
    if (protocol.ref, protocol.digest) != (runs[0].protocol_ref.ref, runs[0].protocol_ref.digest):
        raise ValueError("the protocol does not match the runs")


def _ordered_groups(cases: Iterable[CaseGrades], blocks: Blocks | None) -> list[GroupId]:
    names = sorted({case.group for case in cases}, key=lambda group: group.value)
    if blocks is None:
        return names
    if len(blocks.order) != len(names) or set(blocks.order) != set(names):
        raise ValueError("the order of the blocks has to contain every group once")
    return list(blocks.order)


def _grades(run: _Scored, metric: Reference) -> dict[CaseId, Grade]:
    grades = {}
    for name, case in run.cases.items():
        grade = (float(case.answered),) if metric == COVERAGE else case.grades.get(metric)
        if grade is None:
            raise ValueError(f"{metric} does not cover every case of {run.record.run.id}")
        grades[name] = grade
    return grades


def _by_group(
    run: _Scored, names: Sequence[GroupId], grades: Mapping[CaseId, Grade]
) -> list[list[Grade]]:
    groups: dict[GroupId, list[Grade]] = {name: [] for name in names}
    for name, case in run.cases.items():
        groups[case.group].append(grades[name])
    return [groups[name] for name in names]


def _stored(
    run: _Scored, metric: MetricSpec, rule: Aggregation, grades: Mapping[CaseId, Grade]
) -> float:
    """Return the stored value of the metric after repeating its computation."""
    stored = run.scores.get(metric.ref)
    if stored is None or stored.status is not ScoreStatus.OK or stored.estimate is None:
        raise ValueError(f"{metric.ref} is not defined for {run.record.run.id}")
    if aggregate(rule, list(grades.values())) != stored.estimate:
        raise ValueError(f"the grades of {run.record.run.id} do not lead to its scores")
    return stored.estimate


def _side(run: _Scored, estimate: float, score: float) -> Side:
    answered = sum(case.answered for case in run.cases.values())
    return Side(run.record.run.id, run.digest, estimate, score, answered / len(run.cases))


def _effect_size(left: Sequence[Sequence[Grade]], right: Sequence[Sequence[Grade]]) -> float | None:
    """Return Cohen's d of the paired differences between the means of the groups."""
    differences = [
        fsum(b - a for (a,), (b,) in zip(old, new, strict=True)) / len(old)
        for old, new in zip(left, right, strict=True)
    ]
    if len(differences) < 2:
        return None
    middle = fsum(differences) / len(differences)
    variance = fsum((value - middle) ** 2 for value in differences) / (len(differences) - 1)
    # Equal differences such as 0.3 - 0.1 and 0.4 - 0.2 only differ through rounding.
    if sqrt(variance) <= _ROUNDING * max(map(abs, differences)):
        return None
    return middle / sqrt(variance)


def _test(left: Sequence[Sequence[Grade]], right: Sequence[Sequence[Grade]]) -> McNemar | None:
    if any(len(grades) != 1 for grades in left):
        return None
    old, new = ([grades[0][0] for grades in side] for side in (left, right))
    return mcnemar(old, new) if {*old, *new} <= {0, 1} else None
