"""Strategies and a device that another process can import."""

import os
import random
import socket
import time
from collections.abc import Callable, Sequence
from typing import Any

from bb_bench import Abstention, Answer, Example, Usage


class Echo:
    """Answer with the day of the input. Subclasses change one step."""

    def predict(self, data: Any, *, seed: int) -> Answer | Abstention:
        if data["at"] == "2024-01-01":
            self.special()
        return Answer(data["at"])

    def special(self) -> None:
        """Handle the second evaluated case."""


class Hang(Echo):
    def special(self) -> None:
        time.sleep(600)


class Crash(Echo):
    def special(self) -> None:
        os._exit(3)


class Broken(Echo):
    def special(self) -> None:
        raise KeyError("text of a case")


class Online(Echo):
    def special(self) -> None:
        socket.getaddrinfo("127.0.0.1", 80)


class Noise:
    """Use random numbers in every step."""

    def __init__(self) -> None:
        self.start = random.random()
        self.learned = 0.0

    def fit(self, examples: Sequence[Example], *, seed: int) -> None:
        self.learned = random.random() + len(examples)

    def predict(self, data: Any, *, seed: int) -> Answer:
        return Answer([self.start, self.learned, seed, random.random()])


class SlowStart(Echo):
    """Need long for the training and for the first call only."""

    def __init__(self) -> None:
        self.calls = 0

    def fit(self, examples: Sequence[Example], *, seed: int) -> None:
        time.sleep(0.2)

    def predict(self, data: Any, *, seed: int) -> Answer | Abstention:
        self.calls += 1
        if self.calls == 1:
            time.sleep(0.5)
        return super().predict(data, seed=seed)


class Tokens(Echo):
    def predict(self, data: Any, *, seed: int) -> Answer | Abstention:
        if data["at"] == "2024-05-01":
            return Abstention("no_source", usage=Usage(10, 0))
        return Answer(data["at"], usage=Usage(100, 20))


class Large(Echo):
    def special(self) -> None:
        bytearray(b"x") * (300 * 2**20)


def hang() -> Echo:
    time.sleep(600)
    return Echo()


def fail() -> Echo:
    raise MemoryError


def exit_at_once() -> Echo:
    os._exit(3)


class FakeDevice:
    """Device whose highest memory grows with each question."""

    def __init__(self) -> None:
        self.peak = 0

    def synchronize(self) -> None:
        pass

    def peak_memory(self) -> int:
        self.peak += 1024
        return self.peak


FACTORIES: dict[str, Callable[[], Any]] = {"local": lambda: Hang()}  # noqa: PLW0108
