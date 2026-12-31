"""Versioned projection of an interview log to its current state.

A published version is never changed, because stored results refer to it. Another rule gets
another version.
"""

import json
from dataclasses import dataclass
from typing import Any

from bb_contracts import Digest, Reference, canonical_json

from bb_interview.log import Entry, InterviewLog, State

PROJECTION = Reference("interview-state", 1)


@dataclass(frozen=True, slots=True)
class TopicState:
    """Current state of one topic.

    Attributes:
        topic: Name of the fact.
        state: Derived state.
        values_json: Different values that currently hold, in the order of the log. There are
            several of them exactly with the state `contradictory`.
        current: Numbers of the entries that were not corrected. Without any entry, nobody has
            asked about the topic yet.
        corrected: Numbers of the entries that a later one replaced.
    """

    topic: str
    state: State
    values_json: tuple[str, ...] = ()
    current: tuple[int, ...] = ()
    corrected: tuple[int, ...] = ()

    @property
    def values(self) -> tuple[Any, ...]:
        """The values as new JSON values."""
        return tuple(json.loads(text) for text in self.values_json)


@dataclass(frozen=True, slots=True)
class InterviewState:
    """State of all recorded topics.

    Attributes:
        projection: Version of the rules that led to this state.
        log_digest: Digest of the log that was projected.
        topics: Recorded topics in alphabetical order.
    """

    projection: Reference
    log_digest: Digest
    topics: tuple[TopicState, ...]

    def topic(self, name: str) -> TopicState:
        """Return a topic. One without an entry has the state `not_collected`."""
        for item in self.topics:
            if item.topic == name:
                return item
        return TopicState(name, State.NOT_COLLECTED)

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        return {
            "projection": str(self.projection),
            "log_digest": str(self.log_digest),
            "topics": [
                {
                    "topic": item.topic,
                    "state": item.state.value,
                    "values": list(item.values),
                    "current": list(item.current),
                    "corrected": list(item.corrected),
                }
                for item in self.topics
            ],
        }


def project(log: InterviewLog, projection: Reference) -> InterviewState:
    """Derive the current state from the log.

    Args:
        log: Log of the interview.
        projection: Version of the rules. A study fixes it, so there is no default.

    Raises:
        ValueError: If the version is unknown.
    """
    if projection != PROJECTION:
        raise ValueError(f"unknown projection: {projection}")
    corrected = {number for entry in log.entries for number in entry.corrects}
    by_topic: dict[str, list[tuple[int, Entry]]] = {}
    for number, entry in enumerate(log.entries, start=1):
        by_topic.setdefault(entry.topic, []).append((number, entry))
    return InterviewState(
        projection,
        log.digest,
        tuple(_topic(name, by_topic[name], corrected) for name in sorted(by_topic)),
    )


def _topic(name: str, entries: list[tuple[int, Entry]], corrected: set[int]) -> TopicState:
    current = [(number, entry) for number, entry in entries if number not in corrected]
    values: dict[bytes, str] = {}
    states = []
    for _, entry in current:
        if entry.value_json is not None:
            values.setdefault(canonical_json(_comparable(entry.value)), entry.value_json)
            states.append(entry.state)
    if len(values) > 1:
        state = State.CONTRADICTORY
    elif State.VERIFIED in states:
        state = State.VERIFIED
    else:
        # An answer without a value never hides a statement. The last entry of a topic cannot
        # be corrected, so there is always a current one.
        state = states[-1] if states else current[-1][1].state
    return TopicState(
        name,
        state,
        tuple(values.values()),
        tuple(number for number, _ in current),
        tuple(number for number, _ in entries if number in corrected),
    )


def _comparable(value: Any) -> Any:
    """Write whole floats as integers, so that 5 and 5.0 do not contradict each other."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_comparable(item) for item in value]
    if isinstance(value, dict):
        return {key: _comparable(item) for key, item in value.items()}
    return value
