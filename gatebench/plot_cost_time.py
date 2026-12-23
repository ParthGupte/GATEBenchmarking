"""
Generation cost and generation time figures (the graphical companions to
Tables I and II).

Values are summed per (paper, model, year) across that paper's 65 questions,
so they are the total dollars/minutes spent benchmarking one model on one
paper -- not a per-question average. Rows with a null time/cost (buffer
questions that were never queried) are excluded from the sum.

Cost and time are the figures reported by the API provider for each
generation; see data/README.md.

Run:  python -m gatebench.plot_cost_time [--no-titles]

--no-titles omits the titles and writes to figures/no_titles/ instead.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from gatebench.config import (
    EXAM_DURATION_MIN, MODEL_DIR_LABELS, MODELS, PAPERS, RESULTS_DIR, YEARS,
)
from gatebench.plotstyle import (
    BLUE, GRID_FIGSIZE, NARROW, ORANGE, bar_style, figure_args, figure_legend,
    finish, grouped_bar, new_figure, style_axes,
)

BAR_WIDTH = 0.4


def _iter_rows():
    for path in sorted(RESULTS_DIR.glob("*/*/*.json")):
        model_dir, year, filename = path.parts[-3], path.parts[-2], path.parts[-1]
        model_label = MODEL_DIR_LABELS.get(model_dir)
        paper = Path(filename).stem.split("_")[0]
        if model_label is None or year not in YEARS or paper not in PAPERS:
            continue
        for row in json.load(open(path)):
            if row["question_type"] is None:
                continue
            yield model_label, paper, year, row


def compute_totals(field: str) -> dict[tuple[str, str, str], float]:
    sums = defaultdict(float)
    for model_label, paper, year, row in _iter_rows():
        value = row.get(field)
        if value is None:
            continue
        sums[(paper, model_label, year)] += value
    return dict(sums)


def compute_averages_by_model(field: str) -> dict[tuple[str, str], float]:
    """(model, year) -> average per question, across all papers."""
    sums = defaultdict(lambda: [0.0, 0])
    for model_label, _paper, year, row in _iter_rows():
        value = row.get(field)
        if value is None:
            continue
        sums[(model_label, year)][0] += value
        sums[(model_label, year)][1] += 1
    return {k: (v[0] / v[1] if v[1] else 0.0) for k, v in sums.items()}


def compute_averages_by_paper(field: str) -> dict[tuple[str, str], float]:
    """(paper, year) -> average per question, across all models."""
    sums = defaultdict(lambda: [0.0, 0])
    for _model_label, paper, year, row in _iter_rows():
        value = row.get(field)
        if value is None:
            continue
        sums[(paper, year)][0] += value
        sums[(paper, year)][1] += 1
    return {k: (v[0] / v[1] if v[1] else 0.0) for k, v in sums.items()}


def plot_grid(outdir, fname, title, ylabel, totals, fmt,
              reference_line=None, reference_label=None):
    """3x2 grid, one panel per paper. title=None draws no figure title
    (per-paper panel labels stay). One legend is shared by all panels."""
    fig, axes = new_figure(GRID_FIGSIZE, 3, 2)
    labelled = []
    line = None
    for ax, paper in zip(axes.flatten(), PAPERS):
        vals_2025 = [totals.get((paper, m, "2025"), 0.0) for m in MODELS]
        vals_2026 = [totals.get((paper, m, "2026"), 0.0) for m in MODELS]

        x = style_axes(ax, MODELS, "MODEL", ylabel)
        bars_2025 = ax.bar(x - BAR_WIDTH / 2, vals_2025, BAR_WIDTH, **bar_style(BLUE))
        bars_2026 = ax.bar(x + BAR_WIDTH / 2, vals_2026, BAR_WIDTH, **bar_style(ORANGE))
        labelled += [(ax, bars_2025, fmt), (ax, bars_2026, fmt)]

        top = max(vals_2025 + vals_2026 + [reference_line or 0])
        ax.set_ylim(0, top * 1.2)
        if reference_line is not None:
            line = ax.axhline(reference_line, color="black", linestyle="--",
                              linewidth=1.5, zorder=5)
        ax.set_title(paper)

    handles, labels = [bars_2025, bars_2026], ["2025", "2026"]
    if line is not None:
        handles.append(line)
        labels.append(reference_label)
    figure_legend(fig, handles, labels, title)
    finish(fig, outdir, fname, labelled)


def main() -> None:
    _, outdir, show_titles = figure_args(__doc__.strip().splitlines()[0])

    def T(title):
        return title if show_titles else None

    cost_total = compute_totals("generation_cost")
    # Minutes, not seconds: a total over 65 questions would otherwise produce
    # unwieldy 5-digit bar labels.
    time_total_min = {k: v / 60 for k, v in compute_totals("generation_time_s").items()}

    plot_grid(
        outdir, "combined_model_comparison_2025_vs_2026_cost.png",
        T("TOTAL GENERATION COST BY PAPER (2025 VS 2026)"),
        "TOTAL COST (USD)", cost_total, fmt=".2f",
    )
    plot_grid(
        outdir, "combined_model_comparison_2025_vs_2026_time.png",
        T("TOTAL GENERATION TIME BY PAPER (2025 VS 2026)"),
        "TOTAL TIME (min)", time_total_min, fmt=".2f",
        reference_line=EXAM_DURATION_MIN,
        reference_label=f"EXAM DURATION ({EXAM_DURATION_MIN} min)",
    )

    cost_avg_by_model = compute_averages_by_model("generation_cost")
    cost_avg_by_paper = compute_averages_by_paper("generation_cost")

    grouped_bar(
        outdir, "modelwise_cost_2025_vs_2026.png",
        T("AVERAGE GENERATION COST PER QUESTION BY MODEL (2025 VS 2026)"), MODELS,
        [(year, {"2025": BLUE, "2026": ORANGE}[year],
          [cost_avg_by_model.get((m, year), 0.0) for m in MODELS])
         for year in YEARS],
        "MODEL", "AVG COST / QUESTION (USD)", width=0.35, fmt=".3f", **NARROW)

    grouped_bar(
        outdir, "subjectwise_cost_2025_vs_2026.png",
        T("AVERAGE GENERATION COST PER QUESTION BY TEST PAPER (2025 VS 2026)"), PAPERS,
        [(year, {"2025": BLUE, "2026": ORANGE}[year],
          [cost_avg_by_paper.get((p, year), 0.0) for p in PAPERS])
         for year in YEARS],
        "TEST PAPERS", "AVG COST / QUESTION (USD)", width=0.25, fmt=".3f",
        rotation=0, **NARROW)


if __name__ == "__main__":
    main()
