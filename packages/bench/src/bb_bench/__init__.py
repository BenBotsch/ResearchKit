"""Deterministic benchmark runner and paired statistics."""

from bb_bench.catalogue import STRATEGY_GROUP, ApprovedStrategy, load_strategies
from bb_bench.comparison import Blocks, Comparison, Side, compare
from bb_bench.environment import current_environment, digest_files
from bb_bench.isolation import NetworkBlockedError
from bb_bench.lab import Lab
from bb_bench.resources import (
    Change,
    Device,
    Machine,
    Measurement,
    Price,
    Reading,
    ResourceComparison,
    Resources,
    Timed,
    compare_resources,
    current_machine,
)
from bb_bench.runner import execute
from bb_bench.runs import ComparisonBlockedError, RunRecord, RunState
from bb_bench.scorer import ANSWERED, COVERAGE, Grader, Label, score
from bb_bench.statistics import (
    McNemar,
    PairedDifference,
    Score,
    Weighting,
    average_precision,
    holm,
    mcnemar,
    paired_difference,
    wilson_interval,
)
from bb_bench.store import add_run, open_store
from bb_bench.strategy import (
    Abstention,
    Answer,
    Case,
    Example,
    FailureReason,
    Strategy,
    Trainable,
    Usage,
)

__all__ = [
    "ANSWERED",
    "COVERAGE",
    "STRATEGY_GROUP",
    "Abstention",
    "Answer",
    "ApprovedStrategy",
    "Blocks",
    "Case",
    "Change",
    "Comparison",
    "ComparisonBlockedError",
    "Device",
    "Example",
    "FailureReason",
    "Grader",
    "Lab",
    "Label",
    "Machine",
    "McNemar",
    "Measurement",
    "NetworkBlockedError",
    "PairedDifference",
    "Price",
    "Reading",
    "ResourceComparison",
    "Resources",
    "RunRecord",
    "RunState",
    "Score",
    "Side",
    "Strategy",
    "Timed",
    "Trainable",
    "Usage",
    "Weighting",
    "add_run",
    "average_precision",
    "compare",
    "compare_resources",
    "current_environment",
    "current_machine",
    "digest_files",
    "execute",
    "holm",
    "load_strategies",
    "mcnemar",
    "open_store",
    "paired_difference",
    "score",
    "wilson_interval",
]
