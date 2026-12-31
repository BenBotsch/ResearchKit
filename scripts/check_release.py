"""Check that a tag, the package versions and the changelog agree before a release.

Usage: python scripts/check_release.py v0.1.0
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

# The testkit and the artifact store have their own versions and are not published yet.
RELEASED = ("contracts", "bench")
TAG_PATTERN = re.compile(r"v([0-9]+\.[0-9]+\.[0-9]+)")


def check_release(root: Path, tag: str) -> list[str]:
    """Return all reasons against publishing the tag."""
    match = TAG_PATTERN.fullmatch(tag)
    if not match:
        return [f"the tag {tag!r} does not have the form v1.2.3"]
    version = match[1]
    problems = []
    for name in RELEASED:
        path = root / "packages" / name / "pyproject.toml"
        project = tomllib.loads(path.read_text(encoding="utf-8"))["project"]
        if project["version"] != version:
            problems.append(f"{project['name']} has version {project['version']}, not {version}")
        problems += [
            f"{project['name']} depends on a development version: {dependency}"
            for dependency in project["dependencies"]
            if ".dev" in dependency
        ]
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    if not re.search(rf"^## {re.escape(version)} \(\d{{4}}-\d{{2}}-\d{{2}}\)$", changelog, re.M):
        problems.append(f"CHANGELOG.md has no dated section for {version}")
    return problems


if __name__ == "__main__":
    found = check_release(Path(__file__).resolve().parent.parent, *sys.argv[1:2] or [""])
    print("\n".join(found) or "the release is consistent")
    sys.exit(bool(found))
