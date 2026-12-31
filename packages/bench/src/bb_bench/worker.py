"""Execution of a strategy in its own process, which can be stopped at any time.

Python cannot interrupt a thread that computes in native code. A limit that always holds
therefore needs a process that the operating system ends.
"""

import json
import logging
import multiprocessing
import pickle
import signal
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from math import inf
from multiprocessing.connection import Connection
from time import monotonic, perf_counter
from typing import Any, Self

from bb_contracts import Prediction, Protocol, RunId

from bb_bench.isolation import Role, claim_process, network_blocked
from bb_bench.resources import CaseUse, Device, Start, Timed, peak_memory
from bb_bench.strategy import (
    Case,
    Example,
    FailureReason,
    Strategy,
    Usage,
    failed_case,
    predict_case,
    preparation_failed,
    prepare,
)

WALL_TIME = "wall_time"
CASE_TIME = "case_time"

_LOG = logging.getLogger(__name__)
# A new interpreter inherits neither memory nor threads, and it behaves the same everywhere.
_CONTEXT = multiprocessing.get_context("spawn")
_GRACE = 5.0
# The system waits in milliseconds with a limited range, so a long wait is cut into parts.
_LONGEST_WAIT = 3600.0


@dataclass(frozen=True, slots=True)
class Limits:
    """Time limits in seconds.

    Attributes:
        run: Limit for the whole run, including the start of the process and the training.
        case: Limit for each case.
    """

    run: float = inf
    case: float = inf

    @classmethod
    def of(cls, protocol: Protocol) -> Self:
        """Take `wall_time` and `case_time` from the budget. A missing limit is infinite.

        Raises:
            ValueError: If a limit is not given in seconds.
        """
        budget = dict(protocol.budget)
        limits = []
        for name in (WALL_TIME, CASE_TIME):
            limit = budget.get(name)
            if limit is not None and limit.unit != "s":
                raise ValueError(f"the limit {name} needs the unit s and not {limit.unit!r}")
            limits.append(inf if limit is None else limit.value)
        return cls(*limits)


@dataclass(frozen=True, slots=True)
class Job:
    """Everything that the process of a strategy needs.

    Attributes:
        run_id: Run of the predictions.
        seed: Seed of the run.
        cases: Evaluated cases in their order.
        warmup: Cases that are answered first and not reported.
        offline: Whether the network is blocked.
        code: Pickled factory of the strategy, training cases and factory of the device.
    """

    run_id: RunId
    seed: int
    cases: tuple[Case, ...]
    warmup: tuple[Case, ...]
    offline: bool
    code: bytes


@dataclass(frozen=True, slots=True)
class Outcome:
    """Result of all cases.

    Attributes:
        predictions: One prediction per case.
        failure: Reason if the strategy could not be prepared at all.
        starts: Times of every successful start of the process.
        uses: Time and tokens of every case.
        interrupted: Whether a process ended early, so that its last peak is unknown.
        peak_ram: Highest memory of a process in bytes, if the system reports it.
        peak_vram: Highest memory of the device in bytes, if there is one.
    """

    predictions: tuple[Prediction, ...]
    failure: FailureReason | None
    starts: tuple[Start, ...]
    uses: tuple[CaseUse, ...]
    interrupted: bool
    peak_ram: int | None
    peak_vram: int | None


def pack(
    create: Callable[[], Strategy],
    examples: Sequence[Example],
    device: Callable[[], Device] | None,
) -> bytes:
    """Prepare the code of a strategy for another process.

    Raises:
        ValueError: If an object is not importable there, for example a lambda.
    """
    try:
        return pickle.dumps((create, tuple(examples), device))
    except (pickle.PicklingError, AttributeError, TypeError) as error:
        raise ValueError(
            "the strategy runs in its own process, so its factory, its training cases and its "
            "device have to be importable from a module"
        ) from error


def run_job(job: Job, limits: Limits) -> Outcome:
    """Answer all cases and replace the process whenever it was stopped or crashed.

    Every case gets one attempt. A new process prepares the strategy again.
    """
    end = monotonic() + limits.run
    predictions: list[Prediction] = []
    starts: list[Start] = []
    uses: list[CaseUse] = []
    peaks: list[tuple[int | None, int | None]] = []
    failure: FailureReason | None = None
    stopped: FailureReason | None = None
    interrupted = False
    worker: _Worker | None = None
    try:
        for index, case in enumerate(job.cases):
            if stopped is None and worker is None:
                worker = _Worker(job)
                start = worker.receive(end)
                if isinstance(start, FailureReason):
                    stopped = start
                    failure = start if index == 0 else None
                    worker.kill()
                    worker, interrupted = None, True
                else:
                    starts.append(Start(**start["start"]))
                    peaks.append((start["ram"], start["vram"]))
            if worker is None:
                predictions.append(failed_case(job.run_id, case, stopped or FailureReason.ERROR))
                uses.append(CaseUse(case.id, None, completed=False))
                continue

            begin = monotonic()
            answer = worker.ask(index, min(end, begin + limits.case))
            if isinstance(answer, FailureReason):
                _LOG.warning("%s was stopped at %s: %s", job.run_id, case.id, answer)
                predictions.append(failed_case(job.run_id, case, answer))
                uses.append(CaseUse(case.id, monotonic() - begin, completed=False))
                worker.kill()
                worker, interrupted = None, True
                continue
            predictions.append(Prediction.from_json(answer["prediction"]))
            usage = None if answer["usage"] is None else Usage(*answer["usage"])
            uses.append(CaseUse(case.id, answer["seconds"], completed=True, usage=usage))
            peaks.append((answer["ram"], answer["vram"]))
        if worker is not None:
            worker.close()
    finally:
        if worker is not None:
            worker.kill()
    ram = max((ram for ram, _ in peaks if ram is not None), default=None)
    vram = max((vram for _, vram in peaks if vram is not None), default=None)
    return Outcome(tuple(predictions), failure, tuple(starts), tuple(uses), interrupted, ram, vram)


class _Worker:
    """Handle of the process that executes a strategy."""

    def __init__(self, job: Job) -> None:
        self._connection, remote = _CONTEXT.Pipe()
        self._process = _CONTEXT.Process(target=_serve, args=(remote, job), name=str(job.run_id))
        try:
            self._process.start()
        finally:
            # Only the other process may hold this end, otherwise its death stays unnoticed.
            remote.close()

    def ask(self, index: int, deadline: float) -> dict[str, Any] | FailureReason:
        """Send the position of a case and wait for the answer."""
        try:
            self._connection.send_bytes(str(index).encode())
        except OSError:
            return FailureReason.CRASH
        return self.receive(deadline)

    def receive(self, deadline: float) -> dict[str, Any] | FailureReason:
        """Wait for a message until the deadline."""
        try:
            while not self._connection.poll(min(max(deadline - monotonic(), 0), _LONGEST_WAIT)):
                if monotonic() >= deadline:
                    return FailureReason.TIMEOUT
            message = json.loads(self._connection.recv_bytes())
        except (EOFError, OSError):
            return FailureReason.CRASH
        if "failure" in message:
            return FailureReason(message["failure"])
        return message  # type: ignore[no-any-return]

    def close(self) -> None:
        """Let the process end by itself, so that its cleanup can run."""
        self._connection.close()
        self._process.join(_GRACE)

    def kill(self) -> None:
        """End the process at once. A process that has already ended is no error."""
        self._connection.close()
        self._process.kill()
        self._process.join()


def _serve(connection: Connection, job: Job) -> None:
    """Prepare the strategy and answer cases until the other end is closed."""
    # An interrupt from the keyboard reaches both processes, and the runner handles it.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    claim_process(Role.STRATEGY)
    with connection, network_blocked() if job.offline else nullcontext():
        begin = perf_counter()
        try:
            create, examples, create_device = pickle.loads(job.code)
            device: Device | None = None if create_device is None else create_device()
        except (Exception, SystemExit) as error:
            _send(connection, {"failure": preparation_failed(job.run_id, error).value})
            return
        loaded = begin

        def load() -> Strategy:
            nonlocal loaded
            created: Strategy = create()
            loaded = perf_counter()
            return created

        strategy = prepare(job.run_id, load, examples, job.seed)
        trained = perf_counter()
        if isinstance(strategy, FailureReason):
            _send(connection, {"failure": strategy.value})
            return

        timed = Timed(strategy, device)
        first = None
        for case in job.warmup:
            predict_case(job.run_id, timed, case, job.seed)
            first = timed.seconds if first is None else first
        start = {
            "load_seconds": loaded - begin,
            "training_seconds": trained - loaded if examples else None,
            "first_call_seconds": first,
        }
        _send(connection, {"start": start, **_peaks(device)})
        while True:
            try:
                index = int(connection.recv_bytes())
            except EOFError:
                return
            prediction = predict_case(job.run_id, timed, job.cases[index], job.seed)
            usage = timed.usage
            message: dict[str, object] = {
                "prediction": prediction.to_json(),
                "seconds": timed.seconds,
                "usage": None if usage is None else [usage.input_tokens, usage.output_tokens],
                **_peaks(device),
            }
            _send(connection, message)


def _peaks(device: Device | None) -> dict[str, int | None]:
    return {"ram": peak_memory(), "vram": None if device is None else device.peak_memory()}


def _send(connection: Connection, message: dict[str, object]) -> None:
    connection.send_bytes(json.dumps(message).encode())
