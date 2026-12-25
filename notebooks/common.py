"""Shared helpers for the notebooks. They only read the saved results from reports/."""

import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from IPython.display import Markdown

REPORTS = Path(__file__).resolve().parents[1] / "reports"
BLUE, ORANGE, GREY, INK, GRID = "#257de0", "#e0651a", "#a8a8a8", "#191919", "#e6e6e6"
METRICS = ("mAP50-95", "mAP50", "precision", "recall")
plt.rcParams.update({"figure.dpi": 110, "font.size": 10, "text.color": INK, "axes.edgecolor": "#cccccc",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.titlesize": 11, "axes.axisbelow": True})


def read(name):
    """Read a report; JSON as saved, CSV as a list of rows."""
    path = REPORTS / name
    if path.suffix == ".json":
        return json.loads(path.read_text())
    with open(path, newline="") as f:
        return [{k.strip(): v for k, v in row.items()} for row in csv.DictReader(f)]


def number(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


def table(header, rows):
    lines = [header, ["---"] + ["---:"] * (len(header) - 1), *rows]
    return Markdown("\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines))


def bars(values, title, digits=0, ax=None, highlight=()):
    """Horizontal bars with the value next to each bar; highlighted ones are blue, the rest grey."""
    ax = ax or plt.subplots(figsize=(8, 0.42 * len(values) + 0.9))[1]
    colors = [BLUE if not highlight or name in highlight else GREY for name in values]
    ax.barh(list(values), list(values.values()), color=colors, height=0.62)
    for i, v in enumerate(values.values()):
        ax.text(v, i, f"  {number(v, digits)}", va="center", fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.15 * max(values.values()))
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title)


def pairs(names, first, second, labels, title, xlabel, digits=1):
    """Two values per class joined by a line: grey is the first, blue the second."""
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(names) + 1.3))
    for i, name in enumerate(names):
        ax.plot([first[name], second[name]], [i, i], color=GRID, linewidth=3, zorder=1)
    ax.scatter([first[n] for n in names], range(len(names)), s=60, color=GREY, label=labels[0], zorder=2)
    ax.scatter([second[n] for n in names], range(len(names)), s=60, color=BLUE, label=labels[1], zorder=3)
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel(xlabel)
    ax.set_title(title, pad=24)
    ax.legend(frameon=False, ncols=2, loc="lower left", bbox_to_anchor=(0, 1), borderaxespad=0)


def heatmap(values, rows, columns, title, digits=0, size=None, note=None):
    """Table coloured by value, with the number in every cell."""
    values = np.asarray(values, float)
    fig, ax = plt.subplots(figsize=size or (0.85 * len(columns) + 2.5, 0.42 * len(rows) + 1.6))
    ax.imshow(values, cmap="Blues", aspect="auto", vmin=0)
    for (i, j), v in np.ndenumerate(values):
        ax.text(j, i, number(v, digits), ha="center", va="center", fontsize=8.5,
                color="white" if v > 0.6 * values.max() else INK)
    turned = max(map(len, columns)) > 9
    ax.set_xticks(range(len(columns)), columns, rotation=35 if turned else 0, ha="right" if turned else "center")
    ax.set_yticks(range(len(rows)), rows)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    ax.set_title(title)
    if note:
        ax.set_xlabel(note)
