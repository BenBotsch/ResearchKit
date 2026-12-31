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

## Clock and mini datasets

`FakeClock` replaces the argument `clock` of `execute` and `score`. `grouped_questions` and `rare_events` return small datasets with manifest, split, cases, labels and training data. All records are constructed and stand in the source code. They say nothing about the quality of a method.

Protected test cases never belong in this package. [ADR-020](https://github.com/BenBotsch/ResearchKit/blob/develop/docs/adr/ADR-020-testkit.md) explains the choices and limits.
