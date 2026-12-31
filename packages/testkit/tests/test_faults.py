"""Injected faults reach the reason codes and checks of the other packages."""

import importlib
import json
from dataclasses import replace
from functools import partial
from pathlib import Path
from types import ModuleType

import pytest
from bb_bench import Answer, RunRecord, digest_files, execute
from bb_contracts import (
    Catalogue,
    Digest,
    Environment,
    Prediction,
    Protocol,
    Quantity,
    Reference,
    import_bundle,
    resolve,
)
from bb_testkit import (
    FakeClock,
    Fault,
    Faulty,
    damage_file,
    grouped_questions,
    with_version,
)

BUNDLE_FILE = Path(__file__).resolve().parents[3] / "schemas/examples/bundle.json"
BUNDLE = import_bundle(BUNDLE_FILE.read_bytes())
ENVIRONMENT = Environment(Reference("test", 1), Digest("a" * 64), (("python", "3.12.0"),))
DATA = grouped_questions()
REASONS = {
    Fault.ERROR: "strategy_error",
    Fault.TIMEOUT: "resource_timeout",
    Fault.HANG: "resource_timeout",
    Fault.OUT_OF_MEMORY: "resource_out_of_memory",
    Fault.CRASH: "strategy_crashed",
    Fault.INVALID_OUTPUT: "invalid_output",
}


@pytest.fixture
def lab(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(Path(__file__).parent / "fault_lab")
    return importlib.import_module("fault_lab")


def outcomes(root: Path, create: object, *, limited: bool) -> list[tuple[object, str | None]]:
    """Run the mini dataset and return the value and the reason of every case."""
    protocol: Protocol = BUNDLE.protocols[0]
    if limited:
        protocol = replace(protocol, budget=(("case_time", Quantity(2, "s")),))
    dataset = Reference(str(DATA.dataset.id), 1)
    split = Reference(str(DATA.split.id), 1)
    plan = replace(BUNDLE.studies[0], dataset=dataset, split=split, resampling_unit="group")
    catalogue = Catalogue(
        protocols=(protocol,),
        components=BUNDLE.components,
        datasets={dataset: DATA.dataset},
        splits={split: DATA.split},
    )
    study = resolve(plan, catalogue, ENVIRONMENT, use="evaluation")
    run = study.runs[0]
    clock = FakeClock()
    record = execute(
        RunRecord.draft(run, "test", clock()),
        create,  # type: ignore[arg-type]
        DATA.cases,
        configuration=dict(study.configurations)[run.config_digest],
        split=DATA.split,
        environment=ENVIRONMENT,
        root=root,
        training=DATA.training,
        protocol=protocol if limited else None,
        clock=clock,
    )
    lines = (root / str(record.run.id) / "predictions.jsonl").read_bytes().splitlines()
    stored = [Prediction.from_json(json.loads(line)) for line in lines]
    return [(item.value, item.reason_code) for item in stored]


@pytest.mark.parametrize("fault", Fault)
def test_fault_injection(fault: Fault, tmp_path: Path, lab: ModuleType) -> None:
    create = partial(Faulty, lab.Echo, fault, [DATA.cases[1].input])
    learned = len(DATA.training)
    result = outcomes(tmp_path, create, limited=True)
    assert result[1] == (None, REASONS[fault])
    assert [*result[:1], *result[2:]] == [(learned, None)] * (len(DATA.cases) - 1)


def test_fault_hits_every_case_by_default(tmp_path: Path, lab: ModuleType) -> None:
    create = partial(Faulty, lab.Echo, Fault.TIMEOUT)
    assert outcomes(tmp_path, create, limited=False) == [(None, "resource_timeout")] * 6


def test_crash_never_ends_the_tests(tmp_path: Path, lab: ModuleType) -> None:
    create = partial(Faulty, lab.Echo, Fault.CRASH)
    assert outcomes(tmp_path, create, limited=False) == [(None, "strategy_error")] * 6


def test_damaged_file_is_noticed(tmp_path: Path) -> None:
    path = DATA.write(tmp_path)
    size = path.stat().st_size
    damage_file(path)
    assert path.stat().st_size == size
    assert digest_files(path) != DATA.dataset.sha256


def test_empty_file_cannot_be_damaged(tmp_path: Path) -> None:
    path = tmp_path / "empty"
    path.touch()
    with pytest.raises(ValueError, match="is empty"):
        damage_file(path)


def test_wrong_version_is_refused() -> None:
    changed = with_version(BUNDLE_FILE.read_bytes(), "9.0")
    assert json.loads(changed) == {
        **json.loads(BUNDLE_FILE.read_bytes()),
        "schema_version": "9.0",
    }
    with pytest.raises(ValueError, match="version"):
        import_bundle(changed)


@pytest.mark.parametrize("text", ["[]", "{}", '{"schema_version": "9.0"}'])
def test_version_has_to_change(text: str) -> None:
    with pytest.raises(ValueError, match="no schema_version"):
        with_version(text, "9.0")


def test_unknown_fault_is_refused(lab: ModuleType) -> None:
    with pytest.raises(ValueError):
        Faulty(lab.Echo, "unknown")  # type: ignore[arg-type]


def test_other_inputs_pass(lab: ModuleType) -> None:
    faulty = Faulty(lab.Echo, Fault.ERROR, [{"a": 1, "b": 2}])
    assert faulty.predict({"a": 1}, seed=1) == Answer(0)
    with pytest.raises(RuntimeError, match="injected"):
        faulty.predict({"b": 2, "a": 1}, seed=1)
