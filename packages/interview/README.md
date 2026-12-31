# bb-research-interview

Interview log of ResearchKit with a versioned projection of its state, a port for the rules of a lab and a ranking of the permitted questions. The package has not been published.

```python
from datetime import UTC, datetime

from bb_contracts import CaseId, Reference, Timestamp
from bb_interview import PROJECTION, Entry, InterviewLog, State, project


def answer(value, minute, corrects=()):
    return Entry.of(
        topic="contract_date",
        question=Reference("ask-contract-date", 1),
        state=State.REPORTED,
        value=value,
        origin="buyer",
        recorded_at=Timestamp(datetime(2026, 3, 9, 8, minute, tzinfo=UTC)),
        corrects=corrects,
    )


log = InterviewLog(CaseId("sale-1")).append(answer("2024-01-03", 0)).append(answer("2024-01-05", 1))
print(project(log, PROJECTION).topic("contract_date").state)  # contradictory

log = log.append(answer("2024-01-05", 2, corrects=(1,)))
print(project(log, PROJECTION).topic("contract_date").values)  # ('2024-01-05',)
print(len(log.entries))  # 3
```

The log only grows. `append` returns a new log and never changes an older entry. A second value contradicts the first one until an entry names it in `corrects`. The number of an entry is its position, starting with 1.

| State | Value | Recorded or derived |
|---|---|---|
| `reported` | any JSON value except `null` | recorded |
| `denied` | `false` | recorded |
| `verified` | any JSON value except `null` | recorded |
| `unknown`, `declined` | none | recorded |
| `not_collected` | none | recorded, or derived for a topic without an entry |
| `contradictory` | at least two different values | derived only |

`project` needs the version of its rules, so a study can fix it. The result names this version and the digest of the log. The package does not decide which topic is mandatory, which source is more reliable or when an interview ends. These rules belong to the lab.

## Rules of a lab

The lab implements `Policy`, and `next_step` applies it before any ranking. This example continues the one above.

```python
from bb_interview import EndKind, Halt, Question, next_step

QUESTIONS = [
    Question(Reference("ask-price", 1), "price"),
    Question(Reference("ask-delivery-date", 1), "delivery_date"),
]


class SalePolicy:
    def halt(self, state):
        if state.topic("delivery_date").state is State.REPORTED:
            return Halt(EndKind.STOPPED, "delivery-date-known")
        return None

    def mandatory(self, state):
        return ["contract_date", "delivery_date"]

    def permits(self, question, state):
        return True


step = next_step(log, projection=PROJECTION, questions=QUESTIONS, policy=SalePolicy(), budget=5)
print(step.mandatory, step.questions[0].topic)  # True delivery_date

end = next_step(log, projection=PROJECTION, questions=QUESTIONS, policy=SalePolicy(), budget=1)
print(end.kind, [item.topic for item in end.open_mandatory])  # budget ['delivery_date']
```

The order is fixed: stop and escalation, budget, mandatory questions, other questions. The result is `Ask` or `End`. A mandatory question is returned alone. Otherwise `Ask` contains every permitted question, and a selection strategy may choose among these only.

- A question is asked at most once. An ordinary question is also removed when its topic has any entry, for example `declined` or `unknown`.
- A question with `clarifies=True` is available only while its topic is contradictory and nobody declined to talk about it.
- The budget counts the questions in the log. Statements that nobody asked for are free.
- `End` lists every mandatory topic that is not reported, denied or verified, together with its state.

An exception in a rule ends the call. The lab must treat it as a failure and must not continue the interview.

## Order of the permitted questions

`rank` orders what `next_step` permits. The numbers in this example are invented.

```python
from bb_contracts import GroupId
from bb_interview import Ask, Forecast, Preferences, Rating, Simulator, Weights, rank

PRICE, DATE = QUESTIONS
preferences = Preferences(
    priority=(PRICE.ref, DATE.ref),
    ratings={
        PRICE.ref: Rating(relevance=0.5, effort=0.8, sensitivity=0.2),
        DATE.ref: Rating(relevance=0.5, effort=0.1, sensitivity=0.2),
    },
    weights=Weights(gain=1, relevance=0, effort=0.2, sensitivity=0),
)
simulator = Simulator(Reference("sale-simulator", 1))
targets = ("old-rule", "new-rule")
forecasts = {
    # One row per answer and one number per target.
    PRICE.ref: Forecast(simulator, targets, ((9, 1), (1, 9))),
    DATE.ref: Forecast(simulator, targets, ((8, 1), (1, 8), (1, 1))),
}
ask = Ask((PRICE, DATE), mandatory=False)

ranking = rank(ask, group=GroupId("sale-1"), preferences=preferences, forecasts=forecasts)
for item in ranking.questions:
    print(item.question.topic, round(item.gain, 2), round(item.utility, 2))
# delivery_date 0.45 0.43
# price 0.53 0.37

ranking = rank(ask, group=GroupId("sale-1"), preferences=preferences, forecasts={})
print(ranking.basis, ranking.questions[0].question.topic)  # priority price
```

The utility adds the weighted information gain and relevance and subtracts the weighted effort and sensitivity. A forecast is the joint distribution of answer and target for the existing evidence, given as counts or probabilities. The lab estimates it.

- The utility is used only if every permitted question has a forecast. Otherwise the priority list decides about all of them.
- A forecast names its origin. `TrainingCases` accepts only groups of the partition `train`, and `rank` refuses a forecast that was estimated from the group of the interviewed case. `Simulator` names a documented simulator.
- A mandatory question is returned unchanged.

The package checks the named origin. It cannot check whether the numbers were really calculated from these cases.

A log contains the answers themselves. It is therefore as confidential as the interview, and `origin` must not reveal a person. [ADR-023](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-023-interview-log.md) explains the log and its limits, and [ADR-024](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-024-interview-policy.md) the rules. [ADR-025](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-025-question-selection.md) describes the ranking.
