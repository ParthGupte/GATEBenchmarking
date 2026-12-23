"""
Supplementary figure: General Aptitude vs subject marks-percent for a single
model, one bar group per test paper. Same style as the aggregated GA figures
(Figures 7 and 8), restricted to one model instead of all seven.

Run:  python -m gatebench.plot_single_model_ga [model_dir] [--no-titles]

model_dir defaults to gpt-5.5-20260423 and must be a directory name under
data/responses/. --no-titles omits the title and writes to
figures/no_titles/ instead.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict

from gatebench.config import (
    MODEL_DIR_LABELS, PAPERS, RESULTS_DIR, YEARS,
)
from gatebench.plotstyle import (
    BLUE, ORANGE, RED, TEAL, WIDE, figure_args, grouped_bar,
)

DEFAULT_MODEL = "gpt-5.5-20260423"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="General Aptitude vs subject score for a single model.")
    parser.add_argument("model_dir", nargs="?", default=DEFAULT_MODEL,
                        help=f"directory under data/responses/ (default: {DEFAULT_MODEL})")
    args, outdir, show_titles = figure_args("", parser)
    model_dir = args.model_dir
    if model_dir not in MODEL_DIR_LABELS:
        sys.exit(f"Unknown model_dir {model_dir!r}. Choices: {sorted(MODEL_DIR_LABELS)}")
    label = MODEL_DIR_LABELS[model_dir]

    agg = defaultdict(lambda: [0.0, 0.0])  # (paper, year, group) -> [obtained, possible]
    for paper in PAPERS:
        for year in YEARS:
            path = RESULTS_DIR / model_dir / year / f"{paper}_{year}.json"
            for row in json.load(open(path)):
                if row["question_type"] is None:
                    continue
                group = "GA" if row["section"] == "GA" else "SUBJECT"
                obtained = row["marks_obtained"] if row["marks_obtained"] is not None else 0
                agg[(paper, year, group)][0] += obtained
                agg[(paper, year, group)][1] += row["marks"]

    def pct(paper, year, group):
        obtained, possible = agg[(paper, year, group)]
        return 100 * obtained / possible if possible else 0.0

    grouped_bar(
        str(outdir),
        f"{model_dir}_ga_vs_subject_2025_vs_2026.png",
        f"{label} GENERAL APTITUDE VS SUBJECT SCORE (%) (2025 VS 2026)"
        if show_titles else None,
        PAPERS,
        [("GA 2025", BLUE, [pct(p, "2025", "GA") for p in PAPERS]),
         ("SUBJECT 2025", TEAL, [pct(p, "2025", "SUBJECT") for p in PAPERS]),
         ("GA 2026", ORANGE, [pct(p, "2026", "GA") for p in PAPERS]),
         ("SUBJECT 2026", RED, [pct(p, "2026", "SUBJECT") for p in PAPERS])],
        "TEST PAPERS", "SCORE (%)", width=0.18, ylim=(0, 100), **WIDE)


if __name__ == "__main__":
    main()
