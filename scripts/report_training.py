"""Create the training charts from the epoch history and the validation reports.

python scripts/report_training.py main

The history is copied from runs/ (not in Git) to reports/training/, so the charts can be repeated.
"""

import argparse
import csv
import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/training"
BLUE, ORANGE, GREY, INK, MUTED, GRID = "#257de0", "#f47230", "#b8b8b8", "#191919", "#666666", "#e6e6e6"
MAP, MAP50 = "metrics/mAP50-95(B)", "metrics/mAP50(B)"


def read_history(path):
    with open(path, newline="") as f:
        return [{k.strip(): float(v) for k, v in row.items()} for row in csv.DictReader(f)]


def best_epoch(history):
    """The epoch kept in best.pt: the highest mAP50-95 on validation."""
    return max(history, key=lambda row: row[MAP])


def percent(value):
    return f"{100 * value:.1f}".replace(".", ",")


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


def accuracy_chart(history):
    best = best_epoch(history)
    epochs = [row["epoch"] for row in history]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.axvline(best["epoch"], color=GREY, linewidth=1)
    for key, name, color in ((MAP50, "mAP50", BLUE), (MAP, "mAP50-95", ORANGE)):
        ax.plot(epochs, [100 * row[key] for row in history], color=color, linewidth=2)
        ax.scatter(best["epoch"], 100 * best[key], s=64, color=color, edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(percent(best[key]), (best["epoch"], 100 * best[key]), xytext=(0, 9),
                    textcoords="offset points", ha="center", fontsize=9)
        ax.text(epochs[-1] + 1, 100 * history[-1][key], name, va="center")
    ax.text(best["epoch"] + 0.8, 3, f"najbolja epoha: {best['epoch']:.0f}", color=MUTED, fontsize=9)
    ax.set_xlim(0, epochs[-1] + 10)
    ax.set_ylim(0, 100)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_xlabel("epoha", color=MUTED)
    ax.set_ylabel("%", color=MUTED, rotation=0)
    style(ax, "Tačnost na validaciji tokom treninga")
    save(fig, "accuracy.png")


def loss_chart(history):
    epochs = [row["epoch"] for row in history]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key, title in ((axes[0], "box_loss", "Greška položaja boxa"), (axes[1], "cls_loss", "Greška klase")):
        for split, name, color in (("train", "train", BLUE), ("val", "validacija", ORANGE)):
            ax.plot(epochs, [row[f"{split}/{key}"] for row in history], color=color, linewidth=2, label=name)
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_xlabel("epoha", color=MUTED)
        style(ax, title)
    axes[0].legend(frameon=False, loc="lower left", ncol=2)
    save(fig, "loss.png")


def class_chart(classes):
    """AP per class; warships come from the separate holdout because val has no warship labels."""
    order = sorted(classes, key=lambda n: classes[n]["AP50-95"], reverse=True)
    names = [f"{n} *" if n == "military_warship" else n for n in order]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for i, n in enumerate(order):
        low, high = 100 * classes[n]["AP50-95"], 100 * classes[n]["AP50"]
        ax.plot([low, high], [i, i], color=GREY, linewidth=2, zorder=1)
        for value, color, name in ((low, ORANGE, "AP50-95"), (high, BLUE, "AP50")):
            ax.scatter(value, i, s=64, color=color, zorder=2, label=name if not i else None)
        ax.text(low - 2, i, percent(low / 100), va="center", ha="right", fontsize=9)
        ax.text(high + 2, i, percent(high / 100), va="center", fontsize=9)
    ax.set_yticks(range(len(order)), names)
    ax.set_xlim(0, 108)
    ax.set_xticks(range(0, 101, 20))
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_xlabel("%     (* brodovi su mjereni na posebnom skupu)", color=MUTED)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
    style(ax, "Tačnost po klasi na validaciji")
    save(fig, "ap_per_class.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="folder name in runs/")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    source, copy = ROOT / "runs" / args.run / "results.csv", OUT / f"{args.run}_history.csv"
    if source.exists():
        shutil.copyfile(source, copy)
    history = read_history(copy)
    classes = {}
    for split in ("val", "warship"):
        classes |= json.loads((ROOT / f"reports/eval/{args.run}_{split}.json").read_text())["classes"]

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK,
                         "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": INK})
    accuracy_chart(history)
    loss_chart(history)
    class_chart(classes)
    best = best_epoch(history)
    print(f"{len(history)} epochs, best {best['epoch']:.0f}: mAP50 {percent(best[MAP50])}, mAP50-95 {percent(best[MAP])}")


if __name__ == "__main__":
    main()
