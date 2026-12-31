"""States of a run and the record that is stored with it."""

import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from itertools import pairwise
from pathlib import Path
from typing import Self

from bb_contracts import Digest, RunId, RunSpec, Timestamp

RUN_FILE = "run.json"

_SCHEMA_VERSION = "1.0"
_NAME = re.compile(r"(?=.{1,128}$)[a-z0-9]+(?:[._-][a-z0-9]+)*")
_ATTEMPT = re.compile(r"(.+)\.a([1-9][0-9]*)")


class RunState(StrEnum):
    """State of a run. The final states have no successor."""

    DRAFT = "draft"
    VALIDATED = "validated"
    QUEUED = "queued"
    RUNNING = "running"
    SCORED = "scored"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVIEWED = "reviewed"
    PUBLISHED = "published"
    REJECTED = "rejected"


_NEXT: Mapping[RunState, frozenset[RunState]] = {
    RunState.DRAFT: frozenset({RunState.VALIDATED}),
    RunState.VALIDATED: frozenset({RunState.QUEUED}),
    RunState.QUEUED: frozenset({RunState.RUNNING}),
    RunState.RUNNING: frozenset({RunState.SCORED, RunState.FAILED, RunState.CANCELLED}),
    RunState.SCORED: frozenset({RunState.REVIEWED}),
    RunState.REVIEWED: frozenset({RunState.PUBLISHED, RunState.REJECTED}),
    RunState.FAILED: frozenset(),
    RunState.CANCELLED: frozenset(),
    RunState.PUBLISHED: frozenset(),
    RunState.REJECTED: frozenset(),
}
_BEFORE_PREDICTIONS = {RunState.DRAFT, RunState.VALIDATED, RunState.QUEUED, RunState.CANCELLED}
SCORED_STATES = {RunState.SCORED, RunState.REVIEWED, RunState.PUBLISHED, RunState.REJECTED}


class ComparisonBlockedError(ValueError):
    """Two runs do not fit together.

    Attributes:
        differences: Every reason, so that all of them can be shown at once.
    """

    def __init__(self, differences: Sequence[str]) -> None:
        super().__init__(f"the runs cannot be compared: {'; '.join(differences)}")
        self.differences = tuple(differences)


def replace_file(path: Path, content: bytes) -> None:
    """Write a file in one step, so that a reader never sees half of it."""
    temporary = path.with_name(f"{path.name}.tmp")
    with temporary.open("wb") as file:
        file.write(content)
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)


@dataclass(frozen=True, slots=True)
class RunRecord:
    """Course of one run.

    Attributes:
        run: Planned execution with all inputs pinned.
        partition: Evaluated partition of the split.
        history: States with their times, starting with `draft`.
        parent_run_id: Previous attempt, or `None` for the first one.
        predictions_digest: Digest of the predictions file once it is final.
        grades_digest: Digest of the grades file of a scored run.
        reason_code: Reason of a failed run.
    """

    run: RunSpec
    partition: str
    history: tuple[tuple[RunState, Timestamp], ...]
    parent_run_id: RunId | None = None
    predictions_digest: Digest | None = None
    grades_digest: Digest | None = None
    reason_code: str | None = None

    def __post_init__(self) -> None:
        if not _NAME.fullmatch(self.partition):
            raise ValueError(f"invalid partition: {self.partition!r}")
        states = [state for state, _ in self.history]
        if not states or states[0] is not RunState.DRAFT:
            raise ValueError("the history does not start with draft")
        for state, following in pairwise(states):
            if following not in _NEXT[state]:
                raise ValueError(f"a run cannot change from {state} to {following}")
        if self.parent_run_id == self.run.id:
            raise ValueError("a run cannot be its own parent")
        if (self.reason_code is not None) != (self.state is RunState.FAILED):
            raise ValueError("exactly a failed run has a reason code")
        if self.reason_code is not None and not _NAME.fullmatch(self.reason_code):
            raise ValueError(f"invalid reason code: {self.reason_code!r}")
        if self.predictions_digest is None and self.state in SCORED_STATES:
            raise ValueError(f"the state {self.state} needs final predictions")
        if self.predictions_digest is not None and self.state in _BEFORE_PREDICTIONS:
            raise ValueError(f"the state {self.state} permits no predictions")
        if (self.grades_digest is not None) != (self.state in SCORED_STATES):
            raise ValueError("exactly a scored run has a digest of its grades")

    @classmethod
    def draft(cls, run: RunSpec, partition: str, at: Timestamp) -> Self:
        """Return the record of a run that has not started."""
        return cls(run, partition, ((RunState.DRAFT, at),))

    @property
    def state(self) -> RunState:
        """Current state."""
        return self.history[-1][0]

    @property
    def attempt(self) -> int:
        """Number of the attempt at the end of the run ID.

        Raises:
            ValueError: If the ID does not end with an attempt.
        """
        return self._attempt()[1]

    def _attempt(self) -> tuple[str, int]:
        match = _ATTEMPT.fullmatch(self.run.id.value)
        if match is None:
            raise ValueError(f"{self.run.id} does not end with an attempt such as .a1")
        return match[1], int(match[2])

    def advance(
        self,
        state: RunState,
        at: Timestamp,
        *,
        reason_code: str | None = None,
        grades_digest: Digest | None = None,
    ) -> Self:
        """Return the record in the next state. A digest of the grades is kept from then on.

        Raises:
            ValueError: If the transition is not allowed or a required field is missing.
        """
        history = (*self.history, (state, at))
        return replace(
            self,
            history=history,
            reason_code=reason_code,
            grades_digest=grades_digest or self.grades_digest,
        )

    def retry(self, at: Timestamp) -> Self:
        """Return the draft of the next attempt with the same content.

        Raises:
            ValueError: If the run neither failed nor was cancelled, or if its ID does not
                end with an attempt.
        """
        if self.state not in {RunState.FAILED, RunState.CANCELLED}:
            raise ValueError(f"a run in the state {self.state} is not repeated")
        name, attempt = self._attempt()
        run = replace(self.run, id=RunId(f"{name}.a{attempt + 1}"))
        return replace(type(self).draft(run, self.partition, at), parent_run_id=self.run.id)

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        fields = {
            "schema_version",
            "run",
            "partition",
            "state",
            "history",
            "parent_run_id",
            "predictions_digest",
            "grades_digest",
            "reason_code",
        }
        if not isinstance(data, dict) or data.keys() != fields:
            raise ValueError(f"expected an object with exactly the fields {sorted(fields)}")
        if data["schema_version"] != _SCHEMA_VERSION:
            raise ValueError(f"unknown schema_version: {data['schema_version']!r}")
        history = data["history"]
        if not isinstance(history, list) or not all(
            isinstance(item, dict) and item.keys() == {"state", "at"} for item in history
        ):
            raise ValueError("history is not a list of states with their times")
        for name in ("partition", "reason_code"):
            if not isinstance(data[name], str) and (name == "partition" or data[name] is not None):
                raise ValueError(f"{name} is not a text")
        parent, digest = data["parent_run_id"], data["predictions_digest"]
        grades = data["grades_digest"]
        record = cls(
            run=RunSpec.from_json(data["run"]),
            partition=data["partition"],
            history=tuple(
                (RunState(item["state"]), Timestamp.from_json(item["at"])) for item in history
            ),
            parent_run_id=None if parent is None else RunId(parent),
            predictions_digest=None if digest is None else Digest(digest),
            grades_digest=None if grades is None else Digest(grades),
            reason_code=data["reason_code"],
        )
        if data["state"] != record.state:
            raise ValueError("state differs from the end of the history")
        return record

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "schema_version": _SCHEMA_VERSION,
            "run": self.run.to_json(),
            "partition": self.partition,
            "state": self.state.value,
            "history": [{"state": state.value, "at": at.to_json()} for state, at in self.history],
            "parent_run_id": None if self.parent_run_id is None else str(self.parent_run_id),
            "predictions_digest": (
                None if self.predictions_digest is None else str(self.predictions_digest)
            ),
            "grades_digest": None if self.grades_digest is None else str(self.grades_digest),
            "reason_code": self.reason_code,
        }

    def write(self, folder: Path) -> None:
        """Replace `run.json` in one step."""
        replace_file(folder / RUN_FILE, f"{json.dumps(self.to_json(), indent=2)}\n".encode())

    @classmethod
    def read(cls, folder: Path) -> Self:
        """Read `run.json` from the folder of a run.

        Raises:
            ValueError: If the content is malformed.
            OSError: If the file cannot be read.
        """
        return cls.from_json(json.loads((folder / RUN_FILE).read_text(encoding="utf-8")))
