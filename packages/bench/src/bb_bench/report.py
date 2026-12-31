"""Readable report of a comparison."""

from collections import Counter
from collections.abc import Mapping, Sequence

from bb_contracts import CaseId, Pin, Prediction, PredictionStatus

from bb_bench.comparison import Comparison, Side


def render_report(
    comparison: Comparison,
    baseline: Mapping[CaseId, Prediction],
    candidate: Mapping[CaseId, Prediction],
) -> str:
    """Return the comparison as Markdown, without any case and without any label.

    Args:
        comparison: Result of `compare`.
        baseline: Predictions of the baseline.
        candidate: Predictions of the candidate.
    """
    metric, sides = comparison.metric, (comparison.baseline, comparison.candidate)
    outcomes = [_outcomes(side) for side in (baseline, candidate)]
    lines = [
        f"# {comparison.candidate.run_id} compared with {comparison.baseline.run_id}",
        "",
        "## Test population",
        "",
        *_table(
            ("Field", "Value"),
            [
                ("Protocol", _pin(comparison.protocol_ref)),
                ("Split", _pin(comparison.split_ref)),
                ("Partition", comparison.partition),
                ("Independent groups", str(comparison.groups)),
                ("Planned cases", str(comparison.cases)),
                ("Population", metric.population),
            ],
        ),
        "",
        "## Metric",
        "",
        f"The metric is {metric.ref} in the unit {metric.unit}, and a "
        f"{metric.direction.value} value is better. The estimate gives equal weight to the "
        f"{comparison.weighting.value}.",
        "",
        *_table(
            ("Value", "Baseline", "Candidate"),
            [
                ("Estimate", *(_number(side.estimate) for side in sides)),
                ("All planned cases", *(_number(side.score) for side in sides)),
                ("Coverage", *(_number(side.coverage) for side in sides)),
            ],
        ),
        "",
        f"The difference is {_number(comparison.difference)}. {_interval(comparison)} "
        f"{_verdict(comparison)}",
        "",
        "## Failures and abstentions",
        "",
        *_table(
            ("Outcome", "Baseline", "Candidate"),
            [
                (name, *(str(outcome[name]) for outcome in outcomes))
                for name in dict.fromkeys(["ok", *sorted(outcomes[0] | outcomes[1])])
            ],
        ),
        "",
        "## Limits",
        "",
        f"The interval comes from {comparison.groups} independent groups. With few groups it is "
        "unreliable, and the result does not extend to other data.",
    ]
    if comparison.context:
        lines[-1] += (
            f" The runs also differ in {', '.join(f'`{name}`' for name in comparison.context)}, "
            "so the difference includes the effect of these fields."
        )
    return "\n".join(lines) + "\n"


def summary(comparison: Comparison) -> list[str]:
    """Return the most important lines for the terminal."""
    return [
        *(_side(name, side) for name, side in _sides(comparison)),
        f"difference {_number(comparison.difference)} in {comparison.metric.ref} "
        f"over {comparison.groups} groups and {comparison.cases} cases",
        f"{_interval(comparison)} {_verdict(comparison)}",
    ]


def _sides(comparison: Comparison) -> tuple[tuple[str, Side], tuple[str, Side]]:
    return ("baseline", comparison.baseline), ("candidate", comparison.candidate)


def _side(name: str, side: Side) -> str:
    return (
        f"{name} {side.run_id}: estimate {_number(side.estimate)}, "
        f"coverage {_number(side.coverage)}"
    )


def _interval(comparison: Comparison) -> str:
    if comparison.interval is None:
        return f"There is no interval because of `{comparison.reason_code}`."
    lower, upper = comparison.interval
    return (
        f"The 95 percent bootstrap interval reaches from {_number(lower)} to {_number(upper)} "
        f"with {comparison.draws} draws and seed {comparison.seed}."
    )


def _verdict(comparison: Comparison) -> str:
    if comparison.better is not None:
        return f"It favours the {comparison.better}."
    return "The comparison does not favour either run."


def _outcomes(predictions: Mapping[CaseId, Prediction]) -> Counter[str]:
    return Counter(
        "ok" if item.status is PredictionStatus.OK else f"{item.status.value}, {item.reason_code}"
        for item in predictions.values()
    )


def _pin(pin: Pin) -> str:
    return f"{pin.ref} with the digest `{str(pin.digest)[:12]}`"


def _number(value: float) -> str:
    return f"{value:.4g}"


def _table(head: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    lines = [head, ["---"] * len(head), *rows]
    return [
        f"| {' | '.join(cell.replace('|', chr(92) + '|') for cell in line)} |" for line in lines
    ]
