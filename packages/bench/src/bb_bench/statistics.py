"""Intervals, tests and paired comparison of two methods on the same groups."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import groupby
from math import fsum, isfinite, sqrt
from random import Random

_Z95 = 1.959963984540054  # Two-sided 95 percent quantile of the standard normal distribution.
_MIN_DRAWS = 100

type Grade = tuple[float, ...]
"""Numbers of one case, for example `(1.0,)` for a hit or a pair of confidence and truth."""

type Aggregation = Callable[[Sequence[Grade]], float | None]
"""Way from the grades of the cases to one value. None means that the value is not defined."""


def mean(grades: Sequence[Grade]) -> float | None:
    """Return the mean of grades that consist of one number.

    Raises:
        ValueError: If a grade does not consist of exactly one number.
    """
    if any(len(grade) != 1 for grade in grades):
        raise ValueError("a mean needs exactly one number per case")
    return fsum(value for (value,) in grades) / len(grades) if grades else None


def average_precision(grades: Sequence[Grade]) -> float | None:
    """Return the area under the precision-recall curve as average precision.

    Cases with the same confidence enter together, so their order has no influence.

    Args:
        grades: Pairs of a confidence and the truth, which is 1 for a positive case and
            0 otherwise.

    Returns:
        The area, or None without a positive case.

    Raises:
        ValueError: If a grade is no such pair.
    """
    if any(len(grade) != 2 or grade[1] not in {0, 1} for grade in grades):
        raise ValueError("a grade has to be a pair of a confidence and 0 or 1")
    positives = sum(grade[1] for grade in grades)
    if not positives:
        return None
    area = found = seen = 0.0
    ranked = sorted(grades, key=lambda grade: -grade[0])
    for _, tied in groupby(ranked, key=lambda grade: grade[0]):
        truths = [truth for _, truth in tied]
        found, seen = found + sum(truths), seen + len(truths)
        area += sum(truths) / positives * found / seen
    return area


@dataclass(frozen=True, slots=True)
class McNemar:
    """Exact two-sided McNemar test of two methods on independent cases.

    Attributes:
        baseline_only: Cases with the value 1 only in the baseline.
        candidate_only: Cases with the value 1 only in the candidate.
        p_value: Probability of a split at least as uneven if both methods are equal.
    """

    baseline_only: int
    candidate_only: int
    p_value: float


def mcnemar(baseline: Sequence[float], candidate: Sequence[float]) -> McNemar:
    """Compare two methods with a result of 0 or 1 per case.

    The cases have to be independent. For cases that share a source, the p-value is too small.

    Args:
        baseline: Results of the baseline.
        candidate: Results of the candidate for the same cases in the same order.

    Raises:
        ValueError: If there are no cases, their numbers differ or a result is not 0 or 1.
    """
    if not baseline or len(baseline) != len(candidate):
        raise ValueError("both methods need results for the same cases")
    if not {*baseline, *candidate} <= {0, 1}:
        raise ValueError("a result has to be 0 or 1")
    pairs = list(zip(baseline, candidate, strict=True))
    first, second = pairs.count((1, 0)), pairs.count((0, 1))
    total = first + second
    ways = term = 1
    for k in range(min(first, second)):
        term = term * (total - k) // (k + 1)
        ways += term
    return McNemar(first, second, min(1.0, 2 * ways / 2**total))


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Adjust the p-values of several confirmatory comparisons after Holm.

    An adjusted value below the level of significance rejects its hypothesis, and the
    probability of any false rejection stays below that level.

    Args:
        p_values: P-value of every planned comparison, including the ones without an effect.

    Raises:
        ValueError: If a value is not between 0 and 1.
    """
    if not all(0 <= value <= 1 for value in p_values.values()):
        raise ValueError("a p-value has to be between 0 and 1")
    adjusted, largest = dict(p_values), 0.0
    for rank, name in enumerate(sorted(p_values, key=lambda name: p_values[name])):
        largest = max(largest, min(1.0, (len(p_values) - rank) * p_values[name]))
        adjusted[name] = largest
    return adjusted


def bootstrap_interval(
    groups: int,
    statistic: Callable[[Sequence[int]], float | None],
    *,
    seed: int,
    draws: int,
    block_length: int = 1,
) -> tuple[tuple[float, float] | None, int]:
    """Return the 95 percent percentile interval of a statistic over drawn groups.

    A draw without a defined value counts as the worst value at both ends, because leaving it
    out would make the interval too narrow.

    Args:
        groups: Number of groups, at least two.
        statistic: Gets the positions of the drawn groups. A group can occur repeatedly.
        seed: Seed of the draws.
        draws: Number of draws, at least 100.
        block_length: Number of neighbouring groups that are drawn together. The last group
            is followed by the first one, so that every group is drawn equally often.

    Returns:
        The interval and the number of draws without a value. The interval is None if more
        draws than one tail have no value.

    Raises:
        ValueError: If an argument is out of range.
    """
    if groups < 2:
        raise ValueError(f"at least two groups are needed: {groups}")
    if draws < _MIN_DRAWS:
        raise ValueError(f"at least {_MIN_DRAWS} draws are needed: {draws}")
    if block_length != 1 and not 1 < block_length <= groups / 2:
        raise ValueError(f"a block of {block_length} does not fit twice into {groups} groups")
    random = Random(seed)
    values = []
    for _ in range(draws):
        starts = random.choices(range(groups), k=-(-groups // block_length))
        drawn = [(start + step) % groups for start in starts for step in range(block_length)]
        value = statistic(drawn[:groups])
        if value is not None:
            values.append(value)
    values.sort()
    undefined = draws - len(values)
    tail = draws // 40 - undefined
    return (None if tail < 0 else (values[tail], values[-1 - tail])), undefined


def wilson_interval(hits: int, cases: int, *, z: float = _Z95) -> tuple[float, float]:
    """Return the Wilson interval of the proportion of hits.

    The cases have to be independent. For cases that share a source, the interval is too narrow.

    Args:
        hits: Number of successful cases.
        cases: Number of all planned cases, including failed ones.
        z: Quantile of the standard normal distribution, 95 percent by default.

    Raises:
        ValueError: If there are no cases, the counts are impossible or the quantile is not
            a positive number.
    """
    if cases < 1 or not 0 <= hits <= cases:
        raise ValueError(f"impossible counts: {hits} hits in {cases} cases")
    if not (isfinite(z) and z > 0):
        raise ValueError(f"the quantile has to be a positive number: {z}")
    share, scale = hits / cases, 1 + z * z / cases
    middle = (share + z * z / (2 * cases)) / scale
    half = z * sqrt(share * (1 - share) / cases + z * z / (4 * cases * cases)) / scale
    # Rounding must not push a limit past the share when no case or every case is a hit.
    return max(0.0, min(share, middle - half)), min(1.0, max(share, middle + half))


@dataclass(frozen=True, slots=True)
class Score:
    """Score of one method on one case.

    Cases that are not independent share a group, for example all questions about one image.
    If all cases are independent, the group is the case itself.
    """

    case: str
    group: str
    value: float


class Weighting(StrEnum):
    """What counts equally in the mean difference."""

    GROUPS = "groups"
    CASES = "cases"


@dataclass(frozen=True, slots=True)
class PairedDifference:
    """Mean difference, candidate minus baseline, with its 95 percent bootstrap interval."""

    difference: float
    low: float
    high: float
    groups: int
    cases: int
    weighting: Weighting
    higher_is_better: bool

    @property
    def better(self) -> str | None:
        """Name the better method, or None if the interval contains zero."""
        if self.low <= 0 <= self.high:
            return None
        return "candidate" if (self.low > 0) == self.higher_is_better else "baseline"


def paired_difference(  # noqa: PLR0913 - the options are keyword-only
    baseline: Sequence[Score],
    candidate: Sequence[Score],
    *,
    higher_is_better: bool,
    weighting: Weighting = Weighting.GROUPS,
    seed: int = 0,
    draws: int = 2000,
) -> PairedDifference:
    """Compare two methods on the same cases and resample whole groups.

    The result does not depend on the order of the scores. With few groups the interval is
    unreliable, so the number of groups belongs in every report.

    Args:
        baseline: One score per case of the baseline.
        candidate: One score per case of the candidate.
        higher_is_better: False for costs such as latency or energy.
        weighting: Whether every group or every case counts equally.
        seed: Seed of the bootstrap.
        draws: Number of bootstrap samples.

    Raises:
        ValueError: If the cases or groups of both methods differ, a case occurs twice, a value
            is not finite, or there are fewer than two groups or 100 draws.
    """
    weighting = Weighting(weighting)
    left, right = _by_case(baseline), _by_case(candidate)
    if left.keys() != right.keys():
        raise ValueError(f"unpaired cases: {sorted(left.keys() ^ right.keys())[:5]}")

    differences: dict[str, list[float]] = {}
    for case in sorted(left):
        if left[case].group != right[case].group:
            raise ValueError(f"the group of case {case!r} differs between the methods")
        difference = right[case].value - left[case].value
        differences.setdefault(left[case].group, []).append(difference)
    units = units_of([differences[group] for group in sorted(differences)], weighting)
    interval, _ = bootstrap_interval(
        len(units),
        lambda drawn: weighted_mean([units[group] for group in drawn]),
        seed=seed,
        draws=draws,
    )
    assert interval is not None  # A mean is defined for every draw.
    return PairedDifference(
        difference=weighted_mean(units),
        low=interval[0],
        high=interval[1],
        groups=len(units),
        cases=len(left),
        weighting=weighting,
        higher_is_better=higher_is_better,
    )


def _by_case(scores: Sequence[Score]) -> dict[str, Score]:
    indexed = {score.case: score for score in scores}
    if len(indexed) != len(scores):
        raise ValueError("a case occurs more than once")
    for score in scores:
        if not isfinite(score.value):
            raise ValueError(f"the value of case {score.case!r} is not finite")
    return indexed


def units_of(groups: Sequence[Sequence[float]], weighting: Weighting) -> list[tuple[float, int]]:
    """Return a total and a weight per group, so that both weightings share one estimator."""
    if weighting is Weighting.GROUPS:
        return [(sum(values) / len(values), 1) for values in groups]
    return [(sum(values), len(values)) for values in groups]


def weighted_mean(units: Sequence[tuple[float, int]]) -> float:
    """Return the mean of the units from `units_of`."""
    return sum(total for total, _ in units) / sum(weight for _, weight in units)
