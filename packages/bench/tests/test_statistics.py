import math
import random
from collections.abc import Sequence

import pytest
from bb_bench import Score, Weighting, paired_difference, wilson_interval

# Stored in results/test of VoiceDesk at commit 952fb15, as (hits, low, high) of 49 cases.
VOICEDESK = [
    (44, 0.7824, 0.9556),
    (43, 0.7576, 0.9427),
    (25, 0.3747, 0.6443),
    (26, 0.3938, 0.6630),
    (23, 0.3370, 0.6062),
    (17, 0.2292, 0.4869),
]


def scores(*rows: tuple[str, str, float]) -> list[Score]:
    return [Score(*row) for row in rows]


# The cases of examples/reference_experiment. The groups a, b and c hold 2, 1 and 1 cases.
LATEST = scores(("a1", "a", 0), ("a2", "a", 1), ("b1", "b", 0), ("c1", "c", 1))
TEMPORAL = scores(("a1", "a", 1), ("a2", "a", 1), ("b1", "b", 1), ("c1", "c", 1))


@pytest.mark.parametrize(("hits", "low", "high"), VOICEDESK)
def test_wilson_reference_values(hits: int, low: float, high: float) -> None:
    # VoiceDesk uses the rounded quantile, which changes the fourth decimal for 25 hits.
    assert tuple(round(x, 4) for x in wilson_interval(hits, 49, z=1.96)) == (low, high)
    assert wilson_interval(hits, 49) == pytest.approx((low, high), abs=1e-4)


@pytest.mark.parametrize("cases", [1, 3, 10, 49, 180, 10_004])
def test_wilson_limits_enclose_the_share(cases: int) -> None:
    assert wilson_interval(0, cases)[0] == 0.0
    assert wilson_interval(cases, cases)[1] == 1.0
    for hits in range(cases + 1):
        low, high = wilson_interval(hits, cases)
        assert 0.0 <= low <= hits / cases <= high <= 1.0


def test_wilson_limits_solve_the_score_equation() -> None:
    z = 1.96
    for limit in wilson_interval(7, 20, z=z):
        assert abs(7 / 20 - limit) == pytest.approx(z * math.sqrt(limit * (1 - limit) / 20))


@pytest.mark.parametrize(("hits", "cases"), [(0, 0), (-1, 5), (6, 5), (0, -1)])
def test_wilson_rejects_impossible_counts(hits: int, cases: int) -> None:
    with pytest.raises(ValueError, match="impossible counts"):
        wilson_interval(hits, cases)


@pytest.mark.parametrize("z", [0.0, -1.96, math.nan, math.inf])
def test_wilson_rejects_the_quantile(z: float) -> None:
    with pytest.raises(ValueError, match="quantile"):
        wilson_interval(1, 2, z=z)


def test_reference_experiment() -> None:
    result = paired_difference(LATEST, TEMPORAL, higher_is_better=True, seed=17)
    assert (result.difference, result.low, result.high) == (0.5, 0.0, 1.0)
    assert (result.groups, result.cases) == (3, 4)
    assert result.better is None


def test_weighting_changes_the_estimate() -> None:
    old = scores(("a1", "a", 0), ("a2", "a", 0), ("a3", "a", 0), ("b1", "b", 0))
    new = scores(("a1", "a", 1), ("a2", "a", 1), ("a3", "a", 1), ("b1", "b", 0))
    by_group = paired_difference(old, new, higher_is_better=True)
    by_case = paired_difference(old, new, higher_is_better=True, weighting=Weighting.CASES)
    assert (by_group.difference, by_case.difference) == (0.5, 0.75)
    assert (by_group.weighting, by_case.weighting) == ("groups", "cases")


def test_unknown_weighting_is_rejected() -> None:
    with pytest.raises(ValueError, match="images"):
        paired_difference(LATEST, TEMPORAL, higher_is_better=True, weighting="images")  # type: ignore[arg-type]


def test_direction_of_costs() -> None:
    slow = [Score(str(i), str(i), 10.0 + i) for i in range(10)]
    fast = [Score(str(i), str(i), 5.0 + i) for i in range(10)]
    assert paired_difference(slow, fast, higher_is_better=False).better == "candidate"
    assert paired_difference(slow, fast, higher_is_better=True).better == "baseline"
    assert paired_difference(fast, slow, higher_is_better=False).better == "baseline"
    assert paired_difference(fast, slow, higher_is_better=True).better == "candidate"


def test_result_does_not_depend_on_the_order() -> None:
    expected = paired_difference(LATEST, TEMPORAL, higher_is_better=True)
    assert paired_difference(LATEST[::-1], TEMPORAL[::-1], higher_is_better=True) == expected


def test_unpaired_blocked() -> None:
    with pytest.raises(ValueError, match=r"unpaired cases: \['c1'\]"):
        paired_difference(LATEST, TEMPORAL[:-1], higher_is_better=True)


def test_group_mismatch_blocked() -> None:
    moved = [*TEMPORAL[:-1], Score("c1", "b", 1)]
    with pytest.raises(ValueError, match="group of case 'c1' differs"):
        paired_difference(LATEST, moved, higher_is_better=True)


def test_duplicate_case_blocked() -> None:
    with pytest.raises(ValueError, match="more than once"):
        paired_difference([*LATEST, LATEST[0]], TEMPORAL, higher_is_better=True)


@pytest.mark.parametrize("count", [0, 2])
def test_too_few_groups(count: int) -> None:
    with pytest.raises(ValueError, match="two groups"):
        paired_difference(LATEST[:count], TEMPORAL[:count], higher_is_better=True)


@pytest.mark.parametrize("value", [math.nan, math.inf])
def test_value_that_is_not_finite_blocked(value: float) -> None:
    with pytest.raises(ValueError, match="not finite"):
        paired_difference(LATEST, [*TEMPORAL[:-1], Score("c1", "c", value)], higher_is_better=True)


def test_too_few_draws() -> None:
    with pytest.raises(ValueError, match="100 draws"):
        paired_difference(LATEST, TEMPORAL, higher_is_better=True, draws=99)


def case_weighted_reference(
    values: Sequence[float], groups: Sequence[int], rounds: int, seed: int
) -> tuple[float, float]:
    """Interval as computed by RemoteSensingVQA at commit d0413ed (MIT, same author)."""
    by_group: dict[int, list[float]] = {}
    for value, group in zip(values, groups, strict=True):
        by_group.setdefault(group, []).append(value)
    sums = [(sum(members), len(members)) for members in by_group.values()]
    rng = random.Random(seed)
    means = []
    for _ in range(rounds):
        drawn = rng.choices(sums, k=len(sums))
        means.append(sum(total for total, _ in drawn) / sum(size for _, size in drawn))
    means.sort()
    return means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]


def test_agrees_with_remote_sensing_vqa() -> None:
    rng = random.Random(3)
    groups = sorted(rng.randrange(40) for _ in range(300))
    old = [float(rng.random() < 0.5) for _ in groups]
    new = [float(rng.random() < 0.6) for _ in groups]
    result = paired_difference(
        [Score(f"{i:03}", f"{g:02}", v) for i, (g, v) in enumerate(zip(groups, old, strict=True))],
        [Score(f"{i:03}", f"{g:02}", v) for i, (g, v) in enumerate(zip(groups, new, strict=True))],
        higher_is_better=True,
        weighting=Weighting.CASES,
        seed=5,
    )
    differences = [b - a for a, b in zip(old, new, strict=True)]
    assert (result.low, result.high) == case_weighted_reference(differences, groups, 2000, 5)
    assert result.difference == pytest.approx(sum(differences) / 300)
