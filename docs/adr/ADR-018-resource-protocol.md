# ADR-018 Resource protocol and time limit

Status: proposed

Date: 2026-12-31

## Context

The guide asks for a separate cold start, a fixed warm-up, equal parallelism and batch size, p50, p95, throughput, peak memory, tokens, model size and cost per successful case. It does not define percentiles, the treatment of stopped cases or a machine class. ADR-015 and ADR-016 left a hard time limit open. Python cannot interrupt a thread that computes in native code.

## Decision

- `execute` accepts the protocol of the run. The strategy then runs in its own new process, and the runner ends this process when a limit is used up. Without a protocol, the strategy runs in the calling process as before and has no limit.
- The limits come from the budget of the protocol, so they are fixed before the first result and equal for both sides. `wall_time` covers the whole run with start and training. `case_time` covers one case. Both need the unit `s`.
- A stopped case gets `resource_timeout`, and a process that ends by itself leads to the new reason `strategy_crashed`. Each case has one attempt. A new process prepares the strategy again for the next case.
- When `wall_time` is used up, all remaining cases get `resource_timeout` and stay in the denominator. The run fails only if the first preparation did not succeed.
- `execute` stores `resources.json` if a `Measurement` is given. It names the machine class with system, processor, number of processors, memory and accelerators. The caller names the class and the accelerators.
- The warm-up consists of named cases from other partitions, because a cache could answer an evaluated case faster the second time. The cold start is the import and creation of the strategy plus the first call of the warm-up. The training is listed on its own.
- Cases run one after the other. Batch size and parallelism are therefore always one, and the file says so.
- `Timed` wraps a strategy and leaves its code unchanged. The clock starts and stops only after the device has finished its work. The device is a port, because the package has no GPU library.
- Percentiles use the nearest rank over all planned cases. A stopped, crashed or never started case counts as slower than all others. If the rank falls on such a case, the value is missing with the reason `time_unknown`. A case that raised an error by itself counts with its time.
- A missing value has a reason and is never zero. Video memory is `not_applicable` if the run declares no accelerator. A peak is missing with `process_interrupted` if a process ended early, because its last values are unknown.
- Tokens come from the optional field `usage` of an answer. Prices come from the caller with their source. Costs cover the evaluated cases without cold start and training, and they are stored as decimal text.
- `cost_per_answered_case` divides by the answered cases, because the runner does not know which answers are correct.
- `compare_resources` refuses runs with a different machine class, warm-up, protocol, split, partition or set of cases. A different accelerator on the same machine, environment or price is named in the result.

## Alternatives

A limit inside the process through a signal or a second thread would not stop native code. A process for each case would isolate more, but it would load every model again and again. Leaving out stopped cases would make a slow method look faster. A default process for all runs would refuse strategies from a notebook or a local function, so the protocol switches it on.

## Consequences

The factory of a strategy, its training cases and the factory of the device have to be importable from a module. A script needs `if __name__ == "__main__":`, because the new process imports it.

A time limit makes a result depend on the machine. A repeated run on a slower machine can lose cases that passed before. A strategy that keeps a state between cases loses it after a stopped case, and the warm-up may change it.

The runner ends only the process of the strategy and not the processes that the strategy has started. Their memory is not counted either. If the runner itself is ended by force, no limit applies any more. The process of the strategy then ends only after its current case, and a case that never returns keeps it alive. On Linux and Windows the peak memory is that of the operating system for the whole process, including the training. Other systems report `not_measured`.

The runner cannot notice an accelerator that the caller did not declare. The cold start does not clear the file cache of the operating system. Modules that the calling script imports at its top are loaded before the clock starts.

With fewer than 20 cases, p95 is the slowest case. The file has no interval for its values, and repeated runs are needed to judge a small difference. Metrics of the protocol such as a latency still have the reason `not_measured` in `scores.jsonl`, because the scorer reads no resources.

## Origin

The choices were made during RK-02-05. They need the confirmation of the maintainer.
