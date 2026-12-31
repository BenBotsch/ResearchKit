"""Report where repositories have drifted away from the template of a shared file.

Usage: python scripts/template_drift.py [--root FOLDER] [--ref REF]

The script reads commits of local clones and never writes a file. It exits with status 0
when the report is complete, whatever it found, and with status 2 when the list of shared
files is wrong.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import re
import subprocess
import sys
import tomllib
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
CONFIG = HERE.with_suffix(".toml")


class ConfigError(Exception):
    """The list of shared files does not fit the templates."""


@dataclass(frozen=True)
class Row:
    """The state of one shared file in one repository."""

    shared: str
    repository: str
    status: str
    detail: str = ""


def git(repository: Path, *arguments: str) -> str | None:
    """Return the output of a reading git command, or None if it fails."""
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments], capture_output=True, check=False
    )
    if result.returncode:
        return None
    return result.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")


def commit_of(repository: Path, ref: str) -> str | None:
    """Return the short commit of the ref, or None without a clone that has it."""
    if not (repository / ".git").exists():
        return None
    commit = git(repository, "rev-parse", "--verify", "--quiet", "--short", f"{ref}^{{commit}}")
    return commit.strip() if commit else None


def structure(value: object) -> str:
    """Return a syntax tree as text that is the same in every supported Python version.

    `ast.dump` writes empty fields in Python 3.12 and omits them from 3.13 on, which would
    change the fingerprint of an unchanged deviation.
    """
    if isinstance(value, ast.AST):
        fields = (
            f"{name}={structure(item)}"
            for name, item in ast.iter_fields(value)
            if item is not None and item != []
        )
        return f"{type(value).__name__}({', '.join(fields)})"
    if isinstance(value, list):
        return f"[{', '.join(structure(item) for item in value)}]"
    return repr(value)


def definitions(text: str, names: list[str]) -> dict[str, str]:
    """Return the named top-level functions and classes without comments and formatting.

    A leading underscore is ignored, because it does not change the behaviour.
    """
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {}
    found = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            node.name = node.name.lstrip("_")
            if node.name in names:
                found[node.name] = structure(node)
    return found


def shared_parts(text: str, entry: dict[str, Any]) -> dict[str, str]:
    """Return the parts of a file that the entry declares as shared."""
    if "definitions" in entry:
        return definitions(text, entry["definitions"])
    if "patterns" in entry:
        return {
            match: match for pattern in entry["patterns"] for match in re.findall(pattern, text)
        }
    return {"file": text}


def check_template(entry: dict[str, Any], text: str | None) -> dict[str, str]:
    """Return the shared parts of the template, which must contain everything that is listed."""
    if text is None:
        raise ConfigError(f"{entry['name']}: the template has no file {entry['path']}")
    parts = shared_parts(text, entry)
    absent = [name for name in entry.get("definitions", []) if name not in parts]
    absent += [item for item in entry.get("patterns", []) if not re.search(item, text)]
    if absent:
        raise ConfigError(f"{entry['name']}: the template does not contain {', '.join(absent)}")
    return parts


def fingerprint(expected: dict[str, str], actual: dict[str, str] | None) -> str:
    """Identify one deviation, so that a later change on either side is reported again."""
    content = repr((sorted(expected.items()), None if actual is None else sorted(actual.items())))
    return hashlib.sha256(content.encode()).hexdigest()[:12]


def compare(
    entry: dict[str, Any], repository: str, expected: dict[str, str], text: str | None
) -> Row:
    """Compare the shared parts of one consumer with the template."""
    actual = None if text is None else shared_parts(text, entry)
    if actual == expected:
        return Row(entry["name"], repository, "identical")
    mark = fingerprint(expected, actual)
    recorded = entry.get("deviations", {}).get(repository)
    if recorded and recorded["fingerprint"] == mark:
        return Row(entry["name"], repository, "recorded", recorded["reason"])
    if actual is None:
        status, detail = "missing", ""
    else:
        differing = sorted(
            name
            for name in expected.keys() | actual.keys()
            if expected.get(name) != actual.get(name)
        )
        status, detail = "changed", ", ".join(differing) + " "
    note = ", the recorded deviation is outdated" if recorded else ""
    return Row(entry["name"], repository, status, f"{detail}[{mark}]{note}")


def report(config: dict[str, Any], root: Path, ref: str) -> Iterator[Row]:
    """Yield one row for each shared file and consumer."""
    for entry in config["shared"]:
        consumers: dict[str, str] = entry["consumers"]
        unknown = entry.get("deviations", {}).keys() - consumers.keys()
        if unknown:
            raise ConfigError(f"{entry['name']}: deviation without consumer {sorted(unknown)}")
        template = root / entry["template"]
        if commit_of(template, ref) is None:
            for repository in consumers:
                yield Row(entry["name"], repository, "unavailable", f"no template at {ref}")
            continue
        expected = check_template(entry, git(template, "show", f"{ref}:{entry['path']}"))
        for repository, path in consumers.items():
            if commit_of(root / repository, ref) is None:
                yield Row(entry["name"], repository, "unavailable", f"no local clone with {ref}")
                continue
            text = git(root / repository, "show", f"{ref}:{path}")
            yield compare(entry, repository, expected, text)


def main(arguments: list[str] | None = None) -> int:
    """Print the report for the clones next to this repository."""
    parser = argparse.ArgumentParser(description="Report drift between templates and consumers.")
    parser.add_argument("--root", type=Path, default=HERE.parents[2], help="folder of the clones")
    parser.add_argument("--ref", default="origin/develop", help="commit that is read in each clone")
    parser.add_argument("--config", type=Path, default=CONFIG, help="list of shared files")
    options = parser.parse_args(arguments)
    config = tomllib.loads(options.config.read_text(encoding="utf-8"))
    try:
        rows = list(report(config, options.root, options.ref))
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 2
    for row in rows:
        print(f"{row.status:<12}{row.shared:<20}{row.repository:<28}{row.detail}".rstrip())
    names = {entry["template"] for entry in config["shared"]} | {row.repository for row in rows}
    commits = {name: commit_of(options.root / name, options.ref) for name in sorted(names)}
    print(
        "\nCommits: " + ", ".join(f"{name} {commit}" for name, commit in commits.items() if commit)
    )
    counts = Counter(row.status for row in rows)
    print("Summary: " + ", ".join(f"{number} {status}" for status, number in counts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
