"""Rules of a lab that are evaluated before any optimisation.

The lab decides what is mandatory, what may be asked and when to stop. This module only applies
these rules in a fixed order and removes the questions that were already settled.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from bb_contracts import Reference

from bb_interview.log import InterviewLog, State, _name
from bb_interview.projection import InterviewState, TopicState, project

_SETTLED = frozenset({State.REPORTED, State.DENIED, State.VERIFIED})


@dataclass(frozen=True, slots=True)
class Question:
    """Question that a lab can ask. The lab keeps its text under the same reference.

    Attributes:
        ref: Name and version of the question.
        topic: Fact that it asks for.
        clarifies: Whether it only serves to resolve a contradiction about the topic.
    """

    ref: Reference
    topic: str
    clarifies: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.ref, Reference):
            raise ValueError("ref is not a Reference")
        _name(self.topic, "topic")
        if not isinstance(self.clarifies, bool):
            raise ValueError("clarifies is not a bool")


class EndKind(StrEnum):
    """Why an interview ends. The lab decides about the first two."""

    ESCALATED = "escalated"
    STOPPED = "stopped"
    BUDGET = "budget"
    NO_QUESTION = "no_question"


@dataclass(frozen=True, slots=True)
class Halt:
    """Decision of a lab to end the interview.

    Attributes:
        kind: `escalated` for a handover, `stopped` for a regular end.
        reason: Name of the rule that led to the decision.
    """

    kind: EndKind
    reason: str

    def __post_init__(self) -> None:
        if self.kind not in {EndKind.ESCALATED, EndKind.STOPPED} or not isinstance(
            self.kind, EndKind
        ):
            raise ValueError(f"a policy cannot end an interview with {self.kind!r}")
        _name(self.reason, "reason")


class Policy(Protocol):
    """Port for the rules of a lab.

    Every method gets the projected state only. An exception ends the call, so a broken rule
    never leads to another question.
    """

    def halt(self, state: InterviewState) -> Halt | None:
        """Return why the interview has to end now, or `None` to continue."""
        ...

    def mandatory(self, state: InterviewState) -> Sequence[str]:
        """Return the mandatory topics in the order in which they have to be asked."""
        ...

    def permits(self, question: Question, state: InterviewState) -> bool:
        """Return whether the question may be asked."""
        ...


@dataclass(frozen=True, slots=True)
class Ask:
    """The interview continues.

    Attributes:
        questions: The one mandatory question, or all permitted questions in the order of the
            catalogue. A selection strategy may choose among these only.
        mandatory: Whether the question is mandatory.
    """

    questions: tuple[Question, ...]
    mandatory: bool


@dataclass(frozen=True, slots=True)
class End:
    """The interview is over.

    Attributes:
        kind: Why it ended.
        reason: Name of the rule of the lab, or `None` if no rule ended the interview.
        open_mandatory: Mandatory topics without a settled value. Their state tells whether they
            are unknown, declined, contradictory or were never collected.
    """

    kind: EndKind
    reason: str | None
    open_mandatory: tuple[TopicState, ...]


def next_step(
    log: InterviewLog,
    *,
    projection: Reference,
    questions: Sequence[Question],
    policy: Policy,
    budget: int,
) -> Ask | End:
    """Decide what may happen next.

    The order is fixed: stop and escalation, budget, mandatory questions, other questions.

    A question is asked at most once. An ordinary question is removed as soon as its topic has
    an entry, whatever the answer was. A clarifying question is available only while its topic is
    contradictory and nobody declined to talk about it.

    Args:
        log: Log of the interview.
        projection: Version of the projection.
        questions: Catalogue of the lab. The first suitable question of a topic is used.
        policy: Rules of the lab.
        budget: Highest number of questions. Statements that nobody asked for do not count.

    Raises:
        ValueError: If the budget, the catalogue or a decision of the policy is malformed.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError(f"the budget is not a number of questions: {budget!r}")
    if len({question.ref for question in questions}) != len(questions):
        raise ValueError("the catalogue contains a question twice")
    state = project(log, projection)

    halt = policy.halt(state)
    if halt is not None and not isinstance(halt, Halt):
        raise ValueError(f"halt returned neither a Halt nor None: {halt!r}")
    mandatory = _mandatory(policy, state)
    unsettled = tuple(item for item in mandatory if item.state not in _SETTLED)
    if halt is not None:
        return End(halt.kind, halt.reason, unsettled)
    asked = {entry.question for entry in log.entries if entry.question is not None}
    if len(asked) >= budget:
        return End(EndKind.BUDGET, None, unsettled)

    available = _available(log, state, questions, asked, policy)
    for item in unsettled:
        for question in available:
            if question.topic == item.topic:
                return Ask((question,), mandatory=True)
    if available:
        return Ask(available, mandatory=False)
    return End(EndKind.NO_QUESTION, None, unsettled)


def _mandatory(policy: Policy, state: InterviewState) -> list[TopicState]:
    topics = policy.mandatory(state)
    # A single text would otherwise be read as a list of letters.
    if isinstance(topics, str) or len(set(topics)) != len(topics):
        raise ValueError(f"mandatory did not return different topics: {topics!r}")
    for topic in topics:
        _name(topic, "mandatory topic")
    return [state.topic(topic) for topic in topics]


def _available(
    log: InterviewLog,
    state: InterviewState,
    questions: Sequence[Question],
    asked: set[Reference],
    policy: Policy,
) -> tuple[Question, ...]:
    found = []
    for question in questions:
        topic = state.topic(question.topic)
        if question.clarifies:
            declined = any(log.entries[n - 1].state is State.DECLINED for n in topic.current)
            suitable = topic.state is State.CONTRADICTORY and not declined
        else:
            suitable = not topic.current
        if not suitable or question.ref in asked:
            continue
        permitted = policy.permits(question, state)
        if not isinstance(permitted, bool):
            raise ValueError(f"permits returned no bool: {permitted!r}")
        if permitted:
            found.append(question)
    return tuple(found)
