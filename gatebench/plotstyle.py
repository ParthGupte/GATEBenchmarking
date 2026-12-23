"""
Shared figure styling.

Every figure is drawn through these helpers so that colours, patterns, text
sizes, bar geometry and value-label placement stay identical across the set.

Figures are drawn at their final printed size -- the full text width of a
two-column journal page, 174 mm -- so every font size below is the size the
reader actually sees in print, not a size that later shrinks when the image
is scaled to fit the page. All text is 8-12 pt.

Each series carries a hatch pattern as well as a colour (see HATCHES), so
bars stay distinguishable in black-and-white print and for colour-blind
readers. A colour always maps to the same pattern, so e.g. 2025 bars look
the same in every figure.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patheffects import withStroke  # noqa: E402

# --- Print geometry ---------------------------------------------------------
MM = 1 / 25.4
PRINT_WIDTH = 174 * MM      # full text width of a two-column journal page
DPI = 600                   # print line-art resolution

# --- Text sizes, in points at print size -----------------------------------
TEXT_SIZE = 10              # axis labels, tick labels, legends, panel titles
TITLE_SIZE = 11             # figure titles
VALUE_SIZE = 8              # value labels on bars (must fit inside a bar)

plt.rcParams.update({
    "font.size": TEXT_SIZE,
    "axes.titlesize": TEXT_SIZE,
    "axes.labelsize": TEXT_SIZE,
    "xtick.labelsize": TEXT_SIZE,
    "ytick.labelsize": TEXT_SIZE,
    "legend.fontsize": TEXT_SIZE,
    "figure.titlesize": TITLE_SIZE,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "hatch.linewidth": 0.5,
    "legend.frameon": False,
    "savefig.dpi": DPI,
})

# --- Colours and patterns ---------------------------------------------------
BLUE, ORANGE, TEAL, RED, GREEN, PURE_GREEN = (
    "#1f77b4", "#ff7f0e", "#17becf", "#d62728", "#2ca02c", "#008000")

# One pattern per colour, chosen so that any two series in the same figure
# differ in pattern even where their colours print as similar greys.
HATCHES = {
    BLUE: "",          # solid
    ORANGE: "////",
    TEAL: "....",
    RED: "xxxx",
    GREEN: "\\\\\\\\",
    PURE_GREEN: "++++",
}
BAR_EDGE_WIDTH = 0.5

# Shared sizing presets for the single-panel figures (width, height in inches).
NARROW = dict(figsize=(PRINT_WIDTH, 3.4))
WIDE = dict(figsize=(PRINT_WIDTH, 3.6), fmt=".2f")
GRID_FIGSIZE = (PRINT_WIDTH, 8.4)


def figure_args(description: str, parser: argparse.ArgumentParser | None = None):
    """Parse the options shared by every plotting script.

    Returns (args, outdir, show_titles). With --no-titles the figure titles
    are omitted (per-panel paper labels in the 3x2 grids are kept, since they
    identify the panels) and the output goes to figures/no_titles/ instead of
    figures/.
    """
    from gatebench.config import FIGURES_DIR, NO_TITLE_FIGURES_DIR

    if parser is None:
        parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--no-titles", action="store_true",
        help="omit figure titles and write to figures/no_titles/")
    args = parser.parse_args()
    outdir = Path(NO_TITLE_FIGURES_DIR if args.no_titles else FIGURES_DIR)
    outdir.mkdir(parents=True, exist_ok=True)
    return args, outdir, not args.no_titles


def outline():
    """Keeps the white value labels legible over hatching and pale bars."""
    return [withStroke(linewidth=1.5, foreground="black")]


def bar_style(color):
    """Keyword arguments for ax.bar: fill colour plus its matching pattern."""
    return dict(color=color, hatch=HATCHES[color], edgecolor="black",
                linewidth=BAR_EDGE_WIDTH)


def new_figure(figsize, nrows=1, ncols=1):
    """A figure laid out by constrained layout, which leaves room for an
    outside legend and the title. Call finish() to label the bars and save."""
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, layout="constrained")
    return fig, axes


def style_axes(ax, categories, xlabel, ylabel, rotation=45):
    x = np.arange(len(categories))
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=rotation,
                       ha="right" if rotation else "center",
                       rotation_mode="anchor" if rotation else "default")
    return x


def figure_legend(fig, handles, labels, title, ncol=None):
    """Title (if any) above the plot area; legend in a single row below it,
    outside the axes, so it never covers a bar or collides with the title."""
    if title:
        fig.suptitle(title)
    fig.legend(handles, labels, loc="outside lower center",
               ncol=ncol or len(labels), handlelength=2.2, handleheight=1.1,
               columnspacing=1.5)


def label_bars(ax, bars, fmt):
    """Write each bar's value rotated 90 degrees: inside the bar in bold
    white if the label fits, otherwise just above the bar in black.

    The fit is measured from the rendered text, so it must be called once the
    layout is final (finish() does this)."""
    fig = ax.figure
    renderer = fig.canvas.get_renderer()
    pad_pt = 2.0
    pad_px = pad_pt * fig.dpi / 72
    base = max(ax.get_ylim()[0], 0)
    for bar in bars:
        h = bar.get_height()
        x = bar.get_x() + bar.get_width() / 2
        text = ax.annotate(
            format(h, fmt), (x, h), xytext=(0, -pad_pt), textcoords="offset points",
            ha="center", va="top", rotation=90, fontsize=VALUE_SIZE,
            fontweight="bold", color="white", zorder=6, path_effects=outline(),
            annotation_clip=False)
        text_px = text.get_window_extent(renderer).height
        bar_px = (ax.transData.transform((x, h))[1]
                  - ax.transData.transform((x, base))[1])
        if text_px + 2 * pad_px > bar_px:
            text.set_position((0, pad_pt))
            text.set_va("bottom")
            text.set_color("black")
            text.set_path_effects([])


def finish(fig, outdir, fname, labelled):
    """Fix the layout, add the value labels, and save.

    labelled: list of (ax, bars, fmt)."""
    fig.canvas.draw()                 # run constrained layout once
    fig.set_layout_engine("none")     # ...then freeze it, so labels can't move it
    for ax, bars, fmt in labelled:
        label_bars(ax, bars, fmt)
    path = Path(outdir) / fname
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    print("Saved", path)


def grouped_bar(outdir, fname, title, categories, series, xlabel, ylabel, *,
                figsize, width, fmt, ylim=None, rotation=45):
    """Single-panel grouped bar chart.

    series: list of (label, colour, values). title=None draws no title.
    ylim=None scales the axis to the data, leaving headroom for labels."""
    n = len(series)
    offsets = (np.arange(n) - (n - 1) / 2) * width

    fig, ax = new_figure(figsize)
    x = style_axes(ax, categories, xlabel, ylabel, rotation)
    drawn = [ax.bar(x + off, values, width, label=label, **bar_style(color))
             for (label, color, values), off in zip(series, offsets)]

    if ylim is None:
        ylim = (0, max(v for _, _, values in series for v in values) * 1.2)
    ax.set_ylim(*ylim)

    figure_legend(fig, drawn, [label for label, _, _ in series], title)
    finish(fig, outdir, fname, [(ax, bars, fmt) for bars in drawn])
