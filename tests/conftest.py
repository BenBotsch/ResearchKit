"""One archive of all wheels for the tests that install them."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from wheel_archive import build


@pytest.fixture(scope="session")
def archive(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build the archive once. Tests that change it use a copy."""
    folder = tmp_path_factory.mktemp("wheels") / "archive"
    build(folder)
    return folder
