"""Summarise the live speed measurements from the phone (see scripts/measure_speed.sh).

Reads runs/android_check/speed_<round>.json and writes the summary, table and chart to
reports/android. Every value is the median of the rounds; the FPS range shows how much they differ.
"""

import json
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE, OUT = ROOT / "runs/android_check", ROOT / "reports/android"
BLUE, LIGHT, INK, GRID = "#257de0", "#a9cdf5", "#191919", "#e6e6e6"


def round_values(run):
    """FPS from the frame starts, and the processing time of a frame (detection + tracking)."""
    start = run["start_ms"]
    latency = np.add(run["detect_ms"], run["track_ms"])
    return {"frames": len(start), "fps": 1000 * (len(start) - 1) / (start[-1] - start[0]),
            "median_ms": float(np.median(latency)), "p95_ms": float(np.percentile(latency, 95)),
            "track_ms": float(np.median(run["track_ms"])), "objects": float(np.median(run["objects"])),
            "battery_celsius": run["battery_celsius"], "thermal_status": run["thermal_status"]}


def summarize(rounds):
    """One entry per model and tracking mode, fastest first."""
    groups = {}
    for number, runs in enumerate(rounds, 1):
        for run in runs:
            groups.setdefault((run["model"], run["tracking"]), []).append({"round": number, **round_values(run)})
    entries = []
    for (model, tracking), values in groups.items():
        _, size, precision = model.split("_")
        middle = {k: round(median(v[k] for v in values), 2) for k in ("fps", "median_ms", "p95_ms", "track_ms")}
        entries.append({"imgsz": int(size), "precision": precision, "tracking": tracking, **middle,
                        "rounds": [{k: round(x, 2) for k, x in v.items()} for v in values]})
    return sorted(entries, key=lambda e: -e["fps"])


def number(value):
    return f"{value:.1f}".replace(".", ",")


def table(entries):
    lines = ["| Ulaz | Model | Praćenje | FPS | FPS po mjerenjima | Obrada, medijan (ms) | Obrada, p95 (ms) |",
             "|---:|---|---|---:|---|---:|---:|"]
    for e in entries:
        rounds = " / ".join(number(r["fps"]) for r in e["rounds"])
        lines.append(f"| {e['imgsz']} | {e['precision'].upper()} | {'da' if e['tracking'] else 'ne'} | "
                     f"{number(e['fps'])} | {rounds} | {number(e['median_ms'])} | {number(e['p95_ms'])} |")
    return "\n".join(lines) + "\n"


def chart(entries, target):
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK,
                         "axes.edgecolor": GRID, "ytick.color": INK})
    names = [f"{e['imgsz']} {e['precision'].upper()}, {'sa' if e['tracking'] else 'bez'} praćenja" for e in entries]
    rows = np.arange(len(entries))
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 3.8), sharey=True)
    left.barh(rows, [e["fps"] for e in entries], color=BLUE, height=0.55)
    right.barh(rows, [e["p95_ms"] for e in entries], color=LIGHT, height=0.55, label="p95")
    right.barh(rows, [e["median_ms"] for e in entries], color=BLUE, height=0.55, label="medijan")
    for i, e in enumerate(entries):
        left.text(e["fps"] + 0.2, i, number(e["fps"]), va="center", fontsize=9)
        right.text(e["p95_ms"] + 2, i, f"{e['median_ms']:.0f} / {e['p95_ms']:.0f}", va="center", fontsize=9)
    left.set_title("Slika u sekundi (FPS)", loc="left", fontsize=11, fontweight="bold")
    right.set_title("Obrada jedne slike (ms)", loc="left", fontsize=11, fontweight="bold")
    left.set_yticks(rows, names)
    left.invert_yaxis()
    for ax in (left, right):
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.tick_params(length=0)
        ax.set_xticks([])
        ax.margins(x=0.15)
    handles, labels = right.get_legend_handles_labels()
    right.legend(handles[::-1], labels[::-1], frameon=False, ncols=2, loc="lower right", bbox_to_anchor=(1, 0.98))
    fig.tight_layout(w_pad=3)
    fig.savefig(target, dpi=160)


def main():
    entries = summarize([json.loads((SOURCE / f"speed_{i}.json").read_text()) for i in (1, 2, 3)])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "speed.json").write_text(json.dumps(entries, indent=2) + "\n")
    (OUT / "speed.md").write_text(table(entries))
    chart(entries, OUT / "speed.png")
    print(table(entries))


if __name__ == "__main__":
    main()
