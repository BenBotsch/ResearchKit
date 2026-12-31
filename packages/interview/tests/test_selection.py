"""All distributions, ratings and weights below are invented."""

import math
from dataclasses import replace
from typing import Any

import pytest
from bb_contracts import Digest, GroupId, Partition, Reference, SplitId, SplitManifest
from bb_interview import (
    Ask,
    Basis,
    Forecast,
    Preferences,
    Question,
    Ranking,
    Rating,
    Simulator,
    TrainingCases,
    Weights,
    rank,
    utility,
)

FIRST = Question(Reference("ask-first", 1), "first")
SECOND = Question(Reference("ask-second", 1), "second")
THIRD = Question(Reference("ask-third", 1), "third")
PRIORITY = (FIRST.ref, SECOND.ref, THIRD.ref)

SPLIT = SplitManifest(
    id=SplitId("split-1"),
    dataset_digest=Digest("0" * 64),
    method=Reference("constructed", 1),
    seed=0,
    partitions=(
        Partition("train", frozenset({GroupId("a"), GroupId("b")})),
        Partition("test", frozenset({GroupId("c")})),
    ),
)
CASES = TrainingCases(SPLIT, frozenset({GroupId("a"), GroupId("b")}))
SIMULATOR = Simulator(Reference("mini-simulator", 1))
EVEN = Rating(relevance=0.5, effort=0.5, sensitivity=0.5)
WEIGHTS = Weights(gain=1, relevance=0, effort=0.2, sensitivity=0)


def forecast(*table: tuple[float, ...], **fields: Any) -> Forecast:
    return Forecast(**{"origin": CASES, "targets": ("yes", "no"), "table": table, **fields})


def with_gain(gain: float) -> Forecast:
    """Build two answers that lead to the given gain for two equally likely targets."""
    low, high = 0.5, 1.0
    for _ in range(100):
        middle = (low + high) / 2
        low, high = (middle, high) if with_error(middle).gain < gain else (low, middle)
    return with_error(low)


def with_error(p: float) -> Forecast:
    return forecast((p, 1 - p), (1 - p, p))


USELESS = forecast((1, 1))
PERFECT = forecast((1, 0), (0, 1))


def order(ask: Ask, **fields: Any) -> Ranking:
    preferences = Preferences(
        priority=fields.pop("priority", PRIORITY),
        ratings=fields.pop("ratings", dict.fromkeys(PRIORITY, EVEN)),
        weights=WEIGHTS,
    )
    fields = {"group": GroupId("c"), "forecasts": {}, **fields}
    return rank(ask, preferences=preferences, **fields)


def refs(ranking: Ranking) -> list[Reference]:
    return [item.question.ref for item in ranking.questions]


def test_worked_example() -> None:
    ranking = order(
        Ask((FIRST, SECOND), mandatory=False),
        ratings={
            FIRST.ref: Rating(relevance=0.5, effort=0.8, sensitivity=0.5),
            SECOND.ref: Rating(relevance=0.5, effort=0.1, sensitivity=0.5),
        },
        forecasts={FIRST.ref: with_gain(0.40), SECOND.ref: with_gain(0.34)},
    )
    assert ranking.basis is Basis.UTILITY
    assert refs(ranking) == [SECOND.ref, FIRST.ref]
    assert [item.gain for item in ranking.questions] == pytest.approx([0.34, 0.40])
    assert [item.utility for item in ranking.questions] == pytest.approx([0.32, 0.24])


@pytest.mark.parametrize("known", [(), (THIRD.ref,)])
def test_fallback_priority_list(known: tuple[Reference, ...]) -> None:
    # One missing forecast is enough, because the questions could not be compared.
    ranking = order(
        Ask((FIRST, SECOND, THIRD), mandatory=False),
        priority=(SECOND.ref, THIRD.ref, FIRST.ref),
        ratings={},
        forecasts=dict.fromkeys(known, PERFECT),
    )
    assert ranking.basis is Basis.PRIORITY
    assert refs(ranking) == [SECOND.ref, THIRD.ref, FIRST.ref]
    assert {(item.gain, item.utility) for item in ranking.questions} == {(None, None)}


def test_mandatory_question_is_not_ranked() -> None:
    ranking = order(Ask((THIRD,), mandatory=True), priority=(), ratings={})
    assert ranking.basis is Basis.MANDATORY
    assert refs(ranking) == [THIRD.ref]


def test_only_permitted_questions_are_ranked() -> None:
    ranking = order(
        Ask((FIRST, THIRD), mandatory=False),
        forecasts={FIRST.ref: USELESS, SECOND.ref: PERFECT, THIRD.ref: PERFECT},
    )
    assert refs(ranking) == [THIRD.ref, FIRST.ref]


def test_equal_utilities_follow_the_priority_list() -> None:
    # The order of the rows changes the last digits of the sum only.
    table = ((0.1, 0.2), (0.3, 0.1), (0.2, 0.1))
    ranking = order(
        Ask((FIRST, SECOND, THIRD), mandatory=False),
        priority=(THIRD.ref, FIRST.ref, SECOND.ref),
        ratings={
            FIRST.ref: replace(EVEN, effort=0.5 - 1e-13),
            SECOND.ref: replace(EVEN, effort=0.5 - 2e-13),
            THIRD.ref: EVEN,
        },
        forecasts={
            FIRST.ref: forecast(*table),
            SECOND.ref: forecast(*table[::-1]),
            THIRD.ref: forecast(*table),
        },
    )
    assert refs(ranking) == [THIRD.ref, FIRST.ref, SECOND.ref]


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (((1, 1),), 0),
        (((1, 0), (0, 1)), 1),
        (((2, 2), (3, 3)), 0),
        # The second answer has 4 of 6 cases and leaves the entropy of 1 to 3.
        (((2, 0), (1, 3)), 1 - 4 / 6 * (0.25 * 2 + 0.75 * math.log2(4 / 3))),
        (((0, 0), (1, 1)), 0),
        (((5, 0), (7, 0)), 0),
    ],
)
def test_information_gain(table: Any, expected: float) -> None:
    assert forecast(*table).gain == pytest.approx(expected, abs=1e-6)


def test_gain_uses_a_fixed_divisor() -> None:
    # The remaining entropy is only 0.081 bit. Even a perfect question gains no more than that.
    nearly_sure = forecast((99, 0), (0, 1))
    assert nearly_sure.gain == pytest.approx(0.0807931, abs=1e-6)
    four = forecast(
        (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), targets=("a", "b", "c", "d")
    )
    assert four.gain == pytest.approx(1)
    halved = forecast((1, 1, 0, 0), (0, 0, 1, 1), targets=("a", "b", "c", "d"))
    assert halved.gain == pytest.approx(0.5)


def test_rounding_never_leaves_the_range() -> None:
    # Without a limit, these tables lead to -1.1e-16 and 1.0000000000000002.
    assert forecast((1, 3), (5, 15)).gain == 0
    size = 10
    table = tuple(tuple(int(row == column) for column in range(size)) for row in range(size))
    targets = tuple(f"target-{number}" for number in range(size))
    assert forecast(*table, targets=targets).gain == 1


def test_counts_and_probabilities_lead_to_the_same_gain() -> None:
    assert forecast((3, 1), (1, 5)).gain == pytest.approx(forecast((0.3, 0.1), (0.1, 0.5)).gain)


def test_every_part_of_the_utility_counts() -> None:
    rating = Rating(relevance=0.5, effort=0.25, sensitivity=0.75)
    weights = Weights(gain=3, relevance=2, effort=4, sensitivity=8)
    assert utility(0.5, rating, weights) == pytest.approx(1.5 + 1 - 1 - 6)
    with pytest.raises(ValueError, match="gain"):
        utility(1.1, rating, weights)


def test_answer_distribution_needs_training_cases() -> None:
    with pytest.raises(ValueError, match="1 groups are not training cases"):
        TrainingCases(SPLIT, frozenset({GroupId("a"), GroupId("c")}))
    with pytest.raises(ValueError, match="groups"):
        TrainingCases(SPLIT, frozenset())
    assert forecast((1, 1), origin=SIMULATOR).gain == 0


@pytest.mark.parametrize("origin", [None, "guess", SPLIT, Reference("model", 1)])
def test_other_origins_are_refused(origin: Any) -> None:
    with pytest.raises(ValueError, match="training cases or a documented simulator"):
        forecast((1, 1), origin=origin)


@pytest.mark.parametrize("others", [{}, {SECOND.ref: PERFECT}])
def test_interviewed_case_is_not_a_training_case(others: Any) -> None:
    # The check also applies if the priority list decides in the end.
    ask = Ask((FIRST, SECOND), mandatory=False)
    with pytest.raises(ValueError, match="interviewed case"):
        order(ask, group=GroupId("a"), forecasts={FIRST.ref: PERFECT, **others})


def test_forecasts_describe_the_same_evidence() -> None:
    ask = Ask((FIRST, SECOND), mandatory=False)
    with pytest.raises(ValueError, match="same evidence"):
        order(ask, forecasts={FIRST.ref: PERFECT, SECOND.ref: forecast((2, 1))})
    other = replace(PERFECT, targets=("no", "yes"))
    with pytest.raises(ValueError, match="different targets"):
        order(ask, forecasts={FIRST.ref: PERFECT, SECOND.ref: other})


def test_missing_entries_are_an_error() -> None:
    ask = Ask((FIRST, SECOND), mandatory=False)
    with pytest.raises(ValueError, match="priority list lacks 1"):
        order(ask, priority=(FIRST.ref,))
    with pytest.raises(ValueError, match="twice"):
        order(ask, priority=(FIRST.ref, SECOND.ref, FIRST.ref))
    with pytest.raises(ValueError, match="ratings lacks 2"):
        order(ask, ratings={}, forecasts={FIRST.ref: PERFECT, SECOND.ref: PERFECT})


@pytest.mark.parametrize(
    "fields",
    [
        {"table": ()},
        {"table": ((0, 0),)},
        {"table": ((1, 1, 1),)},
        {"table": ([1, 1],)},
        {"table": [(1, 1)]},
        {"table": ((-1, 2),)},
        {"table": ((math.nan, 1),)},
        {"table": ((math.inf, 1),)},
        {"table": ((1e308, 1e308),)},
        {"table": ((True, 1),)},
        {"table": (("1", 1),)},
        {"targets": ("yes",), "table": ((1,),)},
        {"targets": ("yes", "yes")},
        {"targets": ["yes", "no"]},
        {"targets": ("yes", "Not a name")},
    ],
)
def test_invalid_forecast(fields: dict[str, Any]) -> None:
    valid = {"origin": CASES, "targets": ("yes", "no"), "table": ((1, 1),)}
    with pytest.raises(ValueError):
        Forecast(**{**valid, **fields})


@pytest.mark.parametrize("value", [-0.1, 1.1, math.nan, True, "1"])
@pytest.mark.parametrize("name", ["relevance", "effort", "sensitivity"])
def test_invalid_rating(name: str, value: Any) -> None:
    with pytest.raises(ValueError, match=name):
        replace(EVEN, **{name: value})


@pytest.mark.parametrize("name", ["gain", "relevance", "effort", "sensitivity"])
@pytest.mark.parametrize("value", [-1, math.inf])
def test_invalid_weight(name: str, value: float) -> None:
    with pytest.raises(ValueError, match=name):
        replace(WEIGHTS, **{name: value})


def test_invalid_origin_fields() -> None:
    with pytest.raises(ValueError, match="split"):
        TrainingCases("split-1", CASES.groups)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="ref"):
        Simulator("mini-simulator")  # type: ignore[arg-type]
