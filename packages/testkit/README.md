# bb-research-testkit

Test tools for consumers of ResearchKit. The package is used in the tests of a lab and needs no particular test framework. It has not been published.

## Contract tests

A lab inherits the tests and says what they apply to. pytest collects the subclass if its name starts with `Test`.

```python
from bb_testkit import StrategyContract

from my_lab.strategies import Keyword


class TestKeyword(StrategyContract):
    inputs = [{"question": "What is 2 plus 3?"}, {"question": ""}]

    def factory(self):
        return Keyword
```

`StrategyContract` checks that another process can import the factory, that every input leads to an answer or an abstention without the network and that neither a second run nor another order of the cases changes a result.

`LabContract` needs the attributes `lab` and `study`. It checks the digests and references of the study, the cases, labels and training data against the split, the graders against the protocol and the strategies of all variants. It reads the labels, so it is meant for constructed or public data and not for a protected holdout.

## Faults

`functools.partial(Faulty, create, Fault.TIMEOUT, inputs)` is a factory that fails for the given inputs. The faults are an error, a timeout, a hang, a lack of memory, a crash and an invalid output. `Fault.HANG` and `Fault.CRASH` need a run that gets the protocol, because only such a run has its own process.

`damage_file` changes one byte of a file, and `with_version` gives a document another `schema_version`.

## Simulated interviews

`interview` lets a strategy question a simulated person. All strategies get the same `HiddenFacts`, the same rules and the same budget.

```python
from bb_contracts import CaseId, Reference
from bb_interview import PROJECTION, InterviewLog, Question, State
from bb_testkit import Fact, FakeClock, HiddenFacts, interview


class NoRules:
    def halt(self, state):
        return None

    def mandatory(self, state):
        return ["delivery_date"]

    def permits(self, question, state):
        return True


facts = HiddenFacts(
    (
        Fact.of("price", State.REPORTED, "buyer", "200 EUR"),
        Fact.of("delivery_date", State.UNKNOWN, "buyer"),
    )
)
result = interview(
    InterviewLog(CaseId("sale-1")),
    facts=facts,
    questions=[
        Question(Reference("ask-price", 1), "price"),
        Question(Reference("ask-delivery-date", 1), "delivery_date"),
        Question(Reference("ask-defect", 1), "defect"),
    ],
    policy=NoRules(),
    budget=3,
    projection=PROJECTION,
    choose=lambda ask, state: ask.questions[0].ref,
    clock=FakeClock(),
)
print([(entry.topic, entry.state.value) for entry in result.log.entries])
# [('delivery_date', 'unknown'), ('price', 'reported'), ('defect', 'not_collected')]
print(result.end.kind, [item.topic for item in result.end.open_mandatory])
# budget ['delivery_date']
```

The strategy is the function `choose`. It gets the permitted questions and the state after the answers so far, and never the facts. The same question always leads to the same answer. Several facts about one topic are given together, and a topic without a fact is recorded as `not_collected`. An answer to a clarifying question comes from `clarifications`. `facts_digest` of the result shows whether two strategies had the same facts.

A reference label must not be one of the facts, because the package cannot recognise it. [ADR-026](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-026-answer-simulator.md) explains the choices and limits.

## Clock and mini datasets

`FakeClock` replaces the argument `clock` of `execute` and `score`. `grouped_questions` and `rare_events` return small datasets with manifest, split, cases, labels and training data. All records are constructed and stand in the source code. They say nothing about the quality of a method.

Protected test cases never belong in this package. [ADR-020](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-020-testkit.md) explains the choices and limits.
