"""Installed packages of the running interpreter."""

import re
import sys
from collections.abc import Iterable
from importlib.metadata import Distribution, distributions


def installed_packages() -> Iterable[tuple[str, Distribution]]:
    """Return every installed package with its normalized name.

    `importlib.metadata.entry_points` hides a second copy of a package, so the packages are
    read one by one. A folder that is listed twice in `sys.path` counts once.
    """
    for package in distributions(path=list(dict.fromkeys(sys.path))):
        yield normalized(str(package.name)), package


def normalized(name: str) -> str:
    """Return the normalized form of a package name as defined by PyPA."""
    return re.sub(r"[-_.]+", "-", name).lower()
