"""95% intervals for the test results, by resampling images (docs/TEST_PLAN.md). Never runs a model.

python scripts/bootstrap_test.py --baseline baseline_3ep --final main

Uses the matches saved by evaluate.py. In every round both models are scored on the same images.
"""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from ultralytics.utils.metrics import ap_per_class

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/test"
KEYS = ("tp", "conf", "pred_cls", "target_cls")


def load(run):
    with np.load(ROOT / f"runs/eval/{run}_test_images.npz") as data:
        return dict(data)


def rows_of(offsets, images):
    """Row numbers that belong to the chosen images; an image chosen twice is counted twice."""
    return np.concatenate([np.arange(offsets[i], offsets[i + 1]) for i in images])


def score(result, images):
    """mAP50-95, mAP50 and AP50-95 per class on the chosen images."""
    predictions = rows_of(result["prediction_offsets"], images)
    objects = rows_of(result["object_offsets"], images)
    tp, conf, predicted = (result[k][predictions] for k in KEYS[:3])
    output = ap_per_class(tp, conf, predicted, result["target_cls"][objects])
    ap, classes = output[5], output[6]
    names = {str(result["names"][c]): float(ap[i].mean()) for i, c in enumerate(classes)}
    return {"mAP50-95": float(ap.mean()), "mAP50": float(ap[:, 0].mean()), **names}


def score_both(models, images):
    return [score(m, images) for m in models]


def interval(values):
    return [round(float(v), 4) for v in np.percentile(values, (2.5, 97.5))]


def shared_with_val():
    """Test images that are exact copies of validation images."""
    with open(ROOT / "reports/data/val_test_issues.csv", newline="") as f:
        return {r["image"] for r in csv.DictReader(f)
                if r["split"] == "test" and r["issue"].startswith("exact_copy_of_val/")}


def chart(report):
    """Difference between the models with its interval, overall and for every class."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, grey, ink, muted, grid = "#257de0", "#a8a8a8", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": ink,
                         "axes.edgecolor": grid, "xtick.color": muted, "ytick.color": ink})
    metrics = report["metrics"]
    classes = sorted((k for k in metrics if k not in ("mAP50-95", "mAP50")),
                     key=lambda k: -metrics[k]["difference"]["value"])
    order = ["mAP50-95", *classes]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.axvline(0, color=ink, linewidth=1)
    for y, key in enumerate(order):
        value, (low, high) = metrics[key]["difference"]["value"], metrics[key]["difference"]["interval"]
        color = blue if low > 0 else grey
        ax.plot([100 * low, 100 * high], [y, y], color=color, linewidth=3, solid_capstyle="round")
        ax.scatter(100 * value, y, s=70, color=color, edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(100 * high + 0.8, y, f"{100 * value:+.1f}".replace(".", ",").replace("-", "−"), va="center", fontsize=9)
    ax.set_yticks(range(len(order)), ["ukupno (mAP50-95)", *classes])
    ax.set_ylim(len(order) - 0.5, -0.5)
    ax.grid(axis="x", color=grid, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("razlika AP50-95 u poenima (plavo: cijeli interval je iznad nule)", color=muted)
    ax.set_title("Konačni model u odnosu na početni, 95% interval", loc="left", fontsize=11, fontweight="bold")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    fig.tight_layout()
    fig.savefig(OUT / "intervals.png", dpi=160)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", default="baseline_3ep")
    ap.add_argument("--final", default="main")
    ap.add_argument("--rounds", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    models = [load(args.baseline), load(args.final)]
    names = models[0]["images"]
    if sorted(names) != sorted(models[1]["images"]):
        raise SystemExit("The models were not measured on the same images")
    # both files are read in the order of the baseline, so a drawn number is the same image in both
    position = {n: i for i, n in enumerate(models[1]["images"])}
    if any(position[n] != i for i, n in enumerate(names)):
        raise SystemExit("The images are in a different order")

    everything = score_both(models, np.arange(len(names)))
    random = np.random.default_rng(args.seed)
    draws = [random.integers(0, len(names), len(names)) for _ in range(args.rounds)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rounds = list(pool.map(partial(score_both, models), draws, chunksize=10))

    shared = shared_with_val()
    unique = np.array([i for i, n in enumerate(names) if Path(str(n)).stem not in shared])
    report = {"images": len(names), "rounds": args.rounds, "seed": args.seed, "metrics": {},
              "without_val_copies": {"images": len(unique), **{
                  run: {k: round(s[k], 4) for k in ("mAP50-95", "mAP50")}
                  for run, s in zip((args.baseline, args.final), score_both(models, unique))}}}
    for key in everything[1]:
        # a rare class can be missing from a round; such a round is skipped for that class
        pairs = np.array([(b[key], f[key]) for b, f in rounds if key in b and key in f])
        report["metrics"][key] = {
            args.baseline: {"value": round(everything[0][key], 4), "interval": interval(pairs[:, 0])},
            args.final: {"value": round(everything[1][key], 4), "interval": interval(pairs[:, 1])},
            "difference": {"value": round(everything[1][key] - everything[0][key], 4),
                           "interval": interval(pairs[:, 1] - pairs[:, 0])}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "intervals.json").write_text(json.dumps(report, indent=2) + "\n")
    chart(report)
    for key, values in report["metrics"].items():
        print(f"{key:<20}", *(f"{100 * v['value']:6.1f} [{100 * v['interval'][0]:.1f}, {100 * v['interval'][1]:.1f}]"
                              for v in values.values()))
    print(report["without_val_copies"])


if __name__ == "__main__":
    main()
