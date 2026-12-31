"""Time, memory and cost of a run under a fixed measuring procedure."""

import ctypes
import json
import os
import platform
import re
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from decimal import Decimal
from math import ceil, fsum
from pathlib import Path
from time import perf_counter
from typing import Protocol, Self

from bb_contracts import CaseId, Digest, Money, Pin, PredictionStatus, RunId

from bb_bench.runs import ComparisonBlockedError, RunRecord, replace_file
from bb_bench.strategy import Abstention, Answer, Case, Example, Strategy, Usage

RESOURCES_FILE = "resources.json"

_SCHEMA_VERSION = "1.0"
_NAME = re.compile(r"(?=.{1,128}$)[a-z0-9]+(?:[._-][a-z0-9]+)*")
_LINE = re.compile(r"\S(?:[^\r\n]*\S)?")
_GIB = 2**30
_MONEY_STEP = Decimal("1e-12")
# Differences in these fields are permitted, but they limit what a ratio can explain.
_CONTEXT = ("environment_ref", "accelerator", "price")


class Device(Protocol):
    """Port for an accelerator. The package itself knows no GPU library."""

    def synchronize(self) -> None:
        """Wait until all submitted work is finished."""
        ...

    def peak_memory(self) -> int:
        """Return the highest memory that this process has used on the device, in bytes."""
        ...


@dataclass(frozen=True, slots=True)
class Machine:
    """Class of machines whose measurements may be compared.

    Attributes:
        name: Name of the class, for example `workstation-rtx4000`. It names no person or host.
        system: Operating system and architecture.
        processor: Model of the processor.
        logical_cpus: Number of logical processors.
        memory_gib: Main memory, rounded to whole GiB.
        accelerators: Models of all installed accelerators, sorted. May be empty.
    """

    name: str
    system: str
    processor: str
    logical_cpus: int
    memory_gib: int
    accelerators: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _NAME.fullmatch(self.name):
            raise ValueError(f"invalid machine class: {self.name!r}")
        for text in (self.system, self.processor, *self.accelerators):
            if not isinstance(text, str) or not _LINE.fullmatch(text):
                raise ValueError(f"not a single line of text: {text!r}")
        for count in (self.logical_cpus, self.memory_gib):
            if type(count) is not int or count < 1:
                raise ValueError(f"not a positive number: {count!r}")
        object.__setattr__(self, "accelerators", tuple(sorted(self.accelerators)))


def current_machine(name: str, accelerators: Sequence[str] = ()) -> Machine:
    """Describe this machine. The accelerators have to be named by the caller.

    Raises:
        ValueError: If a text is malformed.
        OSError: If the system does not report its memory.
    """
    return Machine(
        name=name,
        system=f"{platform.system()} {platform.machine()}",
        processor=_processor(),
        logical_cpus=os.cpu_count() or 1,
        memory_gib=max(1, round(_total_memory() / _GIB)),
        accelerators=tuple(accelerators),
    )


def _processor() -> str:
    # Linux reports only the architecture through `platform`.
    path = Path("/proc/cpuinfo")
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            key, _, value = line.partition(":")
            if key.strip() == "model name" and value.strip():
                return value.strip()
    return platform.processor().strip() or platform.machine()


if sys.platform == "win32":
    from ctypes import wintypes

    class _MemoryStatus(ctypes.Structure):
        _fields_ = (
            ("length", wintypes.DWORD),
            ("load", wintypes.DWORD),
            ("total", ctypes.c_ulonglong),
            ("others", ctypes.c_ulonglong * 6),
        )

    class _ProcessMemory(ctypes.Structure):
        _fields_ = (
            ("length", wintypes.DWORD),
            ("page_faults", wintypes.DWORD),
            ("peak", ctypes.c_size_t),
            ("others", ctypes.c_size_t * 7),
        )

    def _total_memory() -> int:
        status = _MemoryStatus(length=ctypes.sizeof(_MemoryStatus))
        if not ctypes.WinDLL("kernel32").GlobalMemoryStatusEx(ctypes.byref(status)):
            raise OSError("the system does not report its memory")
        return int(status.total)

    def peak_memory() -> int | None:
        """Return the highest physical memory of this process in bytes, if it is known."""
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        query = kernel.K32GetProcessMemoryInfo
        query.argtypes = (wintypes.HANDLE, ctypes.POINTER(_ProcessMemory), wintypes.DWORD)
        memory = _ProcessMemory(length=ctypes.sizeof(_ProcessMemory))
        if not query(kernel.GetCurrentProcess(), ctypes.byref(memory), memory.length):
            return None
        return int(memory.peak)

else:

    def _total_memory() -> int:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")

    def peak_memory() -> int | None:
        """Return the highest physical memory of this process in bytes, if it is known."""
        # `getrusage` would also count the memory of the process that started this one.
        path = Path("/proc/self/status")
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
        return None


class Timed:
    """Strategy that measures another one without changing its code or its answers.

    Attributes:
        seconds: Duration of the last call, also if it raised an error.
        usage: Tokens that the last answer reported.
    """

    def __init__(self, strategy: Strategy, device: Device | None = None) -> None:
        self._strategy = strategy
        self._device = device
        self.seconds: float | None = None
        self.usage: Usage | None = None

    def fit(self, examples: Sequence[Example], *, seed: int) -> None:
        """Train the strategy without measuring it."""
        self._strategy.fit(examples, seed=seed)  # type: ignore[attr-defined]

    def predict(self, data: object, *, seed: int) -> Answer | Abstention:
        """Answer one case. The clock runs only while the device has no other work."""
        self.seconds = self.usage = None
        self._synchronize()
        begin = perf_counter()
        try:
            result = self._strategy.predict(data, seed=seed)
        finally:
            try:
                self._synchronize()
            finally:
                self.seconds = perf_counter() - begin
        usage = getattr(result, "usage", None)
        self.usage = usage if isinstance(usage, Usage) else None
        return result

    def _synchronize(self) -> None:
        if self._device is not None:
            self._device.synchronize()


@dataclass(frozen=True, slots=True)
class Price:
    """Prices for computing the cost of a run. At least one of them is set.

    Attributes:
        source: Origin and date of the prices in one line.
        currency: Currency such as `EUR`.
        per_hour: Price of the machine for one hour.
        per_million_input_tokens: Price of the input.
        per_million_output_tokens: Price of the output.
    """

    source: str
    currency: str
    per_hour: Decimal | None = None
    per_million_input_tokens: Decimal | None = None
    per_million_output_tokens: Decimal | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.source, str) or not _LINE.fullmatch(self.source):
            raise ValueError("a price needs its source")
        prices = (
            self.per_hour,
            self.per_million_input_tokens,
            self.per_million_output_tokens,
        )
        given = [Money(price, self.currency).amount for price in prices if price is not None]
        if not given or min(given) < 0:
            raise ValueError("a price is negative, or there is none")

    @property
    def needs_tokens(self) -> bool:
        """Whether the cost depends on the number of tokens."""
        return (self.per_million_input_tokens, self.per_million_output_tokens) != (None, None)

    def cost(self, seconds: float, input_tokens: int, output_tokens: int) -> Decimal:
        """Return the cost without rounding it to a coin."""
        parts = (
            (self.per_hour, Decimal(seconds) / 3600),
            (self.per_million_input_tokens, Decimal(input_tokens) / 1_000_000),
            (self.per_million_output_tokens, Decimal(output_tokens) / 1_000_000),
        )
        return sum((price * amount for price, amount in parts if price is not None), Decimal(0))


@dataclass(frozen=True, slots=True)
class Measurement:
    """Request to measure a run.

    Attributes:
        machine: Class of this machine.
        warmup: Cases of other partitions that are answered before the measured ones. The first
            call belongs to the cold start. There is at least one.
        accelerator: Accelerator of the machine that the run uses, or `None` if it uses none.
        device: Creates the port of this accelerator in the process of the strategy.
        model: File or folder with the weights, or `None` if the size is not measured.
        price: Prices for the cost, or `None` if it is not computed.
    """

    machine: Machine
    warmup: tuple[Case, ...]
    accelerator: str | None = None
    device: Callable[[], Device] | None = None
    model: Path | None = None
    price: Price | None = None

    def __post_init__(self) -> None:
        if not self.warmup or len({case.id for case in self.warmup}) != len(self.warmup):
            raise ValueError("the warm-up has no case or contains a case twice")
        if (self.accelerator is None) != (self.device is None):
            raise ValueError("an accelerator and its device belong together")
        if self.accelerator is not None and self.accelerator not in self.machine.accelerators:
            raise ValueError(f"the machine has no accelerator {self.accelerator!r}")


@dataclass(frozen=True, slots=True)
class Start:
    """Times of one start of the process, in seconds.

    Attributes:
        load_seconds: Import and creation of the strategy.
        training_seconds: Training, or `None` if there was none.
        first_call_seconds: First case of the warm-up, or `None` without a warm-up.
    """

    load_seconds: float
    training_seconds: float | None
    first_call_seconds: float | None


@dataclass(frozen=True, slots=True)
class CaseUse:
    """Time and tokens of one case.

    Attributes:
        case: Case of the split.
        seconds: Duration of the call. For a stopped case it is the time until the stop, and
            for a case that never started it is `None`.
        completed: Whether the strategy returned or raised an error by itself.
        usage: Tokens, if the strategy reported them.
    """

    case: CaseId
    seconds: float | None
    completed: bool
    usage: Usage | None = None


@dataclass(frozen=True, slots=True)
class Reading:
    """Measured value, or the reason why there is none.

    Attributes:
        unit: Unit of the value, for example `s` or `By` for bytes.
        value: Value. An amount of money is a `Decimal`.
        reason_code: Reason for a missing value. `not_applicable` means that the run has no such
            quantity, and `not_measured` means that nobody measured it.
    """

    unit: str
    value: float | Decimal | None = None
    reason_code: str | None = None

    def __post_init__(self) -> None:
        if (self.value is None) == (self.reason_code is None):
            raise ValueError("a reading has either a value or a reason")

    @classmethod
    def from_json(cls, data: Mapping[str, object]) -> Self:
        """Read the JSON form."""
        value = data["value"]
        if isinstance(value, str):
            value = Decimal(value)
        return cls(data["unit"], value, data["reason_code"])  # type: ignore[arg-type]

    def to_json(self) -> dict[str, object]:
        """Return the JSON form. An amount of money is a text, so that it stays exact."""
        value = format(self.value, "f") if isinstance(self.value, Decimal) else self.value
        return {"unit": self.unit, "value": value, "reason_code": self.reason_code}


@dataclass(frozen=True, slots=True)
class Resources:
    """Content of `resources.json`.

    The cases are answered one after the other, so batch size and parallelism are always one.

    Attributes:
        run_id: Measured run.
        predictions_digest: Digest of the predictions from the same execution.
        protocol_ref: Protocol with the limits of the run.
        split_ref: Split of the cases.
        partition: Evaluated partition.
        environment_ref: Installed software.
        machine: Class of the machine.
        accelerator: Accelerator that the run used, or `None`.
        warmup: Cases of the warm-up in their order.
        price: Prices behind the cost.
        statuses: Number of answered, abstained and failed cases.
        starts: Times of every start. More than one means that a case was stopped or crashed.
        readings: Results by name.
        cases: Time and tokens of every case.
    """

    run_id: RunId
    predictions_digest: Digest
    protocol_ref: Pin
    split_ref: Pin
    partition: str
    environment_ref: Pin
    machine: Machine
    accelerator: str | None
    warmup: tuple[CaseId, ...]
    price: Price | None
    statuses: Mapping[str, int]
    starts: tuple[Start, ...]
    readings: Mapping[str, Reading]
    cases: tuple[CaseUse, ...]

    @classmethod
    def from_json(cls, data: object) -> Self:
        """Read the JSON form.

        Raises:
            ValueError: If a field is missing, unknown or malformed.
        """
        names = {field.name for field in fields(cls)} | {"schema_version", "procedure"}
        if not isinstance(data, dict) or data.keys() != names - {"warmup"}:
            raise ValueError("the resources have missing or unknown fields")
        if data["schema_version"] != _SCHEMA_VERSION:
            raise ValueError(f"unknown schema_version: {data['schema_version']!r}")
        try:
            procedure = data["procedure"]
            if procedure != _procedure(procedure["warmup"]):
                raise ValueError("the resources were measured by another procedure")
            machine = data["machine"]
            price = data["price"]
            return cls(
                run_id=RunId(data["run_id"]),
                predictions_digest=Digest(data["predictions_digest"]),
                protocol_ref=Pin.from_json(data["protocol_ref"]),
                split_ref=Pin.from_json(data["split_ref"]),
                partition=data["partition"],
                environment_ref=Pin.from_json(data["environment_ref"]),
                machine=Machine(**{**machine, "accelerators": tuple(machine["accelerators"])}),
                accelerator=data["accelerator"],
                warmup=tuple(CaseId(case) for case in procedure["warmup"]),
                price=None if price is None else _price_from_json(price),
                statuses=dict(data["statuses"]),
                starts=tuple(Start(**start) for start in data["starts"]),
                readings={
                    name: Reading.from_json(reading) for name, reading in data["readings"].items()
                },
                cases=tuple(
                    CaseUse(
                        CaseId(case["case"]),
                        case["seconds"],
                        case["completed"],
                        None if case["usage"] is None else Usage(**case["usage"]),
                    )
                    for case in data["cases"]
                ),
            )
        except (KeyError, TypeError, AttributeError, ArithmeticError) as error:
            raise ValueError(f"malformed resources: {type(error).__name__}") from error

    def to_json(self) -> dict[str, object]:
        """Return the JSON form."""
        price = None
        if self.price is not None:
            price = {
                name: format(value, "f") if isinstance(value, Decimal) else value
                for name, value in asdict(self.price).items()
            }
        return {
            "schema_version": _SCHEMA_VERSION,
            "run_id": str(self.run_id),
            "predictions_digest": str(self.predictions_digest),
            "protocol_ref": self.protocol_ref.to_json(),
            "split_ref": self.split_ref.to_json(),
            "partition": self.partition,
            "environment_ref": self.environment_ref.to_json(),
            "machine": {**asdict(self.machine), "accelerators": list(self.machine.accelerators)},
            "accelerator": self.accelerator,
            "procedure": _procedure([str(case) for case in self.warmup]),
            "price": price,
            "statuses": dict(self.statuses),
            "starts": [asdict(start) for start in self.starts],
            "readings": {name: reading.to_json() for name, reading in self.readings.items()},
            "cases": [
                {
                    "case": str(use.case),
                    "seconds": use.seconds,
                    "completed": use.completed,
                    "usage": None if use.usage is None else asdict(use.usage),
                }
                for use in self.cases
            ],
        }

    def write(self, folder: Path) -> None:
        """Store the result as `resources.json`."""
        content = f"{json.dumps(self.to_json(), indent=2, allow_nan=False)}\n"
        replace_file(folder / RESOURCES_FILE, content.encode())

    @classmethod
    def read(cls, folder: Path) -> Self:
        """Read `resources.json` from the folder of a run.

        Raises:
            ValueError: If the content is malformed or belongs to other predictions.
            OSError: If a file cannot be read.
        """
        resources = cls.from_json(json.loads((folder / RESOURCES_FILE).read_text("utf-8")))
        record = RunRecord.read(folder)
        if (record.run.id, record.predictions_digest) != (
            resources.run_id,
            resources.predictions_digest,
        ):
            raise ValueError(f"the resources do not belong to {record.run.id}")
        return resources


def _procedure(warmup: Sequence[object]) -> dict[str, object]:
    return {
        "batch_size": 1,
        "parallelism": 1,
        "percentile": "nearest_rank",
        "warmup": list(warmup),
    }


def _price_from_json(data: Mapping[str, str | None]) -> Price:
    texts = {"source", "currency"}
    return Price(
        **{  # type: ignore[arg-type]
            name: value if name in texts or value is None else Decimal(value)
            for name, value in data.items()
        }
    )


def read_values(  # noqa: PLR0913
    measurement: Measurement,
    statuses: Sequence[PredictionStatus],
    starts: Sequence[Start],
    uses: Sequence[CaseUse],
    *,
    interrupted: bool,
    peak_ram: int | None,
    peak_vram: int | None,
    model_size: int | None,
) -> dict[str, Reading]:
    """Summarise the raw values of a run. The cold start and the warm-up stay separate.

    Args:
        measurement: Request of the caller.
        statuses: Status of every evaluated case.
        starts: Times of the starts. There is at least one.
        uses: Time and tokens of every evaluated case.
        interrupted: Whether a process ended early.
        peak_ram: Highest reported memory of a process.
        peak_vram: Highest reported memory of the device.
        model_size: Size of the weights in bytes.
    """
    cold = starts[0].load_seconds + (starts[0].first_call_seconds or 0)
    training = starts[0].training_seconds
    seconds = fsum(use.seconds for use in uses if use.seconds is not None)
    completed = sum(use.completed for use in uses)
    throughput = completed / seconds if seconds > 0 else None
    readings = {
        "cold_start": Reading("s", cold),
        "training": _reading("s", training, "not_applicable"),
        "latency_p50": _percentile(uses, 50),
        "latency_p95": _percentile(uses, 95),
        "throughput": _reading("s-1", throughput, "time_unknown"),
        "peak_ram": _peak(peak_ram, interrupted=interrupted),
        "peak_vram": (
            Reading("By", reason_code="not_applicable")
            if measurement.accelerator is None
            else _peak(peak_vram, interrupted=interrupted)
        ),
        "model_size": _reading("By", model_size, "not_measured"),
    }

    known = [use.usage for use in uses if use.usage is not None]
    # Without a single report, the strategy has no tokens or does not count them.
    missing = "tokens_incomplete" if known else "not_measured"
    complete = len(known) == len(uses)
    tokens = (
        sum(usage.input_tokens for usage in known),
        sum(usage.output_tokens for usage in known),
    )
    for name, count in zip(("input_tokens", "output_tokens"), tokens, strict=True):
        readings[name] = _reading("{token}", count if complete else None, missing)

    price = measurement.price
    answered = sum(status is PredictionStatus.OK for status in statuses)
    if price is None:
        cost = per_case = Reading("1", reason_code="not_measured")
    elif price.needs_tokens and not complete:
        cost = per_case = Reading(price.currency, reason_code=missing)
    else:
        total = price.cost(seconds, *tokens)
        cost = Reading(price.currency, total.quantize(_MONEY_STEP))
        share = (total / answered).quantize(_MONEY_STEP) if answered else None
        per_case = _reading(price.currency, share, "no_answered_case")
    return {**readings, "cost": cost, "cost_per_answered_case": per_case}


def _reading(unit: str, value: float | Decimal | None, reason: str) -> Reading:
    return Reading(unit, value, reason if value is None else None)


def _peak(value: int | None, *, interrupted: bool) -> Reading:
    """Return a peak. A process that ended early may have used more than it reported."""
    if interrupted:
        return Reading("By", reason_code="process_interrupted")
    return _reading("By", value, "not_measured")


def _percentile(uses: Sequence[CaseUse], percent: int) -> Reading:
    """Return the nearest rank. A case without an end counts as slower than all others."""
    ends = sorted(use.seconds for use in uses if use.completed and use.seconds is not None)
    rank = ceil(percent * len(uses) / 100)
    return _reading("s", ends[rank - 1] if rank <= len(ends) else None, "time_unknown")


@dataclass(frozen=True, slots=True)
class Change:
    """One value of both runs.

    Attributes:
        baseline: Value of the baseline.
        candidate: Value of the candidate.
        ratio: Candidate divided by baseline, or `None` if a value is missing, the units
            differ or the baseline is zero.
    """

    baseline: Reading
    candidate: Reading
    ratio: float | None


@dataclass(frozen=True, slots=True)
class ResourceComparison:
    """Resources of two runs on the same class of machines.

    Attributes:
        baseline: Run of the baseline.
        candidate: Run of the candidate.
        changes: Both values and their ratio by name.
        context: Further differences between the runs, such as the accelerator in use.
    """

    baseline: RunId
    candidate: RunId
    changes: Mapping[str, Change]
    context: tuple[str, ...]


def compare_resources(baseline: Path, candidate: Path) -> ResourceComparison:
    """Compare the resources of two runs.

    Args:
        baseline: Folder of the baseline run.
        candidate: Folder of the candidate run.

    Raises:
        ComparisonBlockedError: If the runs differ in the class of the machine, the warm-up,
            the protocol, the split, the partition or the cases.
        ValueError: If a file is malformed or belongs to other predictions.
        OSError: If a file cannot be read.
    """
    first, second = Resources.read(baseline), Resources.read(candidate)
    differences = []
    if first.run_id == second.run_id:
        differences.append("both folders contain the same run")
    for name in ("machine", "warmup", "protocol_ref", "split_ref", "partition"):
        if getattr(first, name) != getattr(second, name):
            differences.append(f"the {name} differs")
    if {use.case for use in first.cases} != {use.case for use in second.cases}:
        differences.append("the cases differ")
    if differences:
        raise ComparisonBlockedError(differences)
    return ResourceComparison(
        first.run_id,
        second.run_id,
        {
            name: Change(value, second.readings[name], _ratio(value, second.readings[name]))
            for name, value in first.readings.items()
            if name in second.readings
        },
        tuple(name for name in _CONTEXT if getattr(first, name) != getattr(second, name)),
    )


def _ratio(baseline: Reading, candidate: Reading) -> float | None:
    if baseline.value is None or candidate.value is None or baseline.unit != candidate.unit:
        return None
    return float(candidate.value) / float(baseline.value) if baseline.value else None
