"""Build or verify a folder with all wheels that a lab needs without a registry.

Usage: python scripts/wheel_archive.py build|verify FOLDER

The folder contains the wheels of this repository, the wheels to build and run them,
`requirements.txt` with their hashes, `sbom.json` and `SHA256SUMS`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from hashlib import sha256
from pathlib import Path
from typing import Any
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "https://pypi.org/simple"
FILES = "https://files.pythonhosted.org/"
SUMS = "SHA256SUMS"
SBOM = "sbom.json"
REQUIREMENTS = "requirements.txt"
_SUM = re.compile(r"([0-9a-f]{64}) [ *]([A-Za-z0-9_.+-]+)")

type Json = dict[str, Any]


def unknown_suppliers(lock: Json) -> list[str]:
    """Return every package of a lockfile that does not come from an approved place.

    Only PyPI is approved, and the packages of this repository may only come from itself.
    """
    members = set(lock["manifest"]["members"])
    problems = []
    for package in lock["package"]:
        name, source = package["name"], package["source"]
        if name in members:
            if source != {"editable": f"packages/{name.removeprefix('bb-research-')}"}:
                problems.append(f"{name} does not come from this repository")
        elif source != {"registry": REGISTRY}:
            problems.append(f"{name} comes from an unknown supplier")
        elif not all(wheel["url"].startswith(FILES) for wheel in package.get("wheels", [])):
            problems.append(f"{name} has a file from an unknown supplier")
    return problems


def build(folder: Path) -> str:
    """Create the archive in a new folder and return the digest of `SHA256SUMS`.

    The wheels of this repository are built with the archived tools and without a registry.

    Raises:
        ValueError: If a supplier is unknown or a download differs from the lockfile.
        FileExistsError: If the folder exists.
        subprocess.CalledProcessError: If uv fails.
    """
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    if problems := unknown_suppliers(lock):
        raise ValueError("; ".join(problems))
    sbom = _export_sbom()
    folder.mkdir(parents=True)

    locked = {(package["name"], package["version"]): package for package in lock["package"]}
    external = [item for item in sbom["components"] if item.get("purl")]
    for item in external:
        wheel = _universal_wheel(locked[item["name"], item["version"]])
        content = download(wheel["url"])
        if f"sha256:{sha256(content).hexdigest()}" != wheel["hash"]:
            raise ValueError(f"the download of {item['name']} differs from the lockfile")
        (folder / wheel["url"].rpartition("/")[2]).write_bytes(content)
    requirements = folder / REQUIREMENTS
    _write(requirements, _pinned(folder, external))
    _uv(
        *("build", "--all-packages", "--wheel", "--no-sources", "--out-dir", folder),
        *("--no-index", "--find-links", folder, "--no-create-gitignore"),
        *("--build-constraints", requirements, "--require-hashes"),
    )

    _write(requirements, _pinned(folder, sbom["components"]))
    for item in sbom["components"]:
        digest = _digest(_wheel_of(folder, item))
        item["hashes"] = [{"alg": "SHA-256", "content": digest}]
    _write(folder / SBOM, json.dumps(sbom, indent=2) + "\n")
    files = sorted(path for path in folder.iterdir())
    _write(folder / SUMS, "".join(f"{_digest(path)}  {path.name}\n" for path in files))
    return _digest(folder / SUMS)


def verify(folder: Path) -> list[str]:
    """Return everything that is missing, changed or not declared in an archive."""
    try:
        lines = (folder / SUMS).read_text(encoding="utf-8").splitlines()
        sums = {}
        for line in lines:
            match = _SUM.fullmatch(line)
            if not match or match[2] in sums:
                return [f"{SUMS} is damaged"]
            sums[match[2]] = match[1]
        files = {path.name: path for path in folder.iterdir() if path.name != SUMS}
        problems = [f"{name} is missing" for name in sorted(sums.keys() - files.keys())]
        problems += [f"{name} is not declared" for name in sorted(files.keys() - sums.keys())]
        for name in sorted(files.keys() & sums.keys()):
            if not files[name].is_file() or _digest(files[name]) != sums[name]:
                problems.append(f"{name} was changed")
        if problems:
            return problems
        declared = {
            digest["content"]
            for item in json.loads(files[SBOM].read_bytes())["components"]
            for digest in item["hashes"]
        }
    except (OSError, UnicodeDecodeError, ValueError, KeyError) as error:
        return [f"the archive cannot be read: {type(error).__name__} {error}"]
    wheels = {name: digest for name, digest in sums.items() if name.endswith(".whl")}
    problems = [f"{name} is not in {SBOM}" for name in wheels if wheels[name] not in declared]
    if len(declared) != len(wheels):
        problems.append(f"{SBOM} and the wheels do not match")
    return problems


def download(url: str) -> bytes:
    """Return the content of a file from the registry."""
    with urlopen(url, timeout=60) as response:
        content: bytes = response.read()
    return content


def _export_sbom() -> Json:
    """Return the software of the archive as CycloneDX without the time of the export."""
    sbom: Json = json.loads(
        _uv(
            *("export", "--frozen", "--all-packages", "--no-dev", "--group", "build"),
            *("--format", "cyclonedx1.5"),
        )
    )
    # Both fields are optional and would give every archive another digest.
    del sbom["serialNumber"], sbom["metadata"]["timestamp"]
    return sbom


def _universal_wheel(package: Json) -> Json:
    for wheel in package.get("wheels", []):
        if wheel["url"].endswith("-none-any.whl"):
            found: Json = wheel
            return found
    raise ValueError(f"{package['name']} has no wheel for all platforms")


def _wheel_of(folder: Path, component: Json) -> Path:
    name = component["name"].replace("-", "_")
    (wheel,) = folder.glob(f"{name}-{component['version']}-*.whl")
    return wheel


def _pinned(folder: Path, components: list[Json]) -> str:
    return "".join(
        f"{item['name']}=={item['version']} --hash=sha256:{_digest(_wheel_of(folder, item))}\n"
        for item in sorted(components, key=lambda item: str(item["name"]))
    )


def _digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def _uv(*arguments: str | Path) -> str:
    command = os.environ.get("UV") or shutil.which("uv") or "uv"
    return subprocess.run(
        [command, *map(str, arguments)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout


def main(arguments: list[str]) -> int:
    """Build or verify an archive."""
    match arguments:
        case ["build", folder]:
            try:
                digest = build(Path(folder).resolve())
            except (OSError, ValueError, subprocess.CalledProcessError) as error:
                print(error, file=sys.stderr)
                return 1
            print(f"{SUMS} sha256:{digest}")
            return 0
        case ["verify", folder]:
            problems = verify(Path(folder))
            for problem in problems:
                print(problem, file=sys.stderr)
            if not problems:
                print(f"{SUMS} sha256:{_digest(Path(folder) / SUMS)}")
            return 1 if problems else 0
        case _:
            print("usage: wheel_archive.py build|verify FOLDER", file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
