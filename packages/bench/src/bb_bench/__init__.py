"""Deterministic benchmark runner and paired statistics."""

from bb_bench.catalogue import STRATEGY_GROUP, ApprovedStrategy, load_strategies
from bb_bench.statistics import (
    PairedDifference,
    Score,
    Weighting,
    paired_difference,
    wilson_interval,
)

__all__ = [
    "STRATEGY_GROUP",
    "ApprovedStrategy",
    "PairedDifference",
    "Score",
    "Weighting",
    "load_strategies",
    "paired_difference",
    "wilson_interval",
]
