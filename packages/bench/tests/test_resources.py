"""A strategy is stopped at its time limit, and its resources follow a fixed procedure."""

import importlib
import json
import multiprocessing
import time
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from bb_bench import (
    Answer,
    Case,
    ComparisonBlockedError,
    Example,
    Machine,
    Measurement,
    Price,
    Reading,
    Resources,
    RunRecord,
    RunState,
    Timed,
    Usage,
    compare_resources,
    current_machine,
    execute,
)
from bb_bench.resources import CaseUse, Start, peak_memory, read_values
from bb_bench.worker import _Worker
from bb_contracts import (
    CaseId,
    Catalogue,
    Digest,
    Environment,
    Network,
    Prediction,
    PredictionStatus,
    Protocol,
    Quantity,
    Reference,
    Timestamp,
    import_bundle,
    resolve,
)

BUNDLE = import_bundle(
    (Path(__file__).resolve().parents[3] / "schemas/examples/bundle.json").read_text("utf-8")
)
SPLIT = dict(BUNDLE.splits)[Reference("paired-families", 1)]
ENVIRONMENT = Environment(Reference("test", 1), Digest("a" * 64), (("python", "3.12.0"),))
START = Timestamp.from_json("2026-12-31T10:00:00Z")


def case(key: str, family: str, at: str) -> Case:
    record: dict[str, object] = {"key": key, "family": family, "at": at}
    return Case.from_record(record, id_field="key", group_field="family", inputs=["at"])


CASES = [
    case("b1", "family-b", "2022-01-01"),
    case("b2", "family-b", "2024-01-01"),
    case("c1", "family-c", "2024-05-01"),
]
OTHER = case("a1", "family-a", "2021-01-01")
MACHINE = Machine("test-machine", "Linux x86_64", "Test CPU", 8, 16, ("Test GPU",))
MEASUREMENT = Measurement(MACHINE, (OTHER,))


@pytest.fixture
def lab(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(Path(__file__).parent / "worker_lab")
    return importlib.import_module("worker_lab")


def protocol(**limits: float) -> Protocol:
    budget = {"questions": Quantity(3, "1"), **{n: Quantity(v, "s") for n, v in limits.items()}}
    return replace(BUNDLE.protocols[0], budget=tuple(budget.items()))


def start(
    root: Path,
    create: Callable[[], Any],
    rules: Protocol | None = None,
    *,
    variant: int = 0,
    network: Network = Network.DISABLED,
    **options: Any,
) -> RunRecord:
    catalogue = Catalogue(
        protocols=(rules or protocol(),),
        components=BUNDLE.components,
        datasets=dict(BUNDLE.datasets),
        splits=dict(BUNDLE.splits),
    )
    plan = replace(BUNDLE.studies[0], network=network)
    study = resolve(plan, catalogue, ENVIRONMENT, use="evaluation")
    run = study.runs[variant]
    settings = {
        "configuration": dict(study.configurations)[run.config_digest],
        "split": SPLIT,
        "environment": ENVIRONMENT,
        "root": root,
        "clock": lambda: START,
        "protocol": rules,
    }
    record = RunRecord.draft(run, "test", START)
    return execute(record, create, CASES, **{**settings, **options})


def folder(root: Path, record: RunRecord) -> Path:
    return root / str(record.run.id)


def predictions(root: Path, record: RunRecord) -> list[Prediction]:
    lines = (folder(root, record) / "predictions.jsonl").read_bytes().splitlines()
    return [Prediction.from_json(json.loads(line)) for line in lines]


def reasons(root: Path, record: RunRecord) -> list[str | None]:
    return [item.reason_code for item in predictions(root, record)]


def measure(root: Path, create: Callable[[], Any], **options: Any) -> Resources:
    rules = options.pop("rules", protocol())
    record = start(root, create, rules, **{"measurement": MEASUREMENT, **options})
    return Resources.read(folder(root, record))


def test_own_process_gives_the_same_answers(tmp_path: Path, lab: ModuleType) -> None:
    training = [Example(OTHER, "old")]
    here = start(tmp_path / "a", lab.Noise, training=training)
    there = start(tmp_path / "b", lab.Noise, protocol(), training=training)
    measured = start(
        tmp_path / "c", lab.Noise, protocol(), training=training, measurement=MEASUREMENT
    )
    assert here.predictions_digest == there.predictions_digest == measured.predictions_digest
    assert there.state is RunState.RUNNING
    assert not (folder(tmp_path / "b", there) / "resources.json").exists()


def test_hanging_case_is_stopped(tmp_path: Path, lab: ModuleType) -> None:
    begin = time.monotonic()
    record = start(tmp_path, lab.Hang, protocol(case_time=1))
    assert time.monotonic() - begin < 60
    assert reasons(tmp_path, record) == [None, "resource_timeout", None]
    assert record.state is RunState.RUNNING
    assert not multiprocessing.active_children()


def test_run_ends_at_its_limit(tmp_path: Path, lab: ModuleType) -> None:
    record = start(tmp_path, lab.Hang, protocol(wall_time=6, case_time=100))
    assert reasons(tmp_path, record) == [None, "resource_timeout", "resource_timeout"]
    assert record.state is RunState.RUNNING


def test_hanging_preparation_fails_the_run(tmp_path: Path, lab: ModuleType) -> None:
    begin = time.monotonic()
    record = start(tmp_path, lab.hang, protocol(wall_time=1), measurement=MEASUREMENT)
    # The process is stopped at once and gets no time for its own end.
    assert time.monotonic() - begin < 5
    assert (record.state, record.reason_code) == (RunState.FAILED, "resource_timeout")
    assert reasons(tmp_path, record) == ["resource_timeout"] * 3
    assert not (folder(tmp_path, record) / "resources.json").exists()


@pytest.mark.parametrize(
    ("factory", "reason"),
    [("fail", "resource_out_of_memory"), ("exit_at_once", "strategy_crashed")],
)
def test_failed_preparation(tmp_path: Path, lab: ModuleType, factory: str, reason: str) -> None:
    record = start(tmp_path, getattr(lab, factory), protocol())
    assert (record.state, record.reason_code) == (RunState.FAILED, reason)
    assert reasons(tmp_path, record) == [reason] * 3


@pytest.mark.parametrize(
    ("strategy", "reason"),
    [
        ("Crash", "strategy_crashed"),
        ("Broken", "strategy_error"),
        ("Online", "network_blocked"),
    ],
)
def test_failed_case_keeps_the_others(
    tmp_path: Path, lab: ModuleType, strategy: str, reason: str
) -> None:
    record = start(tmp_path, getattr(lab, strategy), protocol())
    assert reasons(tmp_path, record) == [None, reason, None]


def test_study_can_enable_the_network(tmp_path: Path, lab: ModuleType) -> None:
    record = start(tmp_path, lab.Online, protocol(), network=Network.ENABLED)
    assert reasons(tmp_path, record) == [None, None, None]


def test_interrupted_run_leaves_no_process(
    tmp_path: Path, lab: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupt(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(_Worker, "ask", interrupt)
    with pytest.raises(KeyboardInterrupt):
        start(tmp_path, lab.Echo, protocol())
    assert RunRecord.read(next(tmp_path.iterdir())).state is RunState.CANCELLED
    assert not multiprocessing.active_children()


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"rules": None, "measurement": MEASUREMENT}, "needs the protocol"),
        ({"protocol": protocol(wall_time=1)}, "protocol does not match"),
        (
            {"rules": replace(protocol(), budget=(("wall_time", Quantity(1, "min")),))},
            "needs the unit s",
        ),
        ({"measurement": Measurement(MACHINE, (CASES[0],))}, "another partition"),
        ({"measurement": Measurement(MACHINE, (OTHER,), model=Path("missing"))}, "no file"),
        ({"factory": "local"}, "importable"),
    ],
)
def test_wrong_input_writes_nothing(
    tmp_path: Path, lab: ModuleType, options: dict[str, Any], message: str
) -> None:
    options = {"rules": protocol(), **options}
    create = lab.FACTORIES.get(options.pop("factory", ""), lab.Echo)
    with pytest.raises(ValueError, match=message):
        start(tmp_path / "runs", create, options.pop("rules"), **options)
    assert not (tmp_path / "runs").exists()


def test_warmup_excluded(tmp_path: Path, lab: ModuleType) -> None:
    result = measure(tmp_path, lab.SlowStart, training=[Example(OTHER, "old")])
    assert [use.case.value for use in result.cases] == ["b1", "b2", "c1"]
    assert result.warmup == (OTHER.id,)
    cold, slowest = result.readings["cold_start"].value, result.readings["latency_p95"].value
    assert cold is not None
    assert slowest is not None
    assert cold >= 0.45
    assert slowest < 0.4
    training = result.readings["training"].value
    assert training is not None
    assert 0.15 <= training < 0.45
    assert result.starts[0].load_seconds < training


def test_vram_not_applicable(tmp_path: Path, lab: ModuleType) -> None:
    readings = measure(tmp_path, lab.Echo).readings
    assert readings["peak_vram"] == Reading("By", None, "not_applicable")
    assert readings["training"] == Reading("s", None, "not_applicable")
    assert readings["input_tokens"] == Reading("{token}", None, "not_measured")
    assert readings["model_size"].reason_code == "not_measured"
    assert readings["cost"].reason_code == "not_measured"


def test_device_reports_its_highest_memory(tmp_path: Path, lab: ModuleType) -> None:
    measurement = replace(MEASUREMENT, accelerator="Test GPU", device=lab.FakeDevice)
    result = measure(tmp_path, lab.Echo, measurement=measurement)
    assert result.readings["peak_vram"] == Reading("By", 4 * 1024)
    assert result.accelerator == "Test GPU"


def test_highest_memory_of_the_strategy(tmp_path: Path, lab: ModuleType) -> None:
    small = measure(tmp_path / "a", lab.Echo).readings["peak_ram"].value
    large = measure(tmp_path / "b", lab.Large).readings["peak_ram"].value
    assert small is not None
    assert large is not None
    assert 5 * 2**20 < small < 200 * 2**20
    assert large - small > 250 * 2**20


def test_stopped_case_leaves_no_false_values(tmp_path: Path, lab: ModuleType) -> None:
    result = measure(tmp_path, lab.Hang, rules=protocol(case_time=1))
    assert len(result.starts) == 2
    assert result.statuses == {"ok": 2, "abstain": 0, "failed": 1}
    assert [use.completed for use in result.cases] == [True, False, True]
    stopped = result.cases[1].seconds
    assert stopped is not None
    assert 1 <= stopped < 5
    assert result.readings["latency_p50"].value is not None
    assert result.readings["latency_p95"] == Reading("s", None, "time_unknown")
    assert result.readings["peak_ram"] == Reading("By", None, "process_interrupted")
    throughput = result.readings["throughput"].value
    assert throughput is not None
    assert throughput < 2


def test_tokens_size_and_cost(tmp_path: Path, lab: ModuleType) -> None:
    model = tmp_path / "model"
    (model / "part").mkdir(parents=True)
    (model / "a.bin").write_bytes(b"12345")
    (model / "part" / "b.bin").write_bytes(b"123")
    price = Price("Constructed, 2026-12-31", "EUR", None, Decimal("1.5"), Decimal(3))
    measurement = replace(MEASUREMENT, model=model, price=price)
    readings = measure(tmp_path / "runs", lab.Tokens, measurement=measurement).readings
    assert readings["input_tokens"].value == 210
    assert readings["output_tokens"].value == 40
    assert readings["model_size"] == Reading("By", 8)
    assert readings["cost"] == Reading("EUR", Decimal("0.000435"))
    assert readings["cost_per_answered_case"] == Reading("EUR", Decimal("0.0002175"))


def summary(
    seconds: list[float | None],
    *,
    completed: int | None = None,
    usages: list[Usage | None] | None = None,
    price: Price | None = None,
    status: PredictionStatus = PredictionStatus.OK,
) -> dict[str, Reading]:
    ends = len(seconds) if completed is None else completed
    uses = [
        CaseUse(CaseId(f"c{i}"), value, i < ends, usages[i] if usages else None)
        for i, value in enumerate(seconds)
    ]
    return read_values(
        replace(MEASUREMENT, price=price),
        [status] * len(uses),
        [Start(1.0, None, 0.5), Start(9.0, None, 9.0)],
        uses,
        interrupted=False,
        peak_ram=None,
        peak_vram=None,
        model_size=None,
    )


def test_percentiles_use_the_nearest_rank() -> None:
    readings = summary([float(value) for value in range(20, 0, -1)])
    assert readings["latency_p50"].value == 10
    assert readings["latency_p95"].value == 19
    assert readings["throughput"].value == pytest.approx(20 / 210)
    assert readings["cold_start"].value == 1.5
    assert summary([3.0])["latency_p95"].value == 3


def test_unfinished_cases_are_the_slowest() -> None:
    values: list[float | None] = [1.0] * 19
    assert summary([*values, 0.1], completed=19)["latency_p95"].value == 1
    readings = summary([*values[:18], 0.1, None], completed=18)
    assert readings["latency_p95"].reason_code == "time_unknown"
    assert readings["throughput"].value == pytest.approx(18 / 18.1)
    assert summary([None], completed=0)["throughput"].reason_code == "time_unknown"


def test_cost_needs_complete_values() -> None:
    tokens = Price("Constructed", "EUR", per_million_input_tokens=Decimal(1))
    hourly = Price("Constructed", "EUR", per_hour=Decimal(36))
    partial: list[Usage | None] = [Usage(1, 1), None]
    readings = summary([1.0, 1.0], usages=partial, price=tokens)
    assert readings["cost"] == Reading("EUR", None, "tokens_incomplete")
    assert readings["input_tokens"].reason_code == "tokens_incomplete"
    assert summary([1.0], price=tokens)["cost"].reason_code == "not_measured"
    assert summary([1.0, 1.0], usages=partial, price=hourly)["cost"].value == Decimal("0.02")
    none = summary([1.0], price=hourly, status=PredictionStatus.FAILED)
    assert none["cost"].value == Decimal("0.01")
    assert none["cost_per_answered_case"] == Reading("EUR", None, "no_answered_case")


class LazyDevice:
    """Device that finishes its work only when someone waits for it."""

    def __init__(self) -> None:
        self.open = 0.0

    def synchronize(self) -> None:
        time.sleep(self.open)
        self.open = 0.0

    def peak_memory(self) -> int:
        return 0


@pytest.mark.parametrize("error", [None, ValueError])
def test_timer_waits_for_the_device(error: type[Exception] | None) -> None:
    device = LazyDevice()

    class Lazy:
        def predict(self, data: object, *, seed: int) -> Answer:
            device.open += 0.1
            if error is not None:
                raise error
            return Answer(data, usage=Usage(1, 2))

    timed = Timed(Lazy(), device)
    # Work that was submitted earlier does not belong to the case.
    device.open = 0.5
    if error is None:
        assert timed.predict("x", seed=1) == Answer("x", usage=Usage(1, 2))
        assert timed.usage == Usage(1, 2)
    else:
        with pytest.raises(error):
            timed.predict("x", seed=1)
        assert timed.usage is None
    assert timed.seconds is not None
    assert 0.09 <= timed.seconds < 0.45


def test_current_machine() -> None:
    machine = current_machine("test-machine", ["B", "A"])
    assert machine.accelerators == ("A", "B")
    assert machine.memory_gib >= 1
    assert (peak_memory() or 0) > 2**20


def pair(root: Path, lab: ModuleType, **changes: Any) -> tuple[Path, Path]:
    """Measure two runs and change the stored resources of the second one."""
    rules = protocol()
    paths = []
    for variant in (0, 1):
        record = start(root, lab.Echo, rules, variant=variant, measurement=MEASUREMENT)
        paths.append(folder(root, record))
    replace(Resources.read(paths[1]), **changes).write(paths[1])
    return paths[0], paths[1]


def test_comparison_of_resources(tmp_path: Path, lab: ModuleType) -> None:
    price = Price("Constructed", "EUR", per_hour=Decimal(1))
    first, second = pair(tmp_path, lab, price=price)
    result = compare_resources(first, second)
    change = result.changes["latency_p95"]
    assert change.baseline.value
    assert change.candidate.value
    assert change.ratio == pytest.approx(change.candidate.value / change.baseline.value)
    assert result.changes["peak_vram"].ratio is None
    assert result.context == ("price",)
    for path, currency in ((first, "EUR"), (second, "USD")):
        cost = {"cost": Reading(currency, Decimal(1))}
        replace(Resources.read(path), readings=cost).write(path)
    assert compare_resources(first, second).changes["cost"].ratio is None
    with pytest.raises(ComparisonBlockedError, match="same run"):
        compare_resources(first, first)


@pytest.mark.parametrize(
    "changes",
    [
        {"machine": replace(MACHINE, name="other-machine")},
        {"machine": replace(MACHINE, memory_gib=32)},
        {"warmup": (OTHER.id, CaseId("a2"))},
        {"partition": "development"},
        {"cases": (CaseUse(CaseId("b1"), 1.0, True),)},
    ],
)
def test_other_conditions_are_not_compared(
    tmp_path: Path, lab: ModuleType, changes: dict[str, Any]
) -> None:
    with pytest.raises(ComparisonBlockedError) as caught:
        compare_resources(*pair(tmp_path, lab, **changes))
    (difference,) = caught.value.differences
    assert difference.startswith(f"the {next(iter(changes))} differ")


def test_stored_resources_are_checked(tmp_path: Path, lab: ModuleType) -> None:
    price = Price("Constructed", "EUR", per_hour=Decimal("0.10"))
    measurement = replace(MEASUREMENT, price=price)
    result = measure(tmp_path, lab.Tokens, measurement=measurement)
    data = result.to_json()
    assert Resources.from_json(json.loads(json.dumps(data))) == result
    for change in (
        {"schema_version": "2.0"},
        {"extra": 1},
        {"procedure": {**data["procedure"], "batch_size": 8}},  # type: ignore[dict-item]
        {"machine": {"name": "x"}},
        {"price": {"source": "x", "currency": "EUR", "per_hour": "x"}},
    ):
        with pytest.raises(ValueError, match=r"resources|schema_version"):
            Resources.from_json({**data, **change})
    path = next(tmp_path.iterdir())
    replace(result, predictions_digest=Digest("b" * 64)).write(path)
    with pytest.raises(ValueError, match="do not belong"):
        Resources.read(path)


@pytest.mark.parametrize(
    ("create", "message"),
    [
        (lambda: replace(MACHINE, name="My PC"), "machine class"),
        (lambda: replace(MACHINE, processor=""), "single line"),
        (lambda: replace(MACHINE, logical_cpus=0), "positive"),
        (lambda: Measurement(MACHINE, ()), "warm-up"),
        (lambda: Measurement(MACHINE, (OTHER, OTHER)), "twice"),
        (lambda: replace(MEASUREMENT, accelerator="Test GPU"), "belong together"),
        (lambda: replace(MEASUREMENT, accelerator="No", device=LazyDevice), "no accelerator"),
        (lambda: Price("Constructed", "EUR"), "there is none"),
        (lambda: Price("Constructed", "EUR", Decimal(-1)), "negative"),
        (lambda: Price("", "EUR", Decimal(1)), "source"),
        (lambda: Price("Constructed", "EUR", 0.5), "Decimal"),  # type: ignore[arg-type]
        (lambda: Usage(-1, 0), "tokens"),
        (lambda: Reading("s"), "value or a reason"),
        (lambda: Reading("s", 1.0, "not_measured"), "value or a reason"),
    ],
)
def test_malformed_values(create: Callable[[], object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        create()
