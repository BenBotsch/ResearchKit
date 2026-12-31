"""Command line for one local workflow.

Exit codes: 0 for success, 1 for an error or a failed run, 2 for wrong arguments and 3 for
runs that cannot be compared.
"""

import argparse
import sqlite3
import sys
from collections.abc import Sequence
from pathlib import Path

from bb_contracts import Reference

from bb_bench.comparison import compare
from bb_bench.lab import load_lab
from bb_bench.report import render_report, summary
from bb_bench.runs import ComparisonBlockedError, RunRecord, RunState, replace_file
from bb_bench.scorer import read_predictions, read_scores
from bb_bench.workflow import (
    check_study,
    find_run,
    read_plan,
    run_study,
    unchecked_components,
)

REPORT_FILE = "report.md"

_ERROR, _BLOCKED, _INTERRUPTED = 1, 3, 130


def main(arguments: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    options = _parser().parse_args(arguments)
    try:
        code: int = options.command(options)
    except ComparisonBlockedError as error:
        print("the runs cannot be compared", file=sys.stderr)
        for difference in error.differences:
            print(f"- {difference}", file=sys.stderr)
        return _BLOCKED
    except (ValueError, OSError, RuntimeError, ImportError, sqlite3.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return _ERROR
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return _INTERRUPTED
    return code


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="research", description="Run and compare local studies.")
    commands = parser.add_subparsers(required=True, metavar="COMMAND")
    lab_help = "lab that knows the references of the study, for example my_lab.bootstrap:LAB"
    runs_help = "folder for all runs and the database (default: runs)"

    validate = commands.add_parser("validate", help="check a study without executing it")
    validate.add_argument("study", type=Path)
    validate.add_argument("--lab", help=f"{lab_help}. Without it only the form is checked")
    validate.set_defaults(command=_validate)

    run = commands.add_parser("run", help="execute, score and store the open runs of a study")
    run.add_argument("study", type=Path)
    run.add_argument("--lab", required=True, help=lab_help)
    run.add_argument("--runs", type=Path, default=Path("runs"), help=runs_help)
    run.add_argument("--offline", action="store_true", help="refuse a study that uses the network")
    run.add_argument("--retry", action="store_true", help="repeat failed and cancelled runs")
    run.set_defaults(command=_run)

    comparison = commands.add_parser("compare", help="compare two scored runs")
    comparison.add_argument("baseline", metavar="A", help="ID of the baseline run")
    comparison.add_argument("candidate", metavar="B", help="ID of the candidate run")
    comparison.add_argument("--runs", type=Path, default=Path("runs"), help=runs_help)
    comparison.add_argument(
        "--metric",
        type=Reference.parse,
        help="metric such as accuracy@1, required if the protocol has several",
    )
    comparison.add_argument("--seed", type=int, default=0, help="seed of the bootstrap")
    comparison.add_argument("--draws", type=int, default=2000, help="number of bootstrap samples")
    comparison.add_argument("--lab", help="lab with additional aggregations")
    comparison.add_argument(
        "--out", type=Path, help="new folder for the report (default: comparisons/A--B)"
    )
    comparison.set_defaults(command=_compare)
    return parser


def _validate(options: argparse.Namespace) -> int:
    plan = read_plan(options.study)
    if options.lab is None:
        print(f"the form of {plan.study_id} is valid, its references need --lab to be checked")
        return 0
    lab = load_lab(options.lab)
    study = check_study(plan, lab)
    for reference in unchecked_components(plan, lab):
        print(f"the lab names no files for {reference}, so its digest was not checked")
    print(f"{plan.study_id} is valid and leads to {len(study.runs)} runs")
    for run in study.runs:
        print(run.id)
    return 0


def _run(options: argparse.Namespace) -> int:
    plan = read_plan(options.study)
    records = run_study(
        plan, options.lab, options.runs, offline=options.offline, retry=options.retry
    )
    for record in records:
        print(f"{record.run.id} {_state(options.runs / record.run.id.value, record)}")
    unfinished = {RunState.FAILED, RunState.CANCELLED}
    return _ERROR if any(record.state in unfinished for record in records) else 0


def _state(folder: Path, record: RunRecord) -> str:
    if record.reason_code is not None:
        return f"{record.state} {record.reason_code}"
    if record.grades_digest is None:
        return str(record.state)
    values = [
        f"{score.metric_ref}={score.reason_code if score.estimate is None else score.estimate}"
        for score in read_scores(folder)
        if score.stratum is None
    ]
    return " ".join([str(record.state), *values])


def _compare(options: argparse.Namespace) -> int:
    baseline = find_run(options.runs, options.baseline)
    candidate = find_run(options.runs, options.candidate)
    metric = options.metric
    if metric is None:
        metrics = [item.ref for item in baseline.protocol.metric_specs]
        if len(metrics) > 1:
            raise ValueError(f"choose one --metric of {', '.join(map(str, metrics))}")
        metric = metrics[0]
    aggregations = None if options.lab is None else load_lab(options.lab).aggregations
    result = compare(
        baseline.folder,
        candidate.folder,
        protocol=baseline.protocol,
        metric=metric,
        aggregations=aggregations,
        seed=options.seed,
        draws=options.draws,
    )
    predictions = [read_predictions(run.folder, run.record) for run in (baseline, candidate)]
    report = render_report(result, *predictions)

    folder = options.out or Path("comparisons") / f"{options.baseline}--{options.candidate}"
    try:
        folder.mkdir(parents=True)
    except FileExistsError as error:
        raise FileExistsError(f"{folder} already exists, choose another one with --out") from error
    result.write(folder)
    replace_file(folder / REPORT_FILE, report.encode())
    print("\n".join([*summary(result), f"report {folder / REPORT_FILE}"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
