"""The database accepts only complete runs that satisfy the schema."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from importlib.resources import files
from pathlib import Path

import pytest
from bb_bench import RunRecord, RunState, add_run, open_store
from bb_contracts import (
    CaseId,
    GroupId,
    Prediction,
    PredictionStatus,
    RunSpec,
    Timestamp,
)

ROOT = Path(__file__).resolve().parents[3]
RUN = RunSpec.from_json(json.loads((ROOT / "schemas/examples/run_spec.json").read_text("utf-8")))
AT = Timestamp.from_json("2026-12-31T10:00:00Z")
GROUPS = {CaseId("a1"): GroupId("a"), CaseId("b1"): GroupId("b")}
PREDICTIONS = [
    Prediction(RUN.id, CaseId("a1"), PredictionStatus.OK, '"old"'),
    Prediction(RUN.id, CaseId("b1"), PredictionStatus.FAILED, reason_code="strategy_error"),
]


def record(reason: str = "strategy_error") -> RunRecord:
    run = RunRecord.draft(RUN, "test", AT)
    for state in (RunState.VALIDATED, RunState.QUEUED, RunState.RUNNING):
        run = run.advance(state, AT)
    return run.advance(RunState.FAILED, AT, reason_code=reason)


@pytest.fixture
def store(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(open_store(tmp_path / "store.sqlite3")) as connection:
        yield connection


def count(store: sqlite3.Connection, table: str) -> int:
    return int(store.execute(f"SELECT count(*) FROM {table}").fetchone()[0])


def test_schema_equals_the_documented_one() -> None:
    documented = (ROOT / "docs/architecture/local-store.sql").read_text("utf-8")
    assert files("bb_bench").joinpath("local-store.sql").read_text("utf-8") == documented


def test_run_is_stored_once(store: sqlite3.Connection, tmp_path: Path) -> None:
    assert add_run(store, record(), PREDICTIONS, GROUPS)
    assert not add_run(store, record(), PREDICTIONS, GROUPS)
    with closing(open_store(tmp_path / "store.sqlite3")) as second:
        assert second.execute("SELECT * FROM predictions ORDER BY case_id").fetchall() == [
            (str(RUN.id), "a1", "a", "ok", '"old"', None),
            (str(RUN.id), "b1", "b", "failed", None, "strategy_error"),
        ]
        assert second.execute("SELECT attempt, state FROM runs").fetchall() == [(1, "failed")]


def test_other_state_of_a_stored_run_is_refused(store: sqlite3.Connection) -> None:
    add_run(store, record(), PREDICTIONS, GROUPS)
    store.execute("UPDATE runs SET state = 'scored'")
    with pytest.raises(ValueError, match="another content"):
        add_run(store, record(), PREDICTIONS, GROUPS)


@pytest.mark.parametrize("predictions", [PREDICTIONS[:1], [*PREDICTIONS, PREDICTIONS[0]], []])
def test_incomplete_run_is_not_stored(
    store: sqlite3.Connection, predictions: list[Prediction]
) -> None:
    with pytest.raises(ValueError, match="do not cover exactly the cases"):
        add_run(store, record(), predictions, GROUPS)
    assert count(store, "runs") == 0


INSERT = "INSERT INTO predictions VALUES (?, 'c1', 'c', ?, ?, ?)"


@pytest.mark.parametrize(
    "row",
    [
        ("unknown", "ok", "1", None),
        (str(RUN.id), "failed", None, None),
        (str(RUN.id), "abstain", None, None),
        (str(RUN.id), "failed", "1", "strategy_error"),
        (str(RUN.id), "ok", None, None),
        (str(RUN.id), "wrong", "1", None),
    ],
)
def test_sqlite_constraints(store: sqlite3.Connection, row: tuple[str | None, ...]) -> None:
    add_run(store, record(), PREDICTIONS, GROUPS)
    with pytest.raises(sqlite3.IntegrityError):
        store.execute(INSERT, row)
    assert count(store, "predictions") == 2


def test_violation_removes_the_whole_run(store: sqlite3.Connection) -> None:
    add_run(store, record(), PREDICTIONS, GROUPS)
    # The same content under another ID violates the unique key of the runs.
    store.execute("PRAGMA foreign_keys = OFF")
    store.execute("UPDATE runs SET run_id = 'renamed'")
    store.execute("PRAGMA foreign_keys = ON")
    with pytest.raises(sqlite3.IntegrityError):
        add_run(store, record(), PREDICTIONS, GROUPS)
    assert not store.in_transaction
    assert count(store, "runs") == 1


def test_foreign_database_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "other.sqlite3"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE notes (text TEXT)")
    with pytest.raises(ValueError, match="another structure"):
        open_store(path)
