import dataclasses
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from bb_contracts import CaseId, Reference, Timestamp
from bb_interview import PROJECTION, Entry, InterviewLog, State, TopicState, project

START = datetime(2026, 3, 9, 8, tzinfo=UTC)
CASE = CaseId("case-1")


def entry(topic: str = "duration", value: object = 5, minute: int = 0, **fields: Any) -> Entry:
    state = fields.pop("state", State.REPORTED)
    return Entry.of(
        topic=topic,
        state=state,
        value=value,
        origin=fields.pop("origin", "person-1"),
        recorded_at=Timestamp(START + timedelta(minutes=minute)),
        question=fields.pop("question", Reference(f"ask-{topic}", 1)),
        **fields,
    )


def missing(state: State, topic: str = "duration", **fields: Any) -> Entry:
    return entry(topic, None, state=state, **fields)


def log(*entries: Entry) -> InterviewLog:
    result = InterviewLog(CASE)
    for item in entries:
        result = result.append(item)
    return result


def topic(*entries: Entry, name: str = "duration") -> TopicState:
    return project(log(*entries), PROJECTION).topic(name)


def test_contradiction_is_kept() -> None:
    before = log(entry(value=5))
    after = before.append(entry(value=10, minute=1, origin="form-1"))

    assert after.entries[0] == before.entries[0]
    assert len(before.entries) == 1
    state = project(after, PROJECTION).topic("duration")
    assert state.state is State.CONTRADICTORY
    assert state.values == (5, 10)
    assert state.current == (1, 2)


def test_projection_is_deterministic() -> None:
    entries = [
        entry("cough", False, state=State.DENIED),
        entry(value=5),
        missing(State.DECLINED, "alcohol"),
        entry(value=7, minute=2),
    ]
    first = project(log(*entries), PROJECTION)
    stored = json.dumps(log(*entries).to_json(), indent=2)
    second = project(InterviewLog.from_json(json.loads(stored)), Reference("interview-state", 1))

    assert first == second
    assert first.to_json() == second.to_json()
    assert first.log_digest == log(*entries).digest
    assert [item.topic for item in first.topics] == ["alcohol", "cough", "duration"]


def test_projection_version_is_checked() -> None:
    with pytest.raises(ValueError, match="unknown projection"):
        project(log(), Reference("interview-state", 2))


def test_another_log_has_another_digest() -> None:
    assert project(log(entry(value=5)), PROJECTION) != project(log(entry(value=6)), PROJECTION)
    assert log(entry()).digest != InterviewLog(CaseId("case-2"), (entry(),)).digest


@pytest.mark.parametrize("state", [State.UNKNOWN, State.DECLINED, State.NOT_COLLECTED])
def test_missing_answer_stays_visible(state: State) -> None:
    result = topic(missing(state))
    assert (result.state, result.values, result.current) == (state, (), (1,))


def test_topic_without_entry_is_not_collected() -> None:
    result = topic(entry("cough", True))
    assert (result.state, result.current, result.corrected) == (State.NOT_COLLECTED, (), ())


@pytest.mark.parametrize("state", [State.UNKNOWN, State.DECLINED, State.NOT_COLLECTED])
def test_missing_answer_does_not_remove_a_statement(state: State) -> None:
    later = topic(entry(value=5), missing(state, minute=1))
    earlier = topic(missing(state), entry(value=5, minute=1))
    assert later.state is earlier.state is State.REPORTED
    assert later.values == earlier.values == (5,)
    assert later.current == (1, 2)


def test_last_missing_answer_counts() -> None:
    result = topic(missing(State.UNKNOWN), missing(State.DECLINED, minute=1))
    assert result.state is State.DECLINED


def test_correction_keeps_the_entry_in_the_log() -> None:
    corrected = log(entry(value=5), entry(value=7, minute=1, corrects=(1,)))
    result = project(corrected, PROJECTION).topic("duration")
    assert (result.state, result.values) == (State.REPORTED, (7,))
    assert (result.current, result.corrected) == ((2,), (1,))
    assert corrected.entries[0].value == 5


def test_correction_can_withdraw_a_statement() -> None:
    result = topic(entry(value=5), missing(State.UNKNOWN, minute=1, corrects=(1,)))
    assert (result.state, result.values) == (State.UNKNOWN, ())


def test_clarification_resolves_a_contradiction() -> None:
    first, second = entry(value=5), entry(value=10, origin="form-1")
    assert topic(first, second, entry(value=10, corrects=(1,))).state is State.REPORTED
    # A third value has to correct both statements, otherwise one of them still differs.
    assert topic(first, second, entry(value=7, corrects=(1,))).state is State.CONTRADICTORY
    assert topic(first, second, entry(value=7, corrects=(1, 2))).values == (7,)


def test_chain_of_corrections() -> None:
    result = topic(entry(value=5), entry(value=6, corrects=(1,)), entry(value=5, corrects=(2,)))
    assert (result.state, result.values) == (State.REPORTED, (5,))
    assert (result.current, result.corrected) == ((3,), (1, 2))


@pytest.mark.parametrize(
    ("corrects", "message"),
    [((3,), "earlier"), ((2,), "topic"), ((1,), "already corrected"), ((9,), "earlier")],
)
def test_invalid_correction(corrects: tuple[int, ...], message: str) -> None:
    # Entry 3 would be the new one, so it cannot correct itself.
    base = log(entry(value=5), entry("cough", True))
    if message == "already corrected":
        base = base.append(entry(value=6, corrects=(1,)))
    with pytest.raises(ValueError, match=message):
        base.append(entry(value=7, corrects=corrects))


@pytest.mark.parametrize("corrects", [(0,), (2, 1), (1, 1), (True,), [1]])
def test_malformed_correction(corrects: Any) -> None:
    with pytest.raises(ValueError, match="corrects"):
        entry(corrects=corrects)


def test_verified_value() -> None:
    document = entry(value=5, state=State.VERIFIED, origin="document-1", question=None)
    assert topic(document, entry(value=5)).state is State.VERIFIED
    # A verified value does not win silently against another statement.
    result = topic(entry(value=6), document)
    assert (result.state, result.values) == (State.CONTRADICTORY, (6, 5))


def test_denied_is_the_value_false() -> None:
    denied = entry("cough", False, state=State.DENIED)
    assert topic(denied, name="cough").state is State.DENIED
    assert topic(denied, entry("cough", True), name="cough").state is State.CONTRADICTORY
    assert topic(denied, entry("cough", False), name="cough").values == (False,)


@pytest.mark.parametrize(
    ("first", "second", "equal"),
    [
        (5, 5.0, True),
        ({"unit": "d", "value": 5}, {"value": 5.0, "unit": "d"}, True),
        ([1, 2], [1.0, 2.0], True),
        ({"unit": "d", "value": 5}, {"unit": None, "value": 5}, False),
        (True, 1, False),
        (0, False, False),
        ("5", 5, False),
        (2**53, 2**53 + 1, False),
    ],
)
def test_equal_values(first: object, second: object, equal: bool) -> None:
    result = topic(entry(value=first), entry(value=second))
    assert result.state is (State.REPORTED if equal else State.CONTRADICTORY)


@pytest.mark.parametrize(
    ("state", "value"),
    [
        (State.CONTRADICTORY, 5),
        (State.CONTRADICTORY, None),
        (State.REPORTED, None),
        (State.VERIFIED, None),
        (State.DENIED, None),
        (State.DENIED, True),
        (State.DENIED, 0),
        (State.UNKNOWN, 5),
        (State.DECLINED, False),
        (State.NOT_COLLECTED, "text"),
    ],
)
def test_state_and_value_have_to_fit(state: State, value: object) -> None:
    with pytest.raises(ValueError, match="state"):
        entry(state=state, value=value)


@pytest.mark.parametrize("field", ["topic", "origin"])
@pytest.mark.parametrize("text", ["", "Two words", "a/b", "x" * 129, None])
def test_invalid_name(field: str, text: Any) -> None:
    with pytest.raises(ValueError, match=field):
        dataclasses.replace(entry(), **{field: text})


@pytest.mark.parametrize("value", [float("nan"), {1: 2}, {"a", "b"}])
def test_value_has_to_be_json(value: object) -> None:
    with pytest.raises(ValueError):
        entry(value=value)


def test_value_cannot_be_changed_from_outside() -> None:
    value = {"unit": "d", "value": 5}
    item = entry(value=value)
    value["value"] = 6
    read: Any = item.value
    read["value"] = 7
    assert item.value == {"unit": "d", "value": 5}


def test_time_does_not_run_backwards() -> None:
    with pytest.raises(ValueError, match="earlier"):
        log(entry(minute=1), entry(minute=0))


def test_volunteered_statement_has_no_question() -> None:
    volunteered = log(entry(question=None))
    assert volunteered.entries[0].question is None
    assert InterviewLog.from_json(volunteered.to_json()) == volunteered


def test_round_trip() -> None:
    original = log(
        entry(value={"value": 5, "unit": None}),
        missing(State.DECLINED, "alcohol", minute=1),
        entry(value={"value": 5, "unit": "d"}, minute=2, corrects=(1,)),
    )
    assert InterviewLog.from_json(json.loads(json.dumps(original.to_json()))) == original


def changed(path: tuple[Any, ...], value: object) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(json.dumps(log(entry(), entry(corrects=(1,))).to_json()))
    target: Any = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return data


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("schema",), "interview-log@2"),
        (("extra",), 1),
        (("entries",), {}),
        (("entries", 0), []),
        (("entries", 0, "extra"), 1),
        (("entries", 0, "number"), 2),
        (("entries", 0, "number"), True),
        (("entries", 0, "state"), "contradictory"),
        (("entries", 0, "state"), "maybe"),
        (("entries", 0, "recorded_at"), "2026-03-09"),
        (("entries", 0, "question"), "ask"),
        (("entries", 0, "question"), 1),
        (("entries", 1, "corrects"), [2]),
        (("entries", 1, "corrects"), "1"),
    ],
)
def test_changed_json_is_refused(path: tuple[Any, ...], value: object) -> None:
    with pytest.raises(ValueError):
        InterviewLog.from_json(changed(path, value))


def test_log_checks_entries_given_directly() -> None:
    with pytest.raises(ValueError, match="earlier"):
        InterviewLog(CASE, (entry(corrects=(1,)),))
    with pytest.raises(ValueError, match="entries"):
        InterviewLog(CASE, [entry()])  # type: ignore[arg-type]


@pytest.mark.parametrize("text", ["null", '{"b": 1}', "-0.0", "[1, 2]"])
def test_value_needs_canonical_json(text: str) -> None:
    with pytest.raises(ValueError, match="canonical"):
        dataclasses.replace(entry(), value_json=text)
