"""Two scored runs are compared on whole groups and only if they belong together."""

import importlib.util
import json
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date
from hashlib import sha256
from pathlib import Path
from random import Random
from typing import Any

import pytest
from bb_bench import (
    COVERAGE,
    Abstention,
    Answer,
    Blocks,
    Case,
    ComparisonBlockedError,
    Grader,
    Label,
    RunRecord,
    RunState,
    Weighting,
    average_precision,
    compare,
    execute,
    isolation,
    score,
)
from bb_contracts import (
    CaseId,
    Catalogue,
    Digest,
    Direction,
    Environment,
    GroupId,
    MissingPolicy,
    Partition,
    Protocol,
    Reference,
    RunId,
    SplitManifest,
    Timestamp,
    import_bundle,
    resolve,
)

ROOT = Path(__file__).resolve().parents[3]
BUNDLE = import_bundle((ROOT / "schemas/examples/bundle.json").read_text("utf-8"))
ACCURACY = Reference("applicable_version_accuracy", 1)
HIT = BUNDLE.protocols[0].metric_specs[0]
SPLIT = dict(BUNDLE.splits)[Reference("paired-families", 1)]
ENVIRONMENT = Environment(Reference("test", 1), Digest("a" * 64), (("python", "3.12.0"),))
START = Timestamp.from_json("2026-12-31T10:00:00Z")
GROUPS = {"a1": "a", "a2": "a", "b1": "b", "c1": "c"}
TRUTH = {"a1": "old", "a2": "new", "b1": "old", "c1": "new"}
# Hits of the strategies Latest and Temporal in the reference experiment.
LATEST = {"a1": 0, "a2": 1, "b1": 0, "c1": 1}
TEMPORAL = dict.fromkeys(LATEST, 1)

specification = importlib.util.spec_from_file_location(
    "demo", ROOT / "examples/reference_experiment/demo.py"
)
assert specification is not None and specification.loader is not None
demo = importlib.util.module_from_spec(specification)
specification.loader.exec_module(demo)


@pytest.fixture(autouse=True)
def role(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let each test start like a new process."""
    monkeypatch.setattr(isolation._guard, "role", None)


def protocol_of(**changes: Any) -> Protocol:
    return replace(BUNDLE.protocols[0], metric_specs=(replace(HIT, **changes),))


class Fixed:
    def __init__(self, answer: Callable[[Any], Any]) -> None:
        self.answer = answer

    def predict(self, data: object, *, seed: int) -> Any:
        return self.answer(data)


def scored(  # noqa: PLR0913
    root: Path,
    values: Mapping[str, Any] | Callable[[Any], Any],
    *,
    groups: Mapping[str, str] = GROUPS,
    labels: Mapping[str, object] | None = None,
    grader: Grader | None = None,
    protocol: Protocol = BUNDLE.protocols[0],
    partition: str = "test",
    split_seed: int = 17,
    environment: Environment = ENVIRONMENT,
    name: str = "a1",
    aggregations: Any = None,
) -> Path:
    """Execute and score a run. By default, the answer of a case is its grade."""
    answer = values if callable(values) else lambda data: value_of(values[data])
    split = SplitManifest(
        id=SPLIT.id,
        dataset_digest=SPLIT.dataset_digest,
        method=SPLIT.method,
        seed=split_seed,
        partitions=(Partition(partition, frozenset(map(GroupId, groups.values()))),),
        exclusions=(),
    )
    plan = BUNDLE.studies[0]
    catalogue = Catalogue(
        protocols=[protocol],
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits={plan.split: split},
    )
    metric = protocol.metric_specs[0]
    plan = replace(plan, primary=metric.ref, failure_policy=metric.missing_policy)
    study = resolve(plan, catalogue, environment, use="evaluation")
    planned = replace(study.runs[0], id=RunId(f"run.{name}"))
    execute(
        RunRecord.draft(planned, partition, START),
        lambda: Fixed(answer),
        [Case(CaseId(c), GroupId(g), json.dumps(c)) for c, g in groups.items()],
        configuration=dict(study.configurations)[planned.config_digest],
        split=split,
        environment=environment,
        root=root,
        clock=lambda: START,
    )
    isolation._guard.role = None
    truths = labels or dict.fromkeys(groups)
    score(
        root / planned.id.value,
        lambda: [Label(CaseId(c), GroupId(g), truths[c]) for c, g in groups.items()],
        protocol=protocol,
        split=split,
        graders={metric.ref: grader or Grader(lambda answer, _: answer, missing=0)},
        aggregations=aggregations,
        clock=lambda: START,
    )
    isolation._guard.role = None
    return root / planned.id.value


def value_of(value: Any) -> Answer | Abstention:
    return Abstention("no_source") if value is None else Answer(value)


def pair(root: Path, old: Any, new: Any, **options: Any) -> tuple[Path, Path]:
    return scored(root, old, name="a1", **options), scored(root, new, name="b1", **options)


def result(runs: tuple[Path, Path], **options: Any) -> Any:
    return compare(*runs, **{"protocol": BUNDLE.protocols[0], "metric": ACCURACY, **options})


def test_reference_experiment(tmp_path: Path) -> None:
    cut = date(2024, 1, 1)
    corpus = (
        demo.Version("old", date(2020, 1, 1), cut),
        demo.Version("new", cut, None),
    )
    days = {"a1": date(2023, 12, 31), "a2": cut, "b1": date(2022, 1, 1), "c1": cut}

    def strategy(model: Any) -> Callable[[Any], Answer]:
        return lambda case: Answer(
            model.predict(demo.Query(case, GROUPS[case], days[case]), corpus)
        )

    grader = Grader(lambda answer, label: answer == label, missing=0)
    runs = pair(
        tmp_path, strategy(demo.Latest()), strategy(demo.Temporal()), labels=TRUTH, grader=grader
    )
    hits = [json.loads((run / "scores.jsonl").read_text("utf-8").splitlines()[1]) for run in runs]
    assert [(item["estimate"] * item["n"], item["n"]) for item in hits] == [(2, 4), (4, 4)]

    comparison = result(runs, seed=17)
    assert (comparison.difference, comparison.interval) == (0.5, (0.0, 1.0))
    assert (comparison.groups, comparison.cases) == (3, 4)
    assert (comparison.better, comparison.effect_size) == (None, 1.0)
    comparison.write(tmp_path)
    data = json.loads((tmp_path / "comparison.json").read_text("utf-8"))
    assert data["metric"]["direction"] == "higher"
    assert data["context"] == []
    for side, run, value in (("baseline", runs[0], 0.5), ("candidate", runs[1], 1.0)):
        digest = sha256((run / "grades.jsonl").read_bytes()).hexdigest()
        assert data[side] == {
            "run_id": run.name,
            "grades_digest": digest,
            "estimate": value,
            "score": value,
            "coverage": 1.0,
        }
    expected = {
        "schema_version": "1.0",
        "partition": "test",
        "difference": 0.5,
        "lower": 0.0,
        "upper": 1.0,
        "reason_code": None,
        "effect_size": 1.0,
        "better": None,
        "groups": 3,
        "cases": 4,
        "weighting": "groups",
        "block_length": 1,
        "seed": 17,
        "draws": 2000,
        "undefined_draws": 0,
        "mcnemar": None,
    }
    assert {key: data[key] for key in expected} == expected
    record = RunRecord.read(runs[0])
    assert data["protocol_ref"] == record.run.protocol_ref.to_json()
    assert data["split_ref"] == record.run.split_ref.to_json()
    with pytest.raises(FileExistsError):
        comparison.write(tmp_path)


def test_unpaired_blocked(tmp_path: Path) -> None:
    fewer = {case: group for case, group in GROUPS.items() if case != "a2"}
    runs = scored(tmp_path, LATEST), scored(tmp_path, TEMPORAL, groups=fewer, name="b1")
    with pytest.raises(ComparisonBlockedError) as error:
        result(runs)
    assert error.value.differences == ("1 cases are unpaired, for example 'a2'",)


def test_group_mismatch_blocked(tmp_path: Path) -> None:
    moved = {**GROUPS, "a2": "b"}
    runs = scored(tmp_path, LATEST), scored(tmp_path, TEMPORAL, groups=moved, name="b1")
    with pytest.raises(ComparisonBlockedError) as error:
        result(runs)
    assert error.value.differences == ("the group of 1 cases differs, for example 'a2'",)


def test_every_difference_is_listed(tmp_path: Path) -> None:
    other = scored(
        tmp_path,
        TEMPORAL,
        protocol=protocol_of(population="Other cases."),
        partition="holdout",
        split_seed=18,
        name="b1",
    )
    with pytest.raises(ComparisonBlockedError) as error:
        result((scored(tmp_path, LATEST), other))
    assert error.value.differences == (
        "the protocol_ref differs",
        "the split_ref differs",
        "the partition differs",
    )


def test_run_is_not_compared_with_itself(tmp_path: Path) -> None:
    run = scored(tmp_path, LATEST)
    with pytest.raises(ComparisonBlockedError, match="same run"):
        result((run, run))


def test_other_environment_is_named(tmp_path: Path) -> None:
    other = replace(ENVIRONMENT, lock_digest=Digest("b" * 64))
    runs = scored(tmp_path, LATEST), scored(tmp_path, TEMPORAL, environment=other, name="b1")
    assert result(runs).context == ("environment_ref", "config_digest")


def test_too_few_groups(tmp_path: Path) -> None:
    comparison = result(pair(tmp_path, {"a1": 0, "a2": 1}, {"a1": 1, "a2": 1}, groups=ONE))
    assert (comparison.difference, comparison.groups, comparison.cases) == (0.5, 1, 2)
    assert (comparison.interval, comparison.reason_code) == (None, "too_few_groups")
    assert (comparison.better, comparison.effect_size) == (None, None)
    data = comparison.to_json()
    assert (data["lower"], data["upper"]) == (None, None)


ONE = {"a1": "a", "a2": "a"}
MANY = {f"c{number}": f"g{number}" for number in range(8)}


def test_cost_states_its_direction(tmp_path: Path) -> None:
    protocol = protocol_of(direction=Direction.LOWER, unit="ms")
    slow = {case: 10.0 + number for number, case in enumerate(MANY)}
    fast = {case: 5.0 + number for number, case in enumerate(MANY)}
    runs = pair(tmp_path, slow, fast, groups=MANY, protocol=protocol)
    comparison = result(runs, protocol=protocol)
    assert (comparison.difference, comparison.better) == (-5, "candidate")
    assert comparison.to_json()["metric"]["direction"] == "lower"
    assert result(runs[::-1], protocol=protocol).better == "baseline"
    # Equal differences have no spread, and a duration is no binary result.
    assert (comparison.effect_size, comparison.mcnemar) == (None, None)


def test_effect_size_ignores_rounding(tmp_path: Path) -> None:
    groups = {"a1": "a", "b1": "b"}
    runs = pair(tmp_path, {"a1": 0.1, "b1": 0.2}, {"a1": 0.3, "b1": 0.4}, groups=groups)
    assert result(runs).effect_size is None


def test_weighting(tmp_path: Path) -> None:
    runs = pair(tmp_path, dict.fromkeys(GROUPS, 0), {**dict.fromkeys(GROUPS, 0), "a1": 1, "a2": 1})
    by_group, by_case = result(runs), result(runs, weighting=Weighting.CASES)
    assert (by_group.difference, by_case.difference) == (1 / 3, 0.5)
    assert (by_group.candidate.estimate, by_group.candidate.score) == (1 / 3, 0.5)
    assert (by_group.weighting, by_case.weighting) == ("groups", "cases")


def test_independent_binary_cases_get_an_exact_test(tmp_path: Path) -> None:
    old = {case: int(case == "c0") for case in MANY}
    new = {case: int(case != "c0") for case in MANY}
    runs = pair(tmp_path, old, new, groups=MANY)
    test = result(runs).mcnemar
    assert (test.baseline_only, test.candidate_only, test.p_value) == (1, 7, 18 / 256)
    assert result(runs).to_json()["mcnemar"] == {
        "baseline_only": 1,
        "candidate_only": 7,
        "p_value": 18 / 256,
    }
    blocks = Blocks(tuple(map(GroupId, MANY.values())), 2)
    assert result(runs, blocks=blocks).mcnemar is None


def test_coverage_is_comparable_and_always_shown(tmp_path: Path) -> None:
    runs = pair(tmp_path, {**LATEST, "a1": None, "b1": None}, TEMPORAL)
    comparison = result(runs)
    assert (comparison.baseline.coverage, comparison.candidate.coverage) == (0.5, 1)
    # Both answered cases are hits, but the missing ones stay in the denominator.
    assert comparison.baseline.score == 0.5
    coverage = result(runs, metric=COVERAGE)
    assert coverage.difference == pytest.approx(0.5)
    assert coverage.to_json()["metric"]["direction"] == "higher"


def test_blocks_follow_the_given_order(tmp_path: Path) -> None:
    # The gain comes in one half of the time, so neighbouring groups are alike.
    names = tuple(map(GroupId, reversed(MANY.values())))
    runs = pair(
        tmp_path,
        dict.fromkeys(MANY, 0),
        {case: int(number < 4) for number, case in enumerate(MANY)},
        groups=MANY,
    )
    single, blocked = result(runs), result(runs, blocks=Blocks(names, 4))
    assert blocked.block_length == 4
    assert blocked.difference == single.difference == 0.5
    alternating = tuple(names[position] for position in (0, 4, 1, 5, 2, 6, 3, 7))
    steady = result(runs, blocks=Blocks(alternating, 2))
    assert steady.interval == (0.5, 0.5)
    assert blocked.interval[1] - blocked.interval[0] >= single.interval[1] - single.interval[0]
    for wrong in (names[1:], (*names[1:], names[1]), (*names, names[0])):
        with pytest.raises(ValueError, match="every group once"):
            result(runs, blocks=Blocks(wrong, 2))
    with pytest.raises(ValueError, match="does not fit"):
        result(runs, blocks=Blocks(names, 5))


def test_area_is_recomputed_on_each_draw(tmp_path: Path) -> None:
    protocol = protocol_of(aggregation="pr-auc")
    groups = {f"c{number}": f"g{number // 2}" for number in range(12)}
    truths = {case: float(number % 2) for number, case in enumerate(groups)}
    options: dict[str, Any] = {
        "groups": groups,
        "labels": truths,
        "protocol": protocol,
        "grader": Grader(lambda answer, label: (answer, label), missing=lambda label: (0.0, label)),
    }
    old = {case: (number * 7 % 12) / 12 for number, case in enumerate(groups)}
    new = {case: (number * 5 % 12) / 12 + truths[case] / 2 for number, case in enumerate(groups)}
    runs = pair(tmp_path, old, new, **options)
    comparison = result(runs, protocol=protocol, seed=3, draws=200)

    # The same draws, computed here directly from the confidences of all drawn cases.
    random = Random(3)
    names = sorted(set(groups.values()))
    values = []
    for _ in range(200):
        drawn = random.choices(names, k=6)
        cases = [case for name in drawn for case in groups if groups[case] == name]
        areas = [average_precision([(side[c], truths[c]) for c in cases]) for side in (old, new)]
        values.append(areas[1] - areas[0])  # type: ignore[operator]
    values.sort()
    assert comparison.interval == pytest.approx((values[5], values[-6]))
    whole = [average_precision([(side[c], truths[c]) for c in groups]) for side in (old, new)]
    assert [comparison.baseline.score, comparison.candidate.score] == pytest.approx(whole)
    assert comparison.difference == pytest.approx(whole[1] - whole[0])  # type: ignore[operator]
    assert (comparison.weighting, comparison.effect_size, comparison.mcnemar) == (
        "cases",
        None,
        None,
    )
    with pytest.raises(ValueError, match="no value per group"):
        result(runs, protocol=protocol, weighting=Weighting.GROUPS)


def test_area_without_enough_positive_groups_has_no_interval(tmp_path: Path) -> None:
    protocol = protocol_of(aggregation="pr-auc")
    truths = {case: float(case == "a1") for case in GROUPS}
    grader = Grader(lambda answer, label: (answer, label), missing=lambda label: (0.0, label))
    runs = pair(tmp_path, LATEST, TEMPORAL, labels=truths, protocol=protocol, grader=grader)
    comparison = result(runs, protocol=protocol)
    # The only positive group is missing in about 8 of 27 draws.
    assert comparison.undefined_draws == pytest.approx(2000 * 8 / 27, abs=80)
    assert (comparison.interval, comparison.reason_code) == (None, "undefined_draws")


def test_aggregation_of_a_lab(tmp_path: Path) -> None:
    protocol = protocol_of(aggregation="best")
    rules = {"best": lambda grades: max(grades)[0]}
    runs = pair(tmp_path, LATEST, {**LATEST, "b1": 3}, protocol=protocol, aggregations=rules)
    assert result(runs, protocol=protocol, aggregations=rules).difference == 2
    with pytest.raises(ValueError, match="needs the aggregation"):
        result(runs, protocol=protocol)
    with pytest.raises(ValueError, match="do not lead to its scores"):
        result(runs, protocol=protocol, aggregations={"best": lambda grades: min(grades)[0]})


def test_result_is_reproducible(tmp_path: Path) -> None:
    old = {case: number % 3 for number, case in enumerate(MANY)}
    new = {case: number % 4 for number, case in enumerate(MANY)}
    runs = pair(tmp_path, old, new, groups=MANY)
    assert result(runs, seed=1) == result(runs, seed=1)
    assert result(runs, seed=1).interval != result(runs, seed=2, draws=100).interval


def test_changed_files_refused(tmp_path: Path) -> None:
    runs = pair(tmp_path, LATEST, TEMPORAL)
    for name, message in (("grades.jsonl", "were changed"), ("scores.jsonl", "do not lead")):
        path = runs[1] / name
        content = path.read_bytes()
        assert b"1.0" in content
        path.write_bytes(content.replace(b"1.0", b"0.5"))
        with pytest.raises(ValueError, match=message):
            result(runs)
        path.write_bytes(content)
    assert result(runs)
    with pytest.raises(ValueError, match="another run"):
        result((runs[0], runs[1].rename(tmp_path / "other")))


def test_run_without_scores_refused(tmp_path: Path) -> None:
    runs = pair(tmp_path, LATEST, TEMPORAL)
    record = RunRecord.read(runs[1])
    reviewed = record.advance(RunState.REVIEWED, START)
    reviewed.write(runs[1])
    assert result(runs)
    replace(record, history=record.history[:-1], grades_digest=None).write(runs[1])
    with pytest.raises(ValueError, match="is running and has no scores"):
        result(runs)


def test_metric_without_a_value_refused(tmp_path: Path) -> None:
    protocol = protocol_of(missing_policy=MissingPolicy.UNDEFINED)
    grader = Grader(lambda answer, _: answer)
    runs = pair(tmp_path, LATEST, {**LATEST, "b1": None}, protocol=protocol, grader=grader)
    with pytest.raises(ValueError, match=r"does not cover every case of run\.b1"):
        result(runs, protocol=protocol)
    with pytest.raises(ValueError, match="does not contain the metric other@1"):
        result(runs, protocol=protocol, metric=Reference("other", 1))
    with pytest.raises(ValueError, match="protocol does not match"):
        result(runs)


def test_comparison_does_not_share_the_process_of_a_strategy(tmp_path: Path) -> None:
    runs = pair(tmp_path, LATEST, TEMPORAL)
    isolation.claim_process(isolation.Role.STRATEGY)
    with pytest.raises(RuntimeError, match="needs its own process"):
        result(runs)
