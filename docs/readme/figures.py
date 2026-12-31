r"""Draw the result figure of the reference experiment and write the numbers behind it.

The script runs the two `research` commands of the README in a temporary folder, so every
number in the figure and in `results.json` comes from stored runs. Run it from the
repository root:

    uv run --with "figurekit @ git+https://github.com/BenBotsch/FigureKit@d3040f8" \
        python docs/readme/figures.py
"""

import json
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path

import figkit
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
STUDY = ROOT / "examples" / "reference_experiment" / "study.json"
LAB = "examples.reference_experiment.lab:LAB"
BASELINE = "reference-experiment.latest.s17.a1"
CANDIDATE = "reference-experiment.temporal.s17.a1"
SEED = 17


def _research(*arguments: str) -> None:
    # Each command gets its own process, because the scorer refuses to share one with a strategy.
    subprocess.run([sys.executable, "-m", "bb_bench.cli", *arguments], cwd=ROOT, check=True)


def _family_rates(run: Path) -> dict[str, float]:
    grades: dict[str, list[float]] = {}
    for line in (run / "grades.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        grades.setdefault(record["group_id"], []).extend(record["grades"]["hit_rate@1"])
    return {family: sum(values) / len(values) for family, values in sorted(grades.items())}


def measure() -> dict[str, object]:
    """Run and compare the two retrievers and return the numbers of the report."""
    with tempfile.TemporaryDirectory() as folder:
        runs, report = Path(folder) / "runs", Path(folder) / "report"
        _research("run", str(STUDY), "--lab", LAB, "--runs", str(runs), "--offline")
        _research(
            "compare", BASELINE, CANDIDATE, "--runs", str(runs), "--seed", str(SEED),
            "--out", str(report),
        )  # fmt: skip
        comparison = json.loads((report / "comparison.json").read_text(encoding="utf-8"))
        families = {
            name: _family_rates(runs / run)
            for name, run in (("latest", BASELINE), ("temporal", CANDIDATE))
        }
    return {
        "study": STUDY.relative_to(ROOT).as_posix(),
        "seed": comparison["seed"],
        "draws": comparison["draws"],
        "questions": comparison["cases"],
        "families": comparison["groups"],
        "hit_rate_by_family": families,
        "hit_rate": {
            "latest": comparison["baseline"]["estimate"],
            "temporal": comparison["candidate"]["estimate"],
        },
        "difference": comparison["difference"],
        "bootstrap95": [comparison["lower"], comparison["upper"]],
        "better": comparison["better"],
    }


def draw(results: dict, theme: figkit.Theme) -> Figure:
    """Return the hit rate by family and the difference with its interval."""
    by_family = results["hit_rate_by_family"]
    families = list(by_family["latest"])
    names = [f"Family {family}" for family in families] + ["Mean of families"]
    rows = [*range(len(families)), len(families) + 0.3]

    figure, (top, bottom) = plt.subplots(
        2, 1, figsize=(6.4, 3.9), gridspec_kw={"height_ratios": [4.4, 1], "hspace": 0.75}
    )
    for offset, slot, name in ((-0.19, 0, "latest"), (0.19, 1, "temporal")):
        values = [by_family[name][family] for family in families] + [results["hit_rate"][name]]
        bars = top.barh(
            [row + offset for row in rows], values, height=0.34, color=theme.series[slot],
            label=name,
        )  # fmt: skip
        figkit.bar_labels(top, bars, theme, fmt="{:.1f}")
    top.set_yticks(rows, names)
    top.set_ylim(rows[-1] + 0.55, -0.55)
    figkit.category_axis(top, "y")
    count = f"{results['questions']} constructed questions, a check of the mechanics"
    figkit.title(top, "Hit rate by case family", theme, subtitle=count)
    figkit.legend_top(top)

    low, high = results["bootstrap95"]
    bottom.hlines(0, low, high, color=theme.secondary, linewidth=3, alpha=0.35)
    bottom.plot(results["difference"], 0, "o", color=theme.ink, markersize=7)
    figkit.value(
        bottom, high, 0, f"  {results['difference']:.2f}, interval {low:.0f} to {high:.0f}",
        theme, ha="left", va="center",
    )  # fmt: skip
    bottom.set_yticks([0], ["Difference"])
    bottom.set_ylim(0.6, -0.6)
    figkit.category_axis(bottom, "y")
    figkit.title(bottom, "Temporal minus latest, 95 % bootstrap interval", theme)

    for axes in (top, bottom):
        axes.set_xlim(0, 1.42)
        axes.set_xticks([0, 0.25, 0.5, 0.75, 1])
        axes.spines["bottom"].set_bounds(0, 1)
        figkit.grid(axes, "x")
    return figure


def main() -> None:
    """Write `results.json` and the figure in a light and a dark version."""
    results = measure()
    (OUT / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    figkit.render(OUT, "results", partial(draw, results), outputs=(figkit.SVG,))


if __name__ == "__main__":
    main()
