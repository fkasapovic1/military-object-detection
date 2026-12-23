"""Draw reports/errors/errors.png from the counts written by analyze_errors.py."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parents[1] / "reports/errors"
BLUE, GREY, INK, MUTED, GRID = "#257de0", "#b8b8b8", "#191919", "#666666", "#e6e6e6"
KINDS = {"missed": "propušten objekat", "background": "detekcija bez oznake", "class": "pogrešna klasa",
         "location": "neprecizan box", "duplicate": "dupli box"}
SIZES = {"small": "mali (do 32 px)", "medium": "srednji (32-96 px)", "large": "veliki (od 96 px)"}


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_xticks([])
    ax.invert_yaxis()


def main():
    summary = json.loads((OUT / "summary.json").read_text())
    ships = summary["details"]["background"]["military_warship"]
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK,
                         "axes.edgecolor": GRID, "ytick.color": INK})
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 3.6), width_ratios=(1.25, 1))

    counts = [summary["errors"][k] for k in KINDS]
    real = [c - ships if k == "background" else c for k, c in zip(KINDS, counts)]
    left.barh(list(KINDS.values()), real, color=BLUE, height=0.6)
    row = list(KINDS).index("background")
    left.barh([row], [ships], left=[real[row] + 4], color=GREY, height=0.6)
    for i, c in enumerate(counts):
        note = f"{c}  (sivo: {ships} brodova, val nema njihove oznake)" if i == row else str(c)
        left.text(c + 14, i, note, va="center", fontsize=9)
    left.set_xlim(0, 1150)
    style(left, "Broj grešaka na validaciji")

    shares = [100 * v["missed"] / v["objects"] for v in (summary["missed_by_size"][s] for s in SIZES)]
    right.barh(list(SIZES.values()), shares, color=BLUE, height=0.5)
    for i, (s, share) in enumerate(zip(SIZES, shares)):
        v = summary["missed_by_size"][s]
        right.text(share + 1, i, f"{share:.0f}%  ({v['missed']} od {v['objects']})", va="center", fontsize=9)
    right.set_xlim(0, 62)
    style(right, "Udio propuštenih po veličini objekta")
    fig.tight_layout(w_pad=3)
    fig.savefig(OUT / "errors.png", dpi=160)


if __name__ == "__main__":
    main()
