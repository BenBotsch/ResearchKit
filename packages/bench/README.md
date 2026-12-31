# bb-research-bench

Intervals and paired comparisons for AI benchmarks.

The package contains the Wilson interval of a proportion and the paired comparison of two methods with a bootstrap over groups. It also loads approved strategies and runs them on all cases of a partition. A separate scorer compares the answers with the labels, and two scored runs can be compared with each other. A run can have time limits, and its time, memory and cost can be measured. The package depends on `bb-research-contracts` and contains no domain labels and no thresholds.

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

With `protocol`, the strategy runs in its own process. `execute` stops this process when the budget `wall_time` of the run or `case_time` of a case is used up. `measurement` also stores `resources.json`.

```python
from bb_bench import Measurement, compare_resources, current_machine

if __name__ == "__main__":
    measurement = Measurement(current_machine("workstation-cpu"), warmup=training_cases[:3])
    execute(..., protocol=protocol, measurement=measurement)

    result = compare_resources(Path("runs/first.s17.a1"), Path("runs/second.s17.a1"))
    print(result.changes["latency_p95"].ratio)
```

The factory of the strategy has to be importable, so a lambda is refused. The warm-up needs cases of another partition. The file contains cold start, p50, p95, throughput, peak memory, tokens, model size and cost. A missing value has a reason, for example `not_applicable` for the video memory of a run without a GPU. A stopped case counts as slower than all others. `compare_resources` refuses runs from different machine classes.

A GPU needs a small class with `synchronize` and `peak_memory`, because the package has no GPU library. For PyTorch, they call `torch.cuda.synchronize` and `torch.cuda.max_memory_reserved`. An answer can report its tokens through `usage`.

`score` compares the stored predictions with the labels. It needs its own process and reads the labels only after the predictions turned out to be final and unchanged.

```python
from bb_bench import Grader, Label, score


def labels():
    return [Label(CaseId(r["key"]), GroupId(r["family"]), r["label"]) for r in read_labels()]


scores = score(
    Path("runs/lex-time-001.hybrid.s17.a1"),
    labels,
    protocol=protocol,
    split=split,
    graders={accuracy.ref: Grader(lambda answer, label: answer == label, missing=0)},
)
```

`scores.jsonl` contains the coverage and two values for each metric, one for all planned cases and one for the answered cases. For a real holdout, the strategy runs as a user who cannot read the labels. `execute(..., unreadable=[path])` refuses to start if it can.

The scorer also stores `grades.jsonl` with the grade of every case. This file is as confidential as the labels of a holdout.

`compare` reads the files of two scored runs. The bootstrap draws the same groups for both.

```python
from bb_bench import compare

result = compare(
    Path("runs/lex-time-001.latest.s17.a1"),
    Path("runs/lex-time-001.temporal.s17.a1"),
    protocol=protocol,
    metric=accuracy.ref,
    seed=17,
)
print(result.difference, result.interval, result.groups, result.better)
result.write(Path("reports/lex-time-001"))
```

Runs with a different protocol, split, partition, case or group raise a `ComparisonBlockedError` that lists every difference. With fewer than two groups, the result has no interval and names the reason. A metric with the aggregation `pr-auc` is computed again on each draw from pairs of confidence and truth. `Blocks` keeps neighbouring groups together if they depend on each other in time. `mcnemar` and `holm` cover independent binary results and several planned comparisons.

## Command line

`research` connects these steps for a local study.

```sh
research validate study.json --lab my_lab.bootstrap:LAB
research run study.json --lab my_lab.bootstrap:LAB --offline
research compare lex-time-001.latest.s17.a1 lex-time-001.temporal.s17.a1
```

A `Lab` names everything that a study only refers to, such as the catalogue, the functions for cases and labels and the graders. It is code, so the operator names it and a study cannot choose it. The [reference experiment](https://github.com/BenBotsch/ResearchKit/tree/develop/examples/reference_experiment) contains a complete example.

`run` can be repeated. It keeps scored runs, and `--retry` starts a new attempt for failed ones. All finished runs are also listed in `runs/research.sqlite3`. Strategies and scorer use two processes of the same user, so the command does not protect a real holdout. `compare` ends with the exit code 3 and a list of differences if the runs do not fit together.

Versions below 1.0 may change an interface with each minor version.
