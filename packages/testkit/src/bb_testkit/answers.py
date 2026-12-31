"""Simulated interviews in which every strategy asks for the same hidden facts.

The strategy never gets the facts or this simulator. It only chooses among the questions that
the policy of the lab permits, and it sees the state that follows from the answers so far.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol, Self

from bb_contracts import Digest, Reference, Timestamp, canonical_json, digest_of
from bb_interview import (
    Ask,
    End,
    Entry,
    InterviewLog,
    InterviewState,
    Policy,
    Question,
    State,
    next_step,
    project,
)

_ORIGIN = "simulator"
_ANY_TIME = Timestamp(datetime(2026, 1, 1, tzinfo=UTC))


@dataclass(frozen=True, slots=True)
class Fact:
    """Frozen answer about one topic. The fields have the same rules as those of an `Entry`."""

    topic: str
    state: State
    origin: str
    value_json: str | None = None

    def __post_init__(self) -> None:
        self.entry(_ANY_TIME)

    @classmethod
    def of(cls, topic: str, state: State, origin: str, value: object = None) -> Self:
        """Create a fact from a JSON value.

        Raises:
            ValueError: If a field is malformed or the state does not fit the value.
        """
        return cls(topic, state, origin, None if value is None else canonical_json(value).decode())

    def entry(
        self, at: Timestamp, question: Reference | None = None, corrects: tuple[int, ...] = ()
    ) -> Entry:
        """Return the entry for the log."""
        return Entry(self.topic, self.state, self.value_json, self.origin, at, question, corrects)


@dataclass(frozen=True, slots=True)
class HiddenFacts:
    """Everything that the simulated person can answer about one case.

    A reference label does not belong here, because every fact can become an answer. The lab
    also leaves out what was not known yet at the time of the interview.

    Attributes:
        facts: Answers to ordinary questions. Several facts about one topic are given together
            and may contradict each other.
        clarifications: Answers to clarifying questions, at most one per topic.
    """

    facts: tuple[Fact, ...]
    clarifications: tuple[Fact, ...] = ()

    def __post_init__(self) -> None:
        for facts in (self.facts, self.clarifications):
            if not isinstance(facts, tuple) or not all(isinstance(fact, Fact) for fact in facts):
                raise ValueError("hidden facts need a tuple of Fact")
        if len({fact.topic for fact in self.clarifications}) != len(self.clarifications):
            raise ValueError("a topic has more than one clarification")

    @property
    def digest(self) -> Digest:
        """Fingerprint that shows whether two interviews used the same facts."""
        return digest_of(
            {
                "facts": [_content(fact) for fact in self.facts],
                "clarifications": [_content(fact) for fact in self.clarifications],
            }
        )

    def answer(self, question: Question) -> tuple[Fact, ...]:
        """Return the answer, which depends on nothing but the question.

        Without a fact, an ordinary question leads to `not_collected` and a clarifying one to
        `unknown`.
        """
        source = self.clarifications if question.clarifies else self.facts
        found = tuple(fact for fact in source if fact.topic == question.topic)
        missing = State.UNKNOWN if question.clarifies else State.NOT_COLLECTED
        return found or (Fact(question.topic, missing, _ORIGIN),)


class Choose(Protocol):
    """Port for the strategy that is compared."""

    def __call__(self, ask: Ask, state: InterviewState) -> Reference:
        """Return one of the permitted questions."""
        ...


@dataclass(frozen=True, slots=True)
class Interview:
    """Finished interview.

    Attributes:
        log: Every question and answer.
        end: Why the interview ended and which mandatory facts are open.
        facts_digest: Digest of the hidden facts. Compared strategies need the same one.
    """

    log: InterviewLog
    end: End
    facts_digest: Digest


def interview(  # noqa: PLR0913
    log: InterviewLog,
    *,
    facts: HiddenFacts,
    questions: Sequence[Question],
    policy: Policy,
    budget: int,
    projection: Reference,
    choose: Choose,
    clock: Callable[[], Timestamp],
) -> Interview:
    """Interview the simulated person until the policy, the budget or the catalogue ends it.

    A mandatory question is asked without the strategy. An error of the strategy or of the
    policy ends the call.

    Args:
        log: Log to start with. It is empty or contains what is known before the first question.
        facts: Hidden facts of the case.
        questions: Catalogue of the lab.
        policy: Rules of the lab.
        budget: Highest number of questions.
        projection: Version of the projection.
        choose: Strategy.
        clock: Time of an answer. A fixed clock makes the log reproducible.

    Raises:
        ValueError: If the strategy chooses a question that is not permitted.
    """
    while True:
        step = next_step(
            log, projection=projection, questions=questions, policy=policy, budget=budget
        )
        if isinstance(step, End):
            return Interview(log, step, facts.digest)
        state = project(log, projection)
        question = step.questions[0] if step.mandatory else _chosen(step, choose(step, state))
        current = state.topic(question.topic).current
        at = clock()
        for fact in facts.answer(question):
            # A clarification with a value replaces the statements that it is about. An ordinary
            # question is asked only if there are none.
            replaced = () if fact.value_json is None else current
            log = log.append(fact.entry(at, question.ref, replaced))


def _chosen(ask: Ask, ref: Reference) -> Question:
    for question in ask.questions:
        if question.ref == ref:
            return question
    raise ValueError(f"the strategy chose a question that is not permitted: {ref!r}")


def _content(fact: Fact) -> list[str | None]:
    return [fact.topic, fact.state.value, fact.origin, fact.value_json]
