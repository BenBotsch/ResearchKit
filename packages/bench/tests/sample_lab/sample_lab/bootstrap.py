"""Composition root, the only module of the lab that creates concrete adapters."""

from collections.abc import Iterable
from pathlib import Path

from bb_bench import ApprovedStrategy, load_strategies
from bb_contracts import ComponentSpec

from sample_lab.ports import Retriever


def build_retriever(
    approved: Iterable[ApprovedStrategy], component: ComponentSpec, folder: Path
) -> Retriever:
    """Create the approved retriever for the documents in a folder."""
    return load_strategies(approved, [component])[component.ref](folder)
