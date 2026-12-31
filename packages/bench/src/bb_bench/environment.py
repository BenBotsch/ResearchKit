"""Digests of files and versions of the installed software."""

import platform
from hashlib import file_digest, sha256
from pathlib import Path

from bb_contracts import Digest, Environment, Reference, digest_of

from bb_bench._packages import installed_packages


def current_environment(ref: Reference, lockfile: Path) -> Environment:
    """Describe the running interpreter and its installed packages.

    Args:
        ref: Name and version of the environment.
        lockfile: Lockfile that the installation was created from.

    Raises:
        ValueError: If a package is installed in two versions.
        OSError: If the lockfile cannot be read.
    """
    software = {"python": platform.python_version()}
    for name, package in installed_packages():
        if software.setdefault(name, package.version) != package.version:
            raise ValueError(f"{name} is installed in two versions")
    lock_digest = Digest(sha256(lockfile.read_bytes()).hexdigest())
    return Environment(ref, lock_digest, tuple(software.items()))


def digest_files(root: Path) -> Digest:
    """Return one digest for a file or for all files in a folder, with their names.

    `__pycache__` is left out, because Python writes it during a run.

    Raises:
        ValueError: If there is no file.
        OSError: If a file cannot be read.
    """
    files = [root] if root.is_file() else [path for path in root.rglob("*") if path.is_file()]
    digests: dict[str, str] = {}
    for path in files:
        name = path.relative_to(root.parent if root.is_file() else root)
        if "__pycache__" not in name.parts:
            with path.open("rb") as file:
                digests[name.as_posix()] = file_digest(file, "sha256").hexdigest()
    if not digests:
        raise ValueError(f"no file in {root}")
    return digest_of(digests)
