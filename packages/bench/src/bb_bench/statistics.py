"""Interval of a proportion and paired comparison of two methods on the same groups."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite, sqrt
from random import Random

_Z95 = 1.959963984540054  # Two-sided 95 percent quantile of the standard normal distribution.
_MIN_DRAWS = 100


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
    if draws < _MIN_DRAWS:
        raise ValueError(f"at least {_MIN_DRAWS} draws are needed: {draws}")
    left, right = _by_case(baseline), _by_case(candidate)
    if left.keys() != right.keys():
        raise ValueError(f"unpaired cases: {sorted(left.keys() ^ right.keys())[:5]}")

    differences: dict[str, list[float]] = {}
    for case in sorted(left):
        if left[case].group != right[case].group:
            raise ValueError(f"the group of case {case!r} differs between the methods")
        difference = right[case].value - left[case].value
        differences.setdefault(left[case].group, []).append(difference)
    if len(differences) < 2:
        raise ValueError(f"at least two groups are needed: {len(differences)}")

    # Each group is a total with a weight, so that both weightings share one estimator.
    units = [(sum(differences[group]), len(differences[group])) for group in sorted(differences)]
    if weighting is Weighting.GROUPS:
        units = [(total / size, 1) for total, size in units]
    random = Random(seed)
    means = sorted(_mean(random.choices(units, k=len(units))) for _ in range(draws))
    tail = draws // 40
    return PairedDifference(
        difference=_mean(units),
        low=means[tail],
        high=means[-1 - tail],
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


def _mean(units: Sequence[tuple[float, int]]) -> float:
    return sum(total for total, _ in units) / sum(weight for _, weight in units)
