"""The packages must import only what their boundary allows."""

import ast
import sys
from pathlib import Path

import pytest

PACKAGES = Path(__file__).resolve().parent.parent / "packages"

# Adding a third-party import means adding it here and to the dependencies of the package.
ALLOWED = {
    "contracts": set(),
    "bench": {"bb_contracts"},
    "artifacts": {"bb_contracts"},
    "interview": {"bb_contracts"},
    "testkit": {"bb_contracts", "bb_bench", "bb_interview"},
}


def foreign_imports(source: str, own: str) -> set[str]:
    """Return imported top-level modules outside the standard library and the package itself."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {alias.name.partition(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.partition(".")[0])
    return found - sys.stdlib_module_names - {own}


def test_every_package_has_a_boundary() -> None:
    assert {path.parent.name for path in PACKAGES.glob("*/pyproject.toml")} == ALLOWED.keys()


@pytest.mark.parametrize("name", sorted(ALLOWED))
def test_import_boundaries(name: str) -> None:
    files = sorted((PACKAGES / name / "src").rglob("*.py"))
    assert files
    for path in files:
        extra = foreign_imports(path.read_text(encoding="utf-8"), f"bb_{name}") - ALLOWED[name]
        assert not extra, f"{path.name} imports {sorted(extra)}"


def test_forbidden_import_is_detected() -> None:
    source = "import json\nimport torch.nn\nfrom bb_bench import x\nfrom . import y\n"
    assert foreign_imports(source, "bb_contracts") == {"torch", "bb_bench"}
