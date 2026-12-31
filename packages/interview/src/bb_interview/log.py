"""Append-only log of an interview.

An entry is never changed or removed. A correction is a new entry that names the older ones,
and a contradiction is simply another entry. What currently holds is decided by a projection.
"""

import json
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Self

from bb_contracts import CaseId, Digest, Reference, Timestamp, canonical_json, digest_of

SCHEMA = "interview-log@1"

_NAME = re.compile(r"(?=.{1,128}$)[a-z0-9]+(?:[._-][a-z0-9]+)*")


class State(StrEnum):
    """State of a topic. What it means for a decision is left to the policy of the lab.

    `verified` means that the value was taken from a source such as a document or a device.
    `not_collected` means that nobody has recorded anything. `contradictory` is derived by a
    projection and never stored in the log.
    """

    REPORTED = "reported"
    DENIED = "denied"
    VERIFIED = "verified"
    UNKNOWN = "unknown"
    DECLINED = "declined"
    NOT_COLLECTED = "not_collected"
    CONTRADICTORY = "contradictory"


_WITH_VALUE = frozenset({State.REPORTED, State.DENIED, State.VERIFIED})


@dataclass(frozen=True, slots=True)
class Entry:
    """Answer to a question, or a statement that nobody asked for.

    Attributes:
        topic: Name of the fact, chosen by the lab.
        state: State of this answer, never `contradictory`.
        value_json: Value as canonical JSON text, or `None` without a value.
        origin: Name of the source, such as `person-1`. It must not reveal a person.
        recorded_at: Time at which the answer was recorded.
        question: Versioned question, or `None` if nobody asked.
        corrects: Ascending numbers of the entries that this one replaces.
    """

    topic: str
    state: State
    value_json: str | None
    origin: str
    recorded_at: Timestamp
    question: Reference | None = None
    corrects: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        _name(self.topic, "topic")
        _name(self.origin, "origin")
        if not isinstance(self.state, State) or self.state is State.CONTRADICTORY:
            raise ValueError(f"the state {self.state!r} cannot be recorded")
        if (self.value_json is not None) != (self.state in _WITH_VALUE):
            raise ValueError(f"the state {self.state} does not fit the value")
        if self.value_json is not None:
            value = json.loads(self.value_json)
            if value is None or canonical_json(value).decode() != self.value_json:
                raise ValueError("a value needs canonical JSON")
            if self.state is State.DENIED and value is not False:
                raise ValueError("the state denied needs the value false")
        if not isinstance(self.recorded_at, Timestamp):
            raise ValueError("recorded_at is not a Timestamp")
        if self.question is not None and not isinstance(self.question, Reference):
            raise ValueError("question is not a Reference")
        if (
            not isinstance(self.corrects, tuple)
            or any(type(number) is not int or number < 1 for number in self.corrects)
            or list(self.corrects) != sorted(set(self.corrects))
        ):
            raise ValueError(f"corrects needs ascending numbers of entries: {self.corrects!r}")

    @classmethod
    def of(  # noqa: PLR0913
        cls,
        *,
        topic: str,
        state: State,
        origin: str,
        recorded_at: Timestamp,
        value: object = None,
        question: Reference | None = None,
        corrects: tuple[int, ...] = (),
    ) -> Self:
        """Create an entry from a JSON value.

        A quantity is given in the form of `Quantity.to_json`, so its unit is part of the value.

        Raises:
            ValueError: If a field is malformed or the state does not fit the value.
        """
        value_json = None if value is None else canonical_json(value).decode()
        return cls(topic, state, value_json, origin, recorded_at, question, corrects)

    @property
    def value(self) -> Any:
        """The value as a new JSON value, or `None` without a value."""
        return None if self.value_json is None else json.loads(self.value_json)


@dataclass(frozen=True, slots=True)
class InterviewLog:
    """Entries of one interview in the order in which they were recorded.

    The number of an entry is its position, starting with 1.
    """

    case_id: CaseId
    entries: tuple[Entry, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, CaseId):
            raise ValueError("case_id is not a CaseId")
        if not isinstance(self.entries, tuple) or not all(
            isinstance(entry, Entry) for entry in self.entries
        ):
            raise ValueError("entries is not a tuple of Entry")
        corrected: set[int] = set()
        for number, entry in enumerate(self.entries, start=1):
            if (
                number > 1
                and entry.recorded_at.moment < self.entries[number - 2].recorded_at.moment
            ):
                raise ValueError(f"entry {number} is earlier than the one before")
            for target in entry.corrects:
                if target >= number:
                    raise ValueError(f"entry {number} can only correct an earlier entry")
                if self.entries[target - 1].topic != entry.topic:
                    raise ValueError(f"entry {number} corrects an entry with another topic")
                if target in corrected:
                    raise ValueError(f"entry {target} was already corrected")
                corrected.add(target)

    def append(self, entry: Entry) -> Self:
        """Return a new log with one more entry. This log stays as it is.

        Raises:
            ValueError: If the entry is earlier than the last one, or if it corrects an entry
                that does not exist, has another topic or was already corrected.
        """
        return type(self)(self.case_id, (*self.entries, entry))

    @property
    def digest(self) -> Digest:
        """Digest of the complete log."""
        return digest_of(self.to_json())

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed, or if the entries do not
                fit together.
        """
        schema, case_id, entries = _fields(data, "schema", "case_id", "entries")
        if schema != SCHEMA:
            raise ValueError(f"unsupported schema: {schema!r}")
        if not isinstance(entries, list):
            raise ValueError("entries is not a list")
        return cls(
            CaseId(case_id),
            tuple(_entry(item, number) for number, item in enumerate(entries, start=1)),
        )

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "schema": SCHEMA,
            "case_id": str(self.case_id),
            "entries": [
                {
                    "number": number,
                    "topic": entry.topic,
                    "question": None if entry.question is None else str(entry.question),
                    "state": entry.state.value,
                    "value": entry.value,
                    "origin": entry.origin,
                    "recorded_at": entry.recorded_at.to_json(),
                    "corrects": list(entry.corrects),
                }
                for number, entry in enumerate(self.entries, start=1)
            ],
        }


def _entry(data: object, expected: int) -> Entry:
    number, topic, question, state, value, origin, recorded_at, corrects = _fields(
        data,
        "number",
        "topic",
        "question",
        "state",
        "value",
        "origin",
        "recorded_at",
        "corrects",
    )
    if type(number) is not int or number != expected:
        raise ValueError(f"expected entry {expected} instead of {number!r}")
    if question is not None and not isinstance(question, str):
        raise ValueError(f"invalid question: {question!r}")
    if not isinstance(corrects, list):
        raise ValueError("corrects is not a list")
    return Entry.of(
        topic=topic,
        state=State(state),
        value=value,
        origin=origin,
        recorded_at=Timestamp.from_json(recorded_at),
        question=None if question is None else Reference.parse(question),
        corrects=tuple(corrects),
    )


def _name(value: object, field: str) -> None:
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise ValueError(f"missing or invalid {field}: {value!r}")


def _fields(data: object, *names: str) -> list[Any]:
    if not isinstance(data, dict) or data.keys() != set(names):
        raise ValueError(f"expected an object with exactly the fields {', '.join(names)}")
    return [data[name] for name in names]
