# bb-research-interview

Interview log of ResearchKit with a versioned projection of its state. The package has not been published.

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

A log contains the answers themselves. It is therefore as confidential as the interview, and `origin` must not reveal a person. [ADR-023](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-023-interview-log.md) explains the choices and limits.
