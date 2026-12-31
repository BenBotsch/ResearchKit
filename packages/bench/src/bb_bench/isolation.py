"""Separation of strategies from labels, network access and the shared random generator."""

import random
import socket
import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from enum import StrEnum
from pathlib import Path
from types import SimpleNamespace

_EVENTS = {
    "socket.bind",
    "socket.connect",
    "socket.getaddrinfo",
    "socket.gethostbyaddr",
    "socket.gethostbyname",
    "socket.getnameinfo",
    "socket.sendmsg",
    "socket.sendto",
}
_LOCAL_FAMILY = getattr(socket, "AF_UNIX", None)
_guard = SimpleNamespace(active=0, installed=False, role=None)


class Role(StrEnum):
    """Task of a process. One process never has both."""

    STRATEGY = "strategy"
    SCORER = "scorer"


def claim_process(role: Role) -> None:
    """Fix the role of this process until it ends.

    Raises:
        RuntimeError: If the process already has the other role.
    """
    if _guard.role not in {None, role}:
        raise RuntimeError(f"this process is a {_guard.role}, so the {role} needs its own process")
    _guard.role = role


def check_unreadable(files: Iterable[Path]) -> None:
    """Check that the permissions of the operating system keep this process from the files.

    Raises:
        ValueError: If a file can be read or is a folder.
        FileNotFoundError: If a file does not exist, because its path may be wrong.
    """
    for path in files:
        try:
            # Windows reports a folder as a missing permission, which would look like a success.
            if not path.is_dir():
                path.open("rb").close()
        except PermissionError:
            continue
        raise ValueError(f"the process of the strategy can read {path}, or it is a folder")


class NetworkBlockedError(PermissionError):
    """A strategy tried to use the network in a run without network access."""


def _audit(event: str, args: tuple[object, ...]) -> None:
    if not _guard.active or event not in _EVENTS:
        return
    # Unix sockets connect processes of the same machine and are no network access.
    if _LOCAL_FAMILY is not None and getattr(args[0], "family", None) == _LOCAL_FAMILY:
        return
    raise NetworkBlockedError(f"{event} is blocked, because the study disables the network")


@contextmanager
def network_blocked() -> Iterator[None]:
    """Reject every use of Python sockets in this process, including local addresses.

    Native libraries with their own sockets and child processes are not covered. They need
    a container without a network.
    """
    if not _guard.installed:
        # Python offers no way to remove the hook, so it is added once and switched.
        sys.addaudithook(_audit)
        _guard.installed = True
    _guard.active += 1
    try:
        yield
    finally:
        _guard.active -= 1


@contextmanager
def random_state_restored() -> Iterator[None]:
    """Restore the global generator of `random` at the end."""
    state = random.getstate()
    try:
        yield
    finally:
        random.setstate(state)
