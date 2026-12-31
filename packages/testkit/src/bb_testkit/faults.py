"""Faults that a consumer injects on purpose."""

import multiprocessing
import os
import time
from collections.abc import Callable, Iterable, Sequence
from enum import StrEnum
from pathlib import Path

from bb_bench import Abstention, Answer, Example, Strategy
from bb_contracts import canonical_json, parse_json

_HANG_SECONDS = 60


class Fault(StrEnum):
    """Fault of a strategy. The comment names the reason code that the runner stores."""

    ERROR = "error"  # strategy_error
    TIMEOUT = "timeout"  # resource_timeout, raised by the strategy itself
    HANG = "hang"  # resource_timeout, if the protocol has a time limit
    OUT_OF_MEMORY = "out_of_memory"  # resource_out_of_memory
    CRASH = "crash"  # strategy_crashed, needs a run with a protocol
    INVALID_OUTPUT = "invalid_output"  # invalid_output


class Faulty:
    """Strategy that fails for some inputs and otherwise passes them on.

    Use `functools.partial(Faulty, create, fault, inputs)` as its factory, which can be
    imported by the process of a run with time limits.
    """

    def __init__(
        self,
        create: Callable[[], Strategy],
        fault: Fault,
        inputs: Iterable[object] | None = None,
    ) -> None:
        """Create the wrapped strategy.

        Args:
            create: Factory of the wrapped strategy.
            fault: Fault to inject.
            inputs: Inputs that trigger the fault, by default all of them.
        """
        self._strategy = create()
        self._fault = Fault(fault)
        self._inputs = None if inputs is None else {canonical_json(item) for item in inputs}

    def fit(self, examples: Sequence[Example], *, seed: int) -> None:
        """Train the wrapped strategy without a fault."""
        self._strategy.fit(examples, seed=seed)  # type: ignore[attr-defined]

    def predict(self, data: object, *, seed: int) -> Answer | Abstention:
        """Fail or return the answer of the wrapped strategy."""
        if self._inputs is None or canonical_json(data) in self._inputs:
            return _fail(self._fault)
        return self._strategy.predict(data, seed=seed)


def _fail(fault: Fault) -> Answer:
    match fault:
        case Fault.TIMEOUT:
            raise TimeoutError("injected timeout")
        case Fault.HANG:
            # The end keeps a test without a time limit from waiting forever.
            time.sleep(_HANG_SECONDS)
            raise TimeoutError("injected hang without a time limit")
        case Fault.OUT_OF_MEMORY:
            raise MemoryError("injected lack of memory")
        case Fault.CRASH:
            if multiprocessing.parent_process() is None:
                raise RuntimeError("a crash would end the tests, so the run needs its protocol")
            os._exit(1)
        case Fault.INVALID_OUTPUT:
            return Answer(float("nan"))
        case Fault.ERROR:
            raise RuntimeError("injected error")


def damage_file(path: Path) -> None:
    """Change one byte in the middle of a file. Its size stays the same.

    Raises:
        ValueError: If the file is empty.
        OSError: If the file cannot be read or written.
    """
    content = bytearray(path.read_bytes())
    if not content:
        raise ValueError(f"{path} is empty")
    content[len(content) // 2] ^= 0xFF
    path.write_bytes(content)


def with_version(text: str | bytes, version: str) -> bytes:
    """Return a JSON document with another `schema_version`.

    Raises:
        ValueError: If the text is no JSON object with a different `schema_version`.
    """
    data = parse_json(text)
    if not isinstance(data, dict) or data.get("schema_version") in {None, version}:
        raise ValueError(f"the document has no schema_version other than {version!r}")
    return canonical_json({**data, "schema_version": version})
