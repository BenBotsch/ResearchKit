"""SQLite index of finished runs. The files of the runs remain the source."""

import sqlite3
from collections.abc import Iterable, Mapping
from importlib.resources import files
from pathlib import Path

from bb_contracts import CaseId, GroupId, Prediction

from bb_bench.runs import RunRecord

_VERSION = 1
_SCHEMA_FILE = "local-store.sql"


def open_store(path: Path) -> sqlite3.Connection:
    """Open the database, create its tables if it is new and enable foreign keys.

    SQLite enables foreign keys per connection, so every access has to use this function.
    The caller closes the connection.

    Raises:
        ValueError: If the file is a database with another structure.
        sqlite3.Error: If the file is no database or cannot be opened.
    """
    connection = sqlite3.connect(path, isolation_level=None)
    try:
        # The setting has no effect within a transaction.
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            _create(connection, path)
    except BaseException:
        connection.close()
        raise
    return connection


def _create(connection: sqlite3.Connection, path: Path) -> None:
    (version,) = connection.execute("PRAGMA user_version").fetchone()
    if version == _VERSION:
        return
    (tables,) = connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
    if version or tables:
        raise ValueError(f"{path} is a database with another structure")
    schema = files("bb_bench").joinpath(_SCHEMA_FILE).read_text(encoding="utf-8")
    for statement in schema.split(";"):
        connection.execute(statement)
    connection.execute(f"PRAGMA user_version = {_VERSION}")


def add_run(
    connection: sqlite3.Connection,
    record: RunRecord,
    predictions: Iterable[Prediction],
    groups: Mapping[CaseId, GroupId],
) -> bool:
    """Store a run with all its predictions, or nothing.

    Args:
        connection: Connection from `open_store`.
        record: Run after its last change of state.
        predictions: Predictions of the run.
        groups: Group of every planned case.

    Returns:
        Whether the run was added. A run that is already stored in the same form is kept.

    Raises:
        ValueError: If the predictions do not cover exactly the planned cases or if another
            run is stored under the same ID.
        sqlite3.IntegrityError: If a row violates the schema.
    """
    rows = [
        (
            str(item.run_id),
            str(item.case_id),
            str(groups.get(item.case_id, "")),
            item.status.value,
            item.value_json,
            item.reason_code,
        )
        for item in predictions
    ]
    if sorted(row[1] for row in rows) != sorted(str(case) for case in groups):
        raise ValueError(f"the predictions of {record.run.id} do not cover exactly the cases")
    run = record.run
    row = (
        str(run.id),
        str(run.study_id),
        str(run.protocol_ref.digest),
        str(run.split_ref.digest),
        str(run.config_digest),
        run.seed,
        record.attempt,
        record.state.value,
    )
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        known = connection.execute("SELECT * FROM runs WHERE run_id = ?", row[:1]).fetchone()
        if known == row:
            return False
        if known is not None:
            raise ValueError(f"the database contains another content for {run.id}")
        connection.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)", row)
        connection.executemany("INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?)", rows)
    return True
