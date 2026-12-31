"""The record of a run permits only the planned transitions."""

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
from bb_bench import RunRecord, RunState
from bb_contracts import Digest, RunId, RunSpec, Timestamp

EXAMPLES = Path(__file__).resolve().parents[3] / "schemas/examples"
BUNDLE = json.loads((EXAMPLES / "bundle.json").read_text("utf-8"))
RUN = RunSpec.from_json(BUNDLE["runs"][0])
AT = Timestamp.from_json("2026-12-31T10:00:00Z")
DIGEST = Digest("b" * 64)
ALLOWED = {
    ("draft", "validated"),
    ("validated", "queued"),
    ("queued", "running"),
    ("running", "scored"),
    ("running", "failed"),
    ("running", "cancelled"),
    ("scored", "reviewed"),
    ("reviewed", "published"),
    ("reviewed", "rejected"),
}
WAY = {
    "draft": [],
    "validated": ["validated"],
    "queued": ["validated", "queued"],
    "running": ["validated", "queued", "running"],
}
for end in ("scored", "failed", "cancelled"):
    WAY[end] = [*WAY["running"], end]
WAY["reviewed"] = [*WAY["scored"], "reviewed"]
WAY["published"] = [*WAY["reviewed"], "published"]
WAY["rejected"] = [*WAY["reviewed"], "rejected"]


def step(record: RunRecord, state: str) -> RunRecord:
    if state == "scored" and record.state is RunState.RUNNING:
        record = replace(record, predictions_digest=DIGEST)
    reason = "strategy_error" if state == "failed" else None
    grades = DIGEST if state == "scored" else None
    return record.advance(RunState(state), AT, reason_code=reason, grades_digest=grades)


def reach(state: str) -> RunRecord:
    record = RunRecord.draft(RUN, "test", AT)
    for following in WAY[state]:
        record = step(record, following)
    return record


@pytest.mark.parametrize("state", list(RunState))
def test_transitions(state: RunState) -> None:
    record = reach(state)
    assert record.state is state
    for following in RunState:
        if (state, following) in ALLOWED:
            assert step(record, following).state is following
        else:
            with pytest.raises(ValueError, match="cannot change"):
                step(record, following)


@pytest.mark.parametrize("state", list(RunState))
def test_round_trip(state: RunState, tmp_path: Path) -> None:
    record = replace(reach(state), parent_run_id=RunId("parent.a1"))
    record.write(tmp_path)
    assert RunRecord.read(tmp_path) == record
    assert [path.name for path in tmp_path.iterdir()] == ["run.json"]


@pytest.mark.parametrize("state", set(RunState) - {RunState.FAILED, RunState.CANCELLED})
def test_only_ended_runs_are_repeated(state: RunState) -> None:
    with pytest.raises(ValueError, match="not repeated"):
        reach(state).retry(AT)


def test_retry_counts_the_attempts() -> None:
    record = replace(reach("cancelled"), run=replace(RUN, id=RunId("s.v.s1.a9")))
    second = record.retry(AT)
    assert (second.run.id.value, second.state) == ("s.v.s1.a10", RunState.DRAFT)
    with pytest.raises(ValueError, match="attempt"):
        replace(record, run=replace(RUN, id=RunId("run"))).retry(AT)


@pytest.mark.parametrize(
    "change",
    [
        lambda: replace(reach("draft"), history=()),
        lambda: replace(reach("draft"), history=((RunState.RUNNING, AT),)),
        lambda: replace(reach("draft"), partition="Test set"),
        lambda: replace(reach("draft"), parent_run_id=RUN.id),
        lambda: replace(reach("draft"), predictions_digest=DIGEST),
        lambda: replace(reach("cancelled"), predictions_digest=DIGEST),
        lambda: replace(reach("scored"), predictions_digest=None),
        lambda: replace(reach("scored"), grades_digest=None),
        lambda: replace(reach("running"), grades_digest=DIGEST),
        lambda: replace(reach("running"), reason_code="strategy_error"),
        lambda: replace(reach("failed"), reason_code=None),
        lambda: replace(reach("failed"), reason_code="Text of a case"),
    ],
)
def test_contradictions(change: Callable[[], RunRecord]) -> None:
    with pytest.raises(ValueError):
        change()


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": "2.0"},
        {"state": "queued"},
        {"history": "draft"},
        {"history": [{"state": "draft"}]},
        {"partition": None},
        {"reason_code": 1},
        {"parent_run_id": 1},
        {"grades_digest": "a"},
        {"extra": 1},
    ],
)
def test_malformed_json(change: dict[str, object]) -> None:
    data = reach("draft").to_json()
    assert RunRecord.from_json(data) == reach("draft")
    with pytest.raises(ValueError):
        RunRecord.from_json({**data, **change})
