"""The export must notice every difference between the files and the code."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "export_schemas.py"


@pytest.fixture
def export(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_schemas", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "TARGET", tmp_path)
    return module


def test_check_finds_missing_changed_and_unknown_files(export: ModuleType, tmp_path: Path) -> None:
    assert export.main(["--check"]) == 1
    assert not list(tmp_path.iterdir())  # The check writes nothing.
    assert export.main([]) == 0
    assert export.main(["--check"]) == 0
    (tmp_path / "score.schema.json").write_text("{}\n", encoding="utf-8")
    (tmp_path / "review.schema.json").unlink()
    (tmp_path / "old.schema.json").write_text("{}\n", encoding="utf-8")
    changed = ["old.schema.json", "review.schema.json", "score.schema.json"]
    assert export.differences(tmp_path) == changed


def test_unknown_file_is_kept_and_reported(export: ModuleType, tmp_path: Path) -> None:
    (tmp_path / "old.schema.json").write_text("{}\n", encoding="utf-8")
    assert export.main([]) == 1
    assert (tmp_path / "old.schema.json").exists()


def test_unknown_argument(export: ModuleType) -> None:
    assert export.main(["--chek"]) == 2
