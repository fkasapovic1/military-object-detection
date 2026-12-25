"""Draw the final charts from the saved test results. Never runs a model.

python scripts/report_test.py --baseline baseline_3ep --final main
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]
RESULTS, OUT = ROOT / "reports/eval", ROOT / "reports/test"
BLUE, GREY, INK, MUTED, GRID = "#257de0", "#a8a8a8", "#191919", "#666666", "#e6e6e6"
METRICS = {"mAP50-95": "mAP50-95", "mAP50": "mAP50", "precision": "Precision", "recall": "Recall"}


def load(run):
    report = json.loads((RESULTS / f"{run}_test.json").read_text())
    with open(RESULTS / f"{run}_test_pr.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    report["pr"] = {name: [float(row[name]) for row in rows] for name in rows[0]}
    return report


def matrix_shares(matrix):
    """Rows are true classes, columns predictions; every row with objects adds up to 1."""
    by_true = np.asarray(matrix, dtype=float).T
    total = by_true.sum(axis=1, keepdims=True)
    return np.divide(by_true, total, out=np.zeros_like(by_true), where=total > 0)


def percent(value):
    return f"{100 * value:.1f}".replace(".", ",")


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def bars(ax, names, first, second, title):
    rows = np.arange(len(names))
    for shift, values, color, label in ((-0.2, first, GREY, "početni model"), (0.2, second, BLUE, "konačni model")):
        ax.barh(rows + shift, [100 * v for v in values], height=0.36, color=color, label=label)
        for y, v in zip(rows + shift, values):
            ax.text(100 * v + 1, y, percent(v), va="center", fontsize=9)
    ax.set_yticks(rows, names)
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    style(ax, title)
    ax.spines["bottom"].set_visible(False)


def comparison_chart(baseline, final):
    order = sorted(final["classes"], key=lambda n: -final["classes"][n]["AP50-95"])
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5), width_ratios=(1, 1.35))
    bars(left, list(METRICS.values()), [baseline[m] for m in METRICS], [final[m] for m in METRICS], "Ukupno na testu (%)")
    bars(right, order, *([r["classes"][n]["AP50-95"] for n in order] for r in (baseline, final)), "AP50-95 po klasi (%)")
    handles, labels = left.get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncols=2)
    fig.tight_layout(w_pad=3, rect=(0, 0.06, 1, 1))
    fig.savefig(OUT / "comparison.png", dpi=160)


def pr_chart(baseline, final):
    order = sorted(final["classes"], key=lambda n: -final["classes"][n]["AP50"])
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.4), sharex=True, sharey=True)
    for ax, name in zip(axes.flat, order):
        for report, color, label in ((baseline, GREY, "početni model"), (final, BLUE, "konačni model")):
            ax.plot(report["pr"]["recall"], report["pr"][name], color=color, linewidth=2, label=label)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.grid(color=GRID, linewidth=0.8)
        style(ax, name)
        ax.text(0.04, 0.05, f"AP50: {percent(baseline['classes'][name]['AP50'])} → "
                            f"{percent(final['classes'][name]['AP50'])}", fontsize=9, color=MUTED)
    for ax in axes[1]:
        ax.set_xlabel("Recall", color=MUTED)
    for ax in axes[:, 0]:
        ax.set_ylabel("Precision", color=MUTED)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="lower center", ncols=2)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "pr_curves.png", dpi=160)


def matrix_chart(final):
    labels = final["confusion_matrix"]["labels"]
    counts = np.array(final["confusion_matrix"]["values"]).T
    shares = matrix_shares(final["confusion_matrix"]["values"])
    keep = [i for i in range(len(labels) - 1) if counts[i].sum()]  # classes that have test labels
    columns = [*labels[:-1], "propušteno"]
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.imshow(shares[keep], cmap=LinearSegmentedColormap.from_list("blue", ["#ffffff", BLUE]), vmin=0, vmax=1, aspect="auto")
    for y, i in enumerate(keep):
        for x in range(len(columns)):
            if counts[i, x]:
                ax.text(x, y, f"{100 * shares[i, x]:.0f}%\n({counts[i, x]})", ha="center", va="center", fontsize=8.5,
                        color="white" if shares[i, x] > 0.6 else INK)
    ax.set_xticks(range(len(columns)), columns, rotation=35, ha="right")
    ax.set_yticks(range(len(keep)), [labels[i] for i in keep])
    ax.set_xlabel("Šta je model prijavio", color=MUTED)
    ax.set_ylabel("Stvarna klasa", color=MUTED)
    style(ax, "Matrica zabune na testu, konačni model")
    ax.spines[["left", "bottom"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "confusion_matrix.png", dpi=160)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", default="baseline_3ep")
    ap.add_argument("--final", default="main")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK,
                         "axes.edgecolor": GRID, "xtick.color": INK, "ytick.color": INK})
    baseline, final = load(args.baseline), load(args.final)
    comparison_chart(baseline, final)
    pr_chart(baseline, final)
    matrix_chart(final)


if __name__ == "__main__":
    main()
