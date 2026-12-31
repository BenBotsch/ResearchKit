"""The policies below are invented. They only show that the engine follows different rules."""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from bb_contracts import CaseId, Reference, Timestamp
from bb_interview import (
    PROJECTION,
    Ask,
    End,
    EndKind,
    Entry,
    Halt,
    InterviewLog,
    InterviewState,
    Question,
    State,
    next_step,
    project,
)

NOW = Timestamp(datetime(2026, 3, 9, 8, tzinfo=UTC))


def ask(topic: str, *, clarifies: bool = False) -> Question:
    prefix = "clarify" if clarifies else "ask"
    return Question(Reference(f"{prefix}-{topic}", 1), topic, clarifies)


QUESTIONS = (ask("colour"), ask("size"), ask("start"), ask("alarm"))


@dataclass
class AlarmPolicy:
    """Escalates as soon as an alarm was reported, also if another statement contradicts it."""

    topics: Sequence[str] = ("alarm", "start")
    prohibited: Collection[str] = ()

    def halt(self, state: InterviewState) -> Halt | None:
        if True in state.topic("alarm").values:
            return Halt(EndKind.ESCALATED, "alarm-reported")
        return None

    def mandatory(self, state: InterviewState) -> Sequence[str]:
        return self.topics

    def permits(self, question: Question, state: InterviewState) -> bool:
        return question.topic not in self.prohibited


@dataclass
class EnoughPolicy(AlarmPolicy):
    """Stops as soon as the start is known and never escalates."""

    topics: Sequence[str] = ("start",)

    def halt(self, state: InterviewState) -> Halt | None:
        if state.topic("start").state in {State.REPORTED, State.VERIFIED}:
            return Halt(EndKind.STOPPED, "start-known")
        return None


def record(
    log: InterviewLog, question: Question, state: State = State.REPORTED, value: object = "x"
) -> InterviewLog:
    if state in {State.UNKNOWN, State.DECLINED, State.NOT_COLLECTED}:
        value = None
    return said(log, question.topic, value, state=state, question=question.ref)


def said(log: InterviewLog, topic: str, value: object, **fields: Any) -> InterviewLog:
    fields = {"state": State.REPORTED, "origin": "person-1", "recorded_at": NOW, **fields}
    return log.append(Entry.of(topic=topic, value=value, **fields))


def step(log: InterviewLog, policy: Any = None, **fields: Any) -> Ask | End:
    fields = {"projection": PROJECTION, "questions": QUESTIONS, "budget": 10, **fields}
    return next_step(log, policy=policy or AlarmPolicy(), **fields)


@pytest.fixture
def log() -> InterviewLog:
    return InterviewLog(CaseId("case-1"))


def test_mandatory_first(log: InterviewLog) -> None:
    # The catalogue lists the mandatory questions last, and the policy decides their order.
    assert step(log) == Ask((ask("alarm"),), mandatory=True)
    log = record(log, ask("alarm"), State.DENIED, value=False)
    assert step(log) == Ask((ask("start"),), mandatory=True)
    log = record(log, ask("start"))
    assert step(log) == Ask((ask("colour"), ask("size")), mandatory=False)


@pytest.mark.parametrize("state", [State.DECLINED, State.UNKNOWN, State.NOT_COLLECTED])
def test_declined_not_repeated(log: InterviewLog, state: State) -> None:
    asked = []
    while isinstance(current := step(log), Ask):
        asked.append(current.questions[0])
        log = record(log, current.questions[0], state)
    assert asked == [ask("alarm"), ask("start"), ask("colour"), ask("size")]
    assert current.kind is EndKind.NO_QUESTION
    assert [(item.topic, item.state) for item in current.open_mandatory] == [
        ("alarm", state),
        ("start", state),
    ]


def test_declined_topic_is_not_asked_in_other_words(log: InterviewLog) -> None:
    other = Question(Reference("ask-alarm-differently", 1), "alarm")
    log = record(log, ask("alarm"), State.DECLINED)
    assert step(log, questions=(*QUESTIONS, other)) == Ask((ask("start"),), mandatory=True)


def test_budget_end_lists_open_facts(log: InterviewLog) -> None:
    log = record(log, ask("alarm"), State.UNKNOWN)
    end = step(log, budget=1)
    assert isinstance(end, End)
    assert (end.kind, end.reason) == (EndKind.BUDGET, None)
    assert [(item.topic, item.state) for item in end.open_mandatory] == [
        ("alarm", State.UNKNOWN),
        ("start", State.NOT_COLLECTED),
    ]


def test_budget_counts_questions_and_not_statements(log: InterviewLog) -> None:
    log = said(log, "weather", "sunny")
    assert isinstance(step(log, budget=1), Ask)
    # One answer can contain statements about several topics.
    log = said(log, "alarm", False, state=State.DENIED, question=ask("alarm").ref)
    log = said(log, "size", 3, question=ask("alarm").ref)
    assert isinstance(step(log, budget=2), Ask)
    assert isinstance(step(log, budget=1), End)
    assert isinstance(step(InterviewLog(CaseId("case-2")), budget=0), End)


def test_same_engine_with_different_stop_rules(log: InterviewLog) -> None:
    alarm = record(log, ask("alarm"), value=True)
    assert step(alarm) == End(EndKind.ESCALATED, "alarm-reported", (topic_state(alarm, "start"),))
    assert step(alarm, EnoughPolicy()) == Ask((ask("start"),), mandatory=True)

    start = record(log, ask("start"))
    assert step(start, EnoughPolicy()) == End(EndKind.STOPPED, "start-known", ())
    assert step(start) == Ask((ask("alarm"),), mandatory=True)


def topic_state(log: InterviewLog, topic: str) -> Any:
    return project(log, PROJECTION).topic(topic)


def test_escalation_precedes_the_budget(log: InterviewLog) -> None:
    end = step(record(log, ask("alarm"), value=True), budget=1)
    assert isinstance(end, End)
    assert end.kind is EndKind.ESCALATED


def test_contradicted_alarm_still_escalates(log: InterviewLog) -> None:
    log = said(log, "alarm", True)
    log = said(log, "alarm", False, state=State.DENIED, origin="form-1")
    end = step(log)
    assert isinstance(end, End)
    assert end.kind is EndKind.ESCALATED


@pytest.mark.parametrize("state", [State.REPORTED, State.DENIED, State.VERIFIED])
def test_settled_topic_is_not_open(log: InterviewLog, state: State) -> None:
    log = record(log, ask("alarm"), state, value=False)
    end = step(log, budget=1)
    assert isinstance(end, End)
    assert [item.topic for item in end.open_mandatory] == ["start"]


def test_prohibited_question_is_never_offered(log: InterviewLog) -> None:
    policy = AlarmPolicy(prohibited={"alarm", "size"})
    assert step(log, policy) == Ask((ask("start"),), mandatory=True)
    log = record(log, ask("start"))
    assert step(log, policy) == Ask((ask("colour"),), mandatory=False)
    end = step(record(log, ask("colour")), policy)
    assert isinstance(end, End)
    # The fact stays visible, although nobody was allowed to ask for it.
    assert [item.topic for item in end.open_mandatory] == ["alarm"]


def test_volunteered_statement_answers_the_question(log: InterviewLog) -> None:
    log = said(log, "alarm", False, state=State.DENIED)
    assert step(log) == Ask((ask("start"),), mandatory=True)


def contradicted(log: InterviewLog, topic: str) -> InterviewLog:
    log = record(log, ask(topic), value="x")
    return said(log, topic, "y", origin="form-1")


def test_contradiction_leads_to_a_clarification(log: InterviewLog) -> None:
    questions = (*QUESTIONS, ask("start", clarifies=True))
    policy = AlarmPolicy(topics=("start",))
    log = contradicted(log, "start")
    assert step(log, policy, questions=questions) == Ask(
        (ask("start", clarifies=True),), mandatory=True
    )
    clarified = said(log, "start", "y", question=ask("start", clarifies=True).ref, corrects=(1,))
    current = step(clarified, policy, questions=questions)
    assert current == Ask((ask("colour"), ask("size"), ask("alarm")), mandatory=False)


def test_clarification_of_an_optional_topic_is_ranked(log: InterviewLog) -> None:
    clarify = ask("size", clarifies=True)
    policy = AlarmPolicy(topics=())
    questions = (ask("colour"), ask("size"), clarify)
    assert step(log, policy, questions=questions) == Ask(
        (ask("colour"), ask("size")), mandatory=False
    )
    log = contradicted(log, "size")
    assert step(log, policy, questions=questions) == Ask((ask("colour"), clarify), mandatory=False)


@pytest.mark.parametrize("state", [State.UNKNOWN, State.DECLINED, State.REPORTED])
def test_clarification_is_asked_once(log: InterviewLog, state: State) -> None:
    clarify = ask("start", clarifies=True)
    log = record(contradicted(log, "start"), clarify, state)
    end = step(log, AlarmPolicy(topics=("start",)), questions=(ask("start"), clarify))
    assert isinstance(end, End)
    assert [item.state for item in end.open_mandatory] == [State.CONTRADICTORY]


def test_declined_topic_is_not_clarified(log: InterviewLog) -> None:
    log = record(log, ask("start"), State.DECLINED)
    log = said(said(log, "start", "x", origin="form-1"), "start", "y", origin="form-2")
    end = step(log, AlarmPolicy(), questions=(ask("start", clarifies=True),))
    assert isinstance(end, End)


def test_question_is_not_repeated_if_the_answer_was_about_another_topic(log: InterviewLog) -> None:
    log = said(log, "weather", "sunny", question=ask("alarm").ref)
    assert step(log) == Ask((ask("start"),), mandatory=True)


def test_same_log_leads_to_the_same_step(log: InterviewLog) -> None:
    log = record(log, ask("alarm"), State.DECLINED)
    assert step(log) == step(InterviewLog.from_json(log.to_json()))


@pytest.mark.parametrize("budget", [-1, True, 1.0, None])
def test_invalid_budget(log: InterviewLog, budget: Any) -> None:
    with pytest.raises(ValueError, match="budget"):
        step(log, budget=budget)


def test_question_appears_once(log: InterviewLog) -> None:
    with pytest.raises(ValueError, match="twice"):
        step(log, questions=(ask("size"), Question(ask("size").ref, "start")))


@pytest.mark.parametrize("topics", [("start", "start"), "size", ("Not a name",)])
def test_invalid_mandatory_topics(log: InterviewLog, topics: Any) -> None:
    with pytest.raises(ValueError, match="mandatory"):
        step(log, AlarmPolicy(topics=topics))


@pytest.mark.parametrize("answer", [None, "yes", 1])
def test_permission_has_to_be_explicit(log: InterviewLog, answer: Any) -> None:
    class Careless(AlarmPolicy):
        def permits(self, question: Question, state: InterviewState) -> bool:
            return answer  # type: ignore[no-any-return]

    with pytest.raises(ValueError, match="permits"):
        step(log, Careless())


def test_halt_has_to_be_explicit(log: InterviewLog) -> None:
    class Careless(AlarmPolicy):
        def halt(self, state: InterviewState) -> Any:
            return False

    with pytest.raises(ValueError, match="halt"):
        step(log, Careless())


@pytest.mark.parametrize(
    ("kind", "reason"),
    [(EndKind.BUDGET, "x"), (EndKind.NO_QUESTION, "x"), (EndKind.STOPPED, ""), ("stopped", "x")],
)
def test_invalid_halt(kind: Any, reason: str) -> None:
    with pytest.raises(ValueError):
        Halt(kind, reason)


@pytest.mark.parametrize("fields", [{"ref": "ask@1"}, {"topic": "Not a name"}, {"clarifies": "no"}])
def test_invalid_question(fields: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        Question(**{"ref": Reference("ask", 1), "topic": "size", **fields})
