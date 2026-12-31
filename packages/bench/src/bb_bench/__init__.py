"""Deterministic benchmark runner and paired statistics."""

from bb_bench.catalogue import STRATEGY_GROUP, ApprovedStrategy, load_strategies
from bb_bench.environment import current_environment, digest_files
from bb_bench.isolation import NetworkBlockedError
from bb_bench.runner import (
    Abstention,
    Answer,
    Case,
    Example,
    FailureReason,
    Strategy,
    Trainable,
    execute,
)
from bb_bench.runs import RunRecord, RunState
from bb_bench.scorer import ANSWERED, COVERAGE, Grader, Label, score
from bb_bench.statistics import (
    PairedDifference,
    Score,
    Weighting,
    paired_difference,
    wilson_interval,
)

__all__ = [
    "ANSWERED",
    "COVERAGE",
    "STRATEGY_GROUP",
    "Abstention",
    "Answer",
    "ApprovedStrategy",
    "Case",
    "Example",
    "FailureReason",
    "Grader",
    "Label",
    "NetworkBlockedError",
    "PairedDifference",
    "RunRecord",
    "RunState",
    "Score",
    "Strategy",
    "Trainable",
    "Weighting",
    "current_environment",
    "digest_files",
    "execute",
    "load_strategies",
    "paired_difference",
    "score",
    "wilson_interval",
]
