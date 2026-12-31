# bb-research-bench

Intervals and paired comparisons for AI benchmarks.

The package contains the Wilson interval of a proportion and the paired comparison of two methods with a bootstrap over groups. It also loads approved strategies and runs them on all cases of a partition. The isolated scorer and the resource protocol will follow. The package depends on `bb-research-contracts` and contains no domain labels and no thresholds.

```python
from bb_bench import Score, paired_difference, wilson_interval

print(wilson_interval(44, 49))

# Two questions about the same image are not independent, so they share a group.
old = [Score("q1", "image-1", 0), Score("q2", "image-1", 1), Score("q3", "image-2", 0)]
new = [Score("q1", "image-1", 1), Score("q2", "image-1", 1), Score("q3", "image-2", 1)]
result = paired_difference(old, new, higher_is_better=True)
print(result.difference, result.low, result.high, result.groups)
```

By default every group counts equally. `Weighting.CASES` lets every case count equally, and the result names the choice. A comparison with unpaired cases, differing groups or fewer than two groups raises a `ValueError`.

Strategies come from installed packages with an entry point in the group `bb_research.strategies.v1`. `load_strategies` compares every installed entry with the approved catalogue before it imports anything. An unknown or duplicate entry stops the run.

```python
from bb_bench import ApprovedStrategy, load_strategies

approved = [ApprovedStrategy("my-lab", "0.1.0", "files", component)]
factory = load_strategies(approved, [component])[component.ref]
```

Here, `component` is the `ComponentSpec` of the strategy. The caller creates the object from the returned class or factory.

`execute` runs one `RunSpec` of a resolved study. A strategy gets the input of a case and a seed, and never a label or a group.

```python
from bb_bench import Answer, Case, RunRecord, execute


class Latest:
    def predict(self, data, *, seed):
        return Answer(max(data["versions"]))


cases = [
    Case.from_record(record, id_field="key", group_field="family", inputs=["versions"])
    for record in records
]
record = execute(
    RunRecord.draft(run, "test", at),
    Latest,
    cases,
    configuration=configuration,
    split=split,
    environment=environment,
    root=Path("runs"),
)
```

A failed case stays in `predictions.jsonl` with a reason code. The network is blocked for Python sockets unless the study enables it. Native libraries and child processes are not covered, so untrusted methods need a container.

Versions below 1.0 may change an interface with each minor version.
