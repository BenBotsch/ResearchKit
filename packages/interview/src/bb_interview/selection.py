"""Ranking of the questions that the policy of a lab permits.

The ranking starts after `next_step`. It cannot add a question, and it never compares a
mandatory question with another one.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from bb_contracts import GroupId, Reference, SplitManifest

from bb_interview.log import _name
from bb_interview.policy import Ask, Question

_TRAINING = "train"
_DIGITS = 9  # Smaller differences come from floating point arithmetic and count as equal.


@dataclass(frozen=True, slots=True)
class TrainingCases:
    """Training cases that a forecast was estimated from.

    Attributes:
        split: Split that assigns the groups.
        groups: Groups of the cases that were used. All of them belong to the partition `train`.
    """

    split: SplitManifest
    groups: frozenset[GroupId]

    def __post_init__(self) -> None:
        if not isinstance(self.split, SplitManifest):
            raise ValueError("split is not a SplitManifest")
        if not isinstance(self.groups, frozenset) or not self.groups:
            raise ValueError("a forecast needs the groups of its training cases")
        training = {
            group
            for partition in self.split.partitions
            if partition.name == _TRAINING
            for group in partition.groups
        }
        if not self.groups <= training:
            raise ValueError(f"{len(self.groups - training)} groups are not training cases")


@dataclass(frozen=True, slots=True)
class Simulator:
    """Documented simulator that a forecast was taken from."""

    ref: Reference

    def __post_init__(self) -> None:
        if not isinstance(self.ref, Reference):
            raise ValueError("ref is not a Reference")


@dataclass(frozen=True, slots=True)
class Forecast:
    """Joint distribution of the answer and the target for the existing evidence.

    Attributes:
        origin: Where the numbers come from.
        targets: Possible values of the target, at least two.
        table: One row per possible answer with one number per target. The numbers are counts or
            probabilities and do not have to add up to 1. Answers such as `unknown` need a row
            as well.
    """

    origin: TrainingCases | Simulator
    targets: tuple[str, ...]
    table: tuple[tuple[float, ...], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.origin, TrainingCases | Simulator):
            raise ValueError("a forecast comes from training cases or a documented simulator")
        if not isinstance(self.targets, tuple) or len(set(self.targets)) != len(self.targets):
            raise ValueError("targets is not a tuple of different names")
        if len(self.targets) < 2:
            raise ValueError("a forecast needs at least two targets")
        for target in self.targets:
            _name(target, "target")
        if not isinstance(self.table, tuple) or any(
            not isinstance(row, tuple) or len(row) != len(self.targets) for row in self.table
        ):
            raise ValueError("every answer needs one number per target")
        for row in self.table:
            for number in row:
                _number(number, "table")
        if not 0 < sum(map(sum, self.table)) < math.inf:
            raise ValueError("the table has no usable total")

    @property
    def distribution(self) -> tuple[float, ...]:
        """Probability of every target before the question is asked."""
        total = math.fsum(map(math.fsum, self.table))
        return tuple(math.fsum(column) / total for column in zip(*self.table, strict=True))

    @property
    def gain(self) -> float:
        """Expected information gain, divided by the entropy of equally likely targets.

        The divisor depends on the number of targets only. The value therefore stays comparable
        during an interview and lies between 0 and 1.
        """
        total = math.fsum(map(math.fsum, self.table))
        gain = _entropy(self.distribution) - math.fsum(
            math.fsum(row) / total * _entropy([number / math.fsum(row) for number in row])
            for row in self.table
            if any(row)
        )
        return min(1.0, max(0.0, gain / math.log2(len(self.targets))))


@dataclass(frozen=True, slots=True)
class Rating:
    """Properties of a question between 0 and 1, set by the lab."""

    relevance: float
    effort: float
    sensitivity: float

    def __post_init__(self) -> None:
        for name in ("relevance", "effort", "sensitivity"):
            _number(getattr(self, name), name, highest=1)


@dataclass(frozen=True, slots=True)
class Weights:
    """Weights of the utility, fixed by the study. Effort and sensitivity are subtracted."""

    gain: float
    relevance: float
    effort: float
    sensitivity: float

    def __post_init__(self) -> None:
        for name in ("gain", "relevance", "effort", "sensitivity"):
            _number(getattr(self, name), name)


@dataclass(frozen=True, slots=True)
class Preferences:
    """What a study fixes about the order before the first interview.

    Attributes:
        priority: Priority list of the lab. It contains every question that can be permitted
            and also decides between equal utilities.
        ratings: Properties of the questions. They are needed only for the utility.
        weights: Weights of the utility.
    """

    priority: tuple[Reference, ...]
    ratings: Mapping[Reference, Rating]
    weights: Weights

    def __post_init__(self) -> None:
        if len(set(self.priority)) != len(self.priority):
            raise ValueError("the priority list contains a question twice")


class Basis(StrEnum):
    """What decided about the order."""

    MANDATORY = "mandatory"
    UTILITY = "utility"
    PRIORITY = "priority"


@dataclass(frozen=True, slots=True)
class Ranked:
    """Question with the numbers behind its place, or `None` if they were not used."""

    question: Question
    gain: float | None = None
    utility: float | None = None


@dataclass(frozen=True, slots=True)
class Ranking:
    """Order of the permitted questions, best one first."""

    basis: Basis
    questions: tuple[Ranked, ...]


def utility(gain: float, rating: Rating, weights: Weights) -> float:
    """Combine the normalised information gain with the properties of a question."""
    _number(gain, "gain", highest=1)
    return math.fsum(
        (
            weights.gain * gain,
            weights.relevance * rating.relevance,
            -weights.effort * rating.effort,
            -weights.sensitivity * rating.sensitivity,
        )
    )


def rank(
    ask: Ask,
    *,
    group: GroupId,
    preferences: Preferences,
    forecasts: Mapping[Reference, Forecast],
) -> Ranking:
    """Order the permitted questions.

    A mandatory question is returned unchanged. The utility is used only if every permitted
    question has a forecast. Otherwise the priority list decides about all of them, because a
    question with a forecast cannot be compared with one without.

    Args:
        ask: Result of `next_step`.
        group: Group of the interviewed case. No forecast may have been estimated from it.
        preferences: Priority list, ratings and weights of the study.
        forecasts: Forecasts for the existing evidence. An empty mapping leads to the priority
            list.

    Raises:
        ValueError: If a question is missing in the priority list or in the ratings, if a
            forecast uses the interviewed case or if the forecasts do not fit together.
    """
    if ask.mandatory:
        return Ranking(Basis.MANDATORY, tuple(Ranked(question) for question in ask.questions))
    place = {ref: number for number, ref in enumerate(preferences.priority)}
    _complete(ask, place, "the priority list")
    ordered = sorted(ask.questions, key=lambda question: place[question.ref])

    used = [forecasts[question.ref] for question in ordered if question.ref in forecasts]
    for forecast in used:
        if isinstance(forecast.origin, TrainingCases) and group in forecast.origin.groups:
            raise ValueError("a forecast was estimated from the interviewed case")
    if len(used) < len(ordered):
        return Ranking(Basis.PRIORITY, tuple(Ranked(question) for question in ordered))

    ratings, weights = preferences.ratings, preferences.weights
    _complete(ask, ratings, "the ratings")
    _same_evidence(used)
    ranked = [
        Ranked(question, forecast.gain, utility(forecast.gain, ratings[question.ref], weights))
        for question, forecast in zip(ordered, used, strict=True)
    ]
    # The sort is stable, so equal utilities keep the order of the priority list.
    ranked.sort(key=lambda item: -round(item.utility or 0.0, _DIGITS))
    return Ranking(Basis.UTILITY, tuple(ranked))


def _complete(ask: Ask, known: Mapping[Reference, object], name: str) -> None:
    missing = [str(question.ref) for question in ask.questions if question.ref not in known]
    if missing:
        raise ValueError(f"{name} lacks {len(missing)} questions, for example {missing[0]!r}")


def _same_evidence(forecasts: Sequence[Forecast]) -> None:
    """Refuse forecasts that disagree about the target before any question was asked."""
    first = forecasts[0]
    for other in forecasts[1:]:
        if other.targets != first.targets:
            raise ValueError("the forecasts have different targets")
        if any(
            not math.isclose(a, b, abs_tol=1e-6)
            for a, b in zip(first.distribution, other.distribution, strict=True)
        ):
            raise ValueError("the forecasts do not describe the same evidence")


def _entropy(probabilities: Sequence[float]) -> float:
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0)


def _number(value: object, name: str, *, highest: float = math.inf) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not (math.isfinite(value) and 0 <= value <= highest)
    ):
        raise ValueError(f"{name} contains an invalid number: {value!r}")
