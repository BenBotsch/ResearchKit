"""Use cases behind the command line."""

import json
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from dataclasses import dataclass, replace
from hashlib import sha256
from multiprocessing import get_context
from pathlib import Path

from bb_contracts import (
    Digest,
    GroupId,
    Network,
    Protocol,
    Reference,
    ResolvedStudy,
    RunId,
    RunSpec,
    SplitManifest,
    StudyPlan,
    Variant,
    parse_json,
    resolve,
)

from bb_bench.environment import current_environment, digest_files
from bb_bench.lab import Lab, load_lab
from bb_bench.runner import CONFIGURATION_FILE, execute, now
from bb_bench.runs import SCORED_STATES, RunRecord, RunState
from bb_bench.scorer import read_predictions, score
from bb_bench.store import add_run, open_store
from bb_bench.strategy import Strategy

STORE_FILE = "research.sqlite3"

_USE = "evaluation"


def read_plan(path: Path) -> StudyPlan:
    """Read a study plan from strict JSON.

    Raises:
        ValueError: If the text is no strict JSON or no study plan.
        OSError: If the file cannot be read.
    """
    return StudyPlan.from_json(parse_json(path.read_bytes()))


def check_study(plan: StudyPlan, lab: Lab, *, offline: bool = False) -> ResolvedStudy:
    """Resolve a study and compare the files of the lab with their manifests.

    No strategy is imported and no label is interpreted.

    Args:
        plan: Study.
        lab: Lab that knows the references of the study.
        offline: Refuse a study that enables the network.

    Raises:
        ValueError: If the study cannot run in this form.
        OSError: If a file cannot be read.
    """
    if offline and plan.network is not Network.DISABLED:
        raise ValueError("the study enables the network, so it cannot run offline")
    environment = current_environment(lab.environment, lab.lockfile)
    study = resolve(plan, lab.catalogue, environment, use=_USE)
    if lab.partition not in {item.name for item in lab.catalogue.splits[plan.split].partitions}:
        raise ValueError(f"{plan.split} has no partition {lab.partition!r}")
    if plan.dataset not in lab.files:
        raise ValueError(f"the lab names no files for {plan.dataset}")
    expected = {plan.dataset: lab.catalogue.datasets[plan.dataset].sha256}
    for reference in _components(plan):
        expected[reference] = lab.catalogue.components[reference].digest
    changed = [
        str(reference)
        for reference, digest in expected.items()
        if reference in lab.files and digest_files(lab.files[reference]) != digest
    ]
    if changed:
        raise ValueError(f"the files do not match the digests of {', '.join(changed)}")
    return study


def unchecked_components(plan: StudyPlan, lab: Lab) -> list[Reference]:
    """Return the components whose files the lab does not name."""
    return [reference for reference in _components(plan) if reference not in lab.files]


def run_study(
    plan: StudyPlan, lab_name: str, root: Path, *, offline: bool = False, retry: bool = False
) -> list[RunRecord]:
    """Execute, score and store all runs of a study that are not finished yet.

    This process executes the strategies, and a second one reads the labels. Both run as the
    same user.

    Args:
        plan: Study.
        lab_name: Lab as expected by `load_lab`.
        root: Folder for all runs and the database.
        offline: Refuse a study that enables the network.
        retry: Start a new attempt for failed and cancelled runs. Without it they stay as
            they are.

    Returns:
        The latest attempt of every run in the order of the study.

    Raises:
        ValueError: If the study cannot run, or if a folder contains another content, a run in
            progress or an interrupted one. Nothing was executed in this case. An error of a
            grader also leads here, and the affected run can be scored again.
        OSError: If a file cannot be read or written.
    """
    lab = load_lab(lab_name)
    study = check_study(plan, lab, offline=offline)
    protocol, split = lab.catalogue.protocols[plan.protocol], lab.catalogue.splits[plan.split]
    evaluated = evaluated_groups(split, lab.partition)
    cases = [case for case in lab.cases() if case.group in evaluated]
    runs = [_latest(spec, lab.partition, root, retry=retry) for spec in study.runs]

    if any(run.state is RunState.DRAFT for run in runs):
        configurations = dict(study.configurations)
        environment = current_environment(lab.environment, lab.lockfile)
        training = list(lab.training())
        variants = [variant for variant in plan.variants for _ in plan.seeds]
        factories = {variant.id: strategy_factory(plan, variant, lab) for variant in plan.variants}
        for place, (record, variant) in enumerate(zip(runs, variants, strict=True)):
            if record.state is RunState.DRAFT:
                runs[place] = execute(
                    record,
                    factories[variant.id],
                    cases,
                    configuration=configurations[record.run.config_digest],
                    split=split,
                    environment=environment,
                    root=root,
                    training=training,
                    protocol=protocol,
                )

    open_runs = [
        (root / run.run.id.value, run.predictions_digest)
        for run in runs
        if run.state is RunState.RUNNING and run.predictions_digest is not None
    ]
    if open_runs:
        # A process has one role until it ends, so the scorer cannot run in this one.
        with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
            pool.submit(_score, lab_name, open_runs, plan).result()
    runs = [RunRecord.read(root / run.run.id.value) for run in runs]

    groups = {case.id: case.group for case in cases}
    with closing(open_store(root / STORE_FILE)) as store:
        for run in runs:
            if run.predictions_digest is not None:
                predictions = read_predictions(root / run.run.id.value, run)
                add_run(store, run, predictions.values(), groups)
    return runs


@dataclass(frozen=True, slots=True)
class StoredRun:
    """Protocol and state of a run that was found by its ID."""

    folder: Path
    record: RunRecord
    protocol: Protocol


def find_run(root: Path, name: str) -> StoredRun:
    """Read a run and the protocol from its archived configuration.

    Raises:
        ValueError: If the name is no run ID, the run is unknown or its files were changed.
        OSError: If a file cannot be read.
    """
    folder = root / RunId(name).value
    if not folder.is_dir():
        raise ValueError(f"{root} contains no run {name}")
    record = RunRecord.read(folder)
    content = (folder / CONFIGURATION_FILE).read_bytes()
    if Digest(sha256(content).hexdigest()) != record.run.config_digest:
        raise ValueError(f"the configuration of {name} was changed")
    return StoredRun(folder, record, Protocol.from_json(json.loads(content)["protocol"]))


def _score(lab_name: str, runs: Sequence[tuple[Path, Digest]], plan: StudyPlan) -> None:
    """Score runs in the process of the scorer."""
    lab = load_lab(lab_name)
    protocol, split = lab.catalogue.protocols[plan.protocol], lab.catalogue.splits[plan.split]
    evaluated = evaluated_groups(split, lab.partition)
    measured = {metric.ref for metric in protocol.metric_specs}
    for folder, digest in runs:
        score(
            folder,
            lambda: [label for label in lab.labels() if label.group in evaluated],
            protocol=protocol,
            split=split,
            graders={ref: grader for ref, grader in lab.graders.items() if ref in measured},
            aggregations=lab.aggregations,
            predictions_digest=digest,
        )


def _latest(spec: RunSpec, partition: str, root: Path, *, retry: bool) -> RunRecord:
    """Return the record of the latest attempt or the draft of the next one."""
    record = None
    for run_id in _attempts(spec):
        if not (root / run_id.value).exists():
            break
        record = RunRecord.read(root / run_id.value)
    if record is None:
        return RunRecord.draft(spec, partition, now())
    if replace(record.run, id=spec.id) != spec or record.partition != partition:
        raise ValueError(
            f"{record.run.id} was executed with another content, for example other software. "
            "Use another folder or another study_id"
        )
    if record.state in {RunState.FAILED, RunState.CANCELLED}:
        return record.retry(now()) if retry else record
    if record.state not in SCORED_STATES and record.predictions_digest is None:
        raise ValueError(
            f"{record.run.id} is in progress or was interrupted. If no process uses it, "
            f"remove the folder {root / record.run.id.value}"
        )
    return record


def _attempts(spec: RunSpec) -> Iterator[RunId]:
    name = spec.id.value.removesuffix("1")
    number = 1
    while True:
        yield RunId(f"{name}{number}")
        number += 1


def _components(plan: StudyPlan) -> Iterable[Reference]:
    return dict.fromkeys(ref for variant in plan.variants for _, ref in variant.components)


def evaluated_groups(split: SplitManifest, partition: str) -> frozenset[GroupId]:
    """Return the groups of the evaluated partition."""
    return next(item.groups for item in split.partitions if item.name == partition)


def strategy_factory(plan: StudyPlan, variant: Variant, lab: Lab) -> Callable[[], Strategy]:
    """Return the factory of the strategy behind a variant."""
    components = {role: lab.catalogue.components[ref] for role, ref in variant.components}
    return lab.strategy(components, dict((*plan.fixed, *variant.settings)))
