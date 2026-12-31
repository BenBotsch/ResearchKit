"""Write the JSON Schemas of the contracts to `schemas/v1/`.

Usage: python scripts/export_schemas.py [--check]

With `--check` nothing is written, and the exit code is 1 if a file differs from the code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from bb_contracts import json_schemas

TARGET = Path(__file__).resolve().parent.parent / "schemas" / "v1"


def expected_files() -> dict[str, str]:
    """Return the content of every schema file by file name."""
    return {
        f"{name}.schema.json": json.dumps(schema, indent=2) + "\n"
        for name, schema in json_schemas().items()
    }


def differences(target: Path) -> list[str]:
    """Return the names of missing, changed and unknown files."""
    current = {path.name: path.read_text(encoding="utf-8") for path in target.glob("*")}
    expected = expected_files()
    return sorted(
        name for name in current.keys() | expected.keys() if current.get(name) != expected.get(name)
    )


def main(arguments: list[str]) -> int:
    """Check or write the files."""
    if arguments not in ([], ["--check"]):
        print("usage: export_schemas.py [--check]", file=sys.stderr)
        return 2
    if arguments:
        names = differences(TARGET)
        for name in names:
            print(f"schemas/v1/{name} differs from the code", file=sys.stderr)
        return 1 if names else 0
    for name, text in expected_files().items():
        (TARGET / name).write_text(text, encoding="utf-8", newline="\n")
    unknown = differences(TARGET)
    for name in unknown:
        print(f"schemas/v1/{name} is not exported by the code", file=sys.stderr)
    return 1 if unknown else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
