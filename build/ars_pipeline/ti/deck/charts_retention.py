"""
charts_retention.py — the two figures the Attrition & Retention slides needed and the chart layer did not have.
New to RPE; not a v5 port. Rows first, the output path last, as the chart layer's forms do (`ti/deck/charts.py`).
"""
from __future__ import annotations

import numpy as np

from .charts import FIG_H_RAIL, FIG_W_RAIL, GREY, LINE, NAVY, ORANGE, STEEL, _save, plt


def ratio_bars(rows: list, out, color=ORANGE):
    """Horizontal bars, each with its own value text: [[label, value, text], ...] in the order drawn, top first. A line
    marks 1.0, where the behavior makes no difference."""
    fig, ax = plt.subplots(figsize=(FIG_W_RAIL, FIG_H_RAIL))
    ys = np.arange(len(rows))[::-1]
    vals = [float(r[1]) for r in rows]
    top = max(vals + [1.0])
    below = max(vals) < 1.0                  # a ranking of low ratios: each value sits beside its own bar
    ax.barh(ys, vals, color=color, height=0.68, zorder=2)
    ax.axvline(1.0, color=GREY, lw=1.2, ls="--", zorder=3)
    for y, v, r in zip(ys, vals, rows):
        ax.text((v if below else max(v, 1.0)) + top * 0.015, y, str(r[2]), va="center", ha="left", color=NAVY, zorder=4,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    ax.set_yticks(ys)
    ax.set_yticklabels([str(r[0]) for r in rows])
    ax.set_xlim(0, top * (1.06 if below else 1.22))
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=NAVY)
    ax.xaxis.set_visible(False)
    return _save(fig, out)


def share_stack(rows: list, series: list, out):
    """Horizontal bars that each add to 100%: rows [[label, [share, ...]], ...], top first; series [(name, color), ...].
    The figures are white on a dark part and navy on a light one; a part too thin for its figure has none."""
    from matplotlib.colors import to_rgb
    fig, ax = plt.subplots(figsize=(FIG_W_RAIL, FIG_H_RAIL))
    ys = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for i, (name, color) in enumerate(series):
        v = np.array([float(r[1][i]) for r in rows])
        ax.barh(ys, v, left=left, color=color, height=0.68, label=name, zorder=2)
        r, g, b = to_rgb(color)
        ink = "white" if 0.299 * r + 0.587 * g + 0.114 * b < 0.55 else NAVY
        for y, a, start in zip(ys, v, left):
            if a >= 5:
                ax.text(start + a / 2, y, f"{a:.0f}%", ha="center", va="center", color=ink, fontsize=11, zorder=4)
        left = left + v
    ax.set_yticks(ys)
    ax.set_yticklabels([str(r[0]) for r in rows])
    ax.set_xlim(0, 100)
    ax.set_ylim(-1.0, len(rows) - 0.5)                # the legend sits under the last bar, not against it
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=NAVY)
    ax.xaxis.set_visible(False)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=len(series), frameon=False,
               fontsize=11, handlelength=1.1, columnspacing=1.4)
    return _save(fig, out)


def month_stack(rows: list, a_lab: str, b_lab: str, out, mark=()):
    """Stacked columns with the total over each: [[month label, a, b], ...]. A month in `mark` is drawn in orange."""
    fig, ax = plt.subplots(figsize=(FIG_W_RAIL, FIG_H_RAIL))
    x = np.arange(len(rows))
    a, b = np.array([float(r[1]) for r in rows]), np.array([float(r[2]) for r in rows])
    ax.bar(x, a, 0.66, color=NAVY, label=a_lab, zorder=2)
    ax.bar(x, b, 0.66, bottom=a, color=STEEL, label=b_lab, zorder=2)
    top = float((a + b).max()) or 1.0
    for i, r in enumerate(rows):
        marked = r[0] in mark
        ax.text(i, a[i] + b[i] + top * 0.015, f"{a[i] + b[i]:,.0f}", ha="center", va="bottom", fontweight="bold",
                color=ORANGE if marked else NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels([r[0] for r in rows])
    ax.set_ylim(0, top * 1.12)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(LINE)
    ax.tick_params(length=0, colors=NAVY)
    ax.yaxis.set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), frameon=False, ncol=2)
    return _save(fig, out)
