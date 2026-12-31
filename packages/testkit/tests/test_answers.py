"""All facts, labels and rules below are invented."""

import gc
from collections.abc import Sequence
from typing import Any

import pytest
from bb_contracts import CaseId, Reference
from bb_interview import (
    PROJECTION,
    Ask,
    End,
    EndKind,
    Halt,
    InterviewLog,
    InterviewState,
    Question,
    State,
    project,
)
from bb_testkit import Fact, FakeClock, HiddenFacts, Interview, interview


def ask(topic: str) -> Question:
    return Question(Reference(f"ask-{topic}", 1), topic)


CLARIFY = Question(Reference("clarify-size", 1), "size", clarifies=True)
QUESTIONS = (ask("colour"), ask("size"), ask("weight"), ask("alarm"), CLARIFY)
LABEL = "label-of-the-case"
FACTS = HiddenFacts(
    (
        Fact.of("colour", State.REPORTED, "person-1", "hidden-colour"),
        Fact.of("size", State.REPORTED, "person-1", 3),
        Fact.of("size", State.REPORTED, "form-1", 4),
        Fact.of("weight", State.DECLINED, "person-1"),
        Fact.of("alarm", State.DENIED, "person-1", False),
    ),
    (Fact.of("size", State.REPORTED, "person-1", 4),),
)


class Rules:
    """Policy with one mandatory topic."""

    def __init__(self, *mandatory: str) -> None:
        self.topics = mandatory

    def halt(self, state: InterviewState) -> Halt | None:
        if True in state.topic("alarm").values:
            return Halt(EndKind.ESCALATED, "alarm-reported")
        return None

    def mandatory(self, state: InterviewState) -> Sequence[str]:
        return self.topics

    def permits(self, question: Question, state: InterviewState) -> bool:
        return True


def first(ask: Ask, state: InterviewState) -> Reference:
    return ask.questions[0].ref


def last(ask: Ask, state: InterviewState) -> Reference:
    return ask.questions[-1].ref


def run(**fields: Any) -> Interview:
    fields = {
        "facts": FACTS,
        "questions": QUESTIONS,
        "policy": Rules(),
        "budget": 10,
        "projection": PROJECTION,
        "choose": first,
        "clock": FakeClock(),
        **fields,
    }
    return interview(fields.pop("log", InterviewLog(CaseId("case-1"))), **fields)


def asked(result: Interview) -> list[str]:
    return list(dict.fromkeys(str(entry.question) for entry in result.log.entries))


def test_consistent_answers() -> None:
    forward, backward = run(choose=first), run(choose=last)
    assert asked(forward) != asked(backward)
    for question in QUESTIONS[:4]:
        answers = [
            [entry for entry in result.log.entries if entry.question == question.ref]
            for result in (forward, backward)
        ]
        assert answers[0] == answers[1] != []
        assert FACTS.answer(question) == FACTS.answer(question)
    assert forward.facts_digest == backward.facts_digest
    assert run() == run()


def reachable(*roots: object) -> list[object]:
    """Return the data behind the arguments of a strategy, without modules and classes."""
    found: dict[int, object] = {}
    stack = list(roots)
    while stack:
        item = stack.pop()
        if id(item) in found or isinstance(item, type) or callable(item):
            continue
        found[id(item)] = item
        stack += gc.get_referents(item)
    return list(found.values())


def test_label_not_visible() -> None:
    seen: list[str] = []

    def spy(ask: Ask, state: InterviewState) -> Reference:
        objects = reachable(ask, state)
        assert not any(isinstance(item, Fact | HiddenFacts) for item in objects)
        seen.append(" ".join(item for item in objects if isinstance(item, str)))
        return ask.questions[0].ref

    # The lab made a mistake and stored the label among the facts. Nobody asks for it.
    leaky = HiddenFacts((*FACTS.facts, Fact.of("diagnosis", State.VERIFIED, "expert-1", LABEL)))
    result = run(facts=leaky, choose=spy)
    assert len(seen) == 5
    assert not any(LABEL in text for text in seen)
    # A fact becomes visible with its answer and not before.
    assert ["hidden-colour" in text for text in seen] == [False, True, True, True, True]
    assert LABEL not in str(result.log.to_json())


def test_mandatory_question_does_not_reach_the_strategy() -> None:
    offered = []

    def record(ask: Ask, state: InterviewState) -> Reference:
        offered.append(ask.mandatory)
        return first(ask, state)

    result = run(policy=Rules("alarm"), choose=record)
    assert asked(result)[0] == "ask-alarm@1"
    assert offered == [False] * 4


def test_escalation_ends_the_interview() -> None:
    facts = HiddenFacts((Fact.of("alarm", State.REPORTED, "person-1", True),))
    result = run(facts=facts, policy=Rules("alarm", "size"))
    assert result.end.kind is EndKind.ESCALATED
    assert asked(result) == ["ask-alarm@1"]


def test_budget_counts_every_question() -> None:
    # Two facts about one topic are one answer, and a missing fact still costs a question.
    result = run(questions=(ask("size"), ask("smell"), ask("colour")), budget=2)
    assert result.end == End(EndKind.BUDGET, None, ())
    assert asked(result) == ["ask-size@1", "ask-smell@1"]
    assert len(result.log.entries) == 3
    assert run(budget=0).log.entries == ()


def test_missing_fact_is_not_invented() -> None:
    result = run(questions=(ask("smell"),))
    (entry,) = result.log.entries
    assert (entry.state, entry.value, entry.origin) == (State.NOT_COLLECTED, None, "simulator")
    assert result.end.kind is EndKind.NO_QUESTION


def test_clarification_replaces_the_contradiction() -> None:
    result = run(questions=(ask("size"), CLARIFY))
    assert result.log.entries[-1].corrects == (1, 2)
    topic = project(result.log, PROJECTION).topic("size")
    assert (topic.state, topic.values) == (State.REPORTED, (4,))


@pytest.mark.parametrize(
    ("clarifications", "state"),
    [((), State.UNKNOWN), ((Fact.of("size", State.DECLINED, "person-1"),), State.DECLINED)],
)
def test_contradiction_stays_without_a_clarification(
    clarifications: tuple[Fact, ...], state: State
) -> None:
    facts = HiddenFacts(FACTS.facts, clarifications)
    result = run(facts=facts, questions=(ask("size"), CLARIFY))
    assert (result.log.entries[-1].state, result.log.entries[-1].corrects) == (state, ())
    assert project(result.log, PROJECTION).topic("size").state is State.CONTRADICTORY


def test_opening_statement_is_kept() -> None:
    opening = Fact.of("colour", State.REPORTED, "person-1", "blue").entry(FakeClock()())
    log = InterviewLog(CaseId("case-1")).append(opening)
    result = run(log=log, budget=1)
    assert result.log.entries[0] == opening
    assert [str(entry.question) for entry in result.log.entries[1:]] == ["ask-size@1"] * 2


@pytest.mark.parametrize("ref", [Reference("ask-colour", 2), CLARIFY.ref, "ask-colour@1", None])
def test_other_question_is_refused(ref: Any) -> None:
    with pytest.raises(ValueError, match="not permitted"):
        run(choose=lambda ask, state: ref)


def test_error_of_a_strategy_is_not_hidden() -> None:
    def broken(ask: Ask, state: InterviewState) -> Reference:
        raise RuntimeError("injected")

    with pytest.raises(RuntimeError, match="injected"):
        run(choose=broken)


def test_digest_covers_every_fact() -> None:
    others = [
        HiddenFacts(FACTS.facts),
        HiddenFacts(FACTS.facts[1:], FACTS.clarifications),
        HiddenFacts(FACTS.clarifications, FACTS.facts[:2]),
        HiddenFacts(FACTS.facts[:2], FACTS.clarifications),
        HiddenFacts((Fact.of("weight", State.DECLINED, "person-1"),)),
        HiddenFacts((Fact.of("weight", State.UNKNOWN, "person-1"),)),
        HiddenFacts((Fact.of("weight", State.UNKNOWN, "person-2"),)),
        HiddenFacts((Fact.of("weight", State.REPORTED, "person-2", 1),)),
        HiddenFacts((Fact.of("weight", State.REPORTED, "person-2", 2),)),
        HiddenFacts((Fact.of("length", State.REPORTED, "person-2", 2),)),
    ]
    assert len({FACTS.digest, *(facts.digest for facts in others)}) == len(others) + 1


@pytest.mark.parametrize(
    "fields",
    [
        ("Not a name", State.UNKNOWN, "person-1"),
        ("size", State.CONTRADICTORY, "person-1"),
        ("size", State.REPORTED, "person-1"),
        ("size", State.UNKNOWN, "person-1", 3),
        ("size", State.DENIED, "person-1", True),
        ("size", State.UNKNOWN, ""),
    ],
)
def test_invalid_fact(fields: tuple[Any, ...]) -> None:
    with pytest.raises(ValueError):
        Fact.of(*fields)


def test_invalid_hidden_facts() -> None:
    with pytest.raises(ValueError, match="tuple"):
        HiddenFacts(list(FACTS.facts))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="tuple"):
        HiddenFacts((), (LABEL,))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="more than one"):
        HiddenFacts((), FACTS.clarifications * 2)
