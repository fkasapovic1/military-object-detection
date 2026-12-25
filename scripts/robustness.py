"""Measure how darkness, fog, motion blur and noise change the accuracy on validation.

python scripts/robustness.py main      # measure, about ten minutes
python scripts/robustness.py --chart   # chart and examples from the saved results

Every image is first reduced to 640 px and saved the same way, also for the "clean" result, so only
the added disturbance differs. The changed images are temporary; the dataset is never modified.
"""

import argparse
import json
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/military10"
OUT = ROOT / "reports/robustness"
SIZE = 640
LEVELS = {"dark": (0.5, 0.25, 0.12),  # share of the light that is left
          "fog": (0.3, 0.5, 0.7),     # share of the image covered by white haze
          "blur": (7, 15, 25),        # length of the horizontal motion in pixels
          "noise": (15, 30, 50)}      # standard deviation, pixels have values 0-255
TITLES = {"dark": "Mrak", "fog": "Magla", "blur": "Zamućenje pokretom", "noise": "Šum"}


def disturb(image, kind, strength, seed=0):
    if kind == "clean":
        return image
    pixels = image.astype(np.float32)
    if kind == "dark":
        pixels *= strength
    elif kind == "fog":
        pixels = pixels * (1 - strength) + 235 * strength
    elif kind == "blur":
        kernel = np.zeros((strength, strength), np.float32)
        kernel[strength // 2] = 1 / strength
        pixels = cv2.filter2D(pixels, -1, kernel, borderType=cv2.BORDER_REFLECT)
    elif kind == "noise":
        pixels += np.random.default_rng(seed).normal(0, strength, pixels.shape)
    else:
        raise ValueError(kind)
    return np.clip(np.rint(pixels), 0, 255).astype(np.uint8)


def shrink(image):
    scale = SIZE / max(image.shape[:2])
    return image if scale >= 1 else cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def write_copy(source, folder, kind, strength):
    image = cv2.imread(str(source))
    if image is None:
        raise ValueError(f"Cannot read {source}")
    changed = disturb(shrink(image), kind, strength, seed=int(source.stem))
    cv2.imwrite(str(folder / f"{source.stem}.jpg"), changed, [cv2.IMWRITE_JPEG_QUALITY, 95])


def measure(run, pool, kind, strength, threshold):
    from evaluate import summarize
    from ultralytics import YOLO
    images = sorted((DATA / "val/images").iterdir())
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "val/images").mkdir(parents=True)
        shutil.copytree(DATA / "val/labels", folder / "val/labels")
        list(pool.map(partial(write_copy, folder=folder / "val/images", kind=kind, strength=strength), images,
                      chunksize=50))
        names = yaml.safe_load((DATA / "original.yaml").read_text())["names"]
        config = folder / "data.yaml"
        config.write_text(yaml.safe_dump({"path": str(folder), "train": "val/images", "val": "val/images",
                                          "names": names}))
        result = YOLO(ROOT / "runs" / run / "weights/best.pt").val(
            data=str(config), split="val", device="mps", plots=False, verbose=False, project=str(ROOT / "runs/eval"))
    return {"kind": kind, "strength": strength, **summarize(result.box, result.names, threshold)}


def chart(report):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, grey, ink, muted, grid = "#257de0", "#a8a8a8", "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": ink,
                         "axes.edgecolor": grid, "xtick.color": ink, "ytick.color": muted})
    clean = 100 * report["clean"]["mAP50-95"]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.8), sharey=True)
    for ax, kind in zip(axes, LEVELS):
        values = [clean, *(100 * r["mAP50-95"] for r in report["disturbed"] if r["kind"] == kind)]
        ax.axhline(clean, color=grey, linewidth=1, linestyle="--")
        ax.plot(range(4), values, color=blue, linewidth=2, marker="o", markersize=8, markeredgecolor="white")
        for x, v in enumerate(values):
            ax.annotate(f"{v:.1f}".replace(".", ","), (x, v), xytext=(3, 9), textcoords="offset points",
                        ha="left" if 0 < x < 3 else "center", fontsize=9)
        ax.set_xticks(range(4), ["bez", "slabo", "srednje", "jako"])
        ax.set_xlim(-0.35, 3.35)
        ax.set_ylim(0, 62)
        ax.grid(axis="y", color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_title(TITLES[kind], loc="left", fontsize=11, fontweight="bold")
        ax.spines[["top", "right", "bottom"]].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_ylabel("mAP50-95 (%)", color=muted)
    fig.tight_layout()
    fig.savefig(OUT / "robustness.png", dpi=160)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?", default="main")
    ap.add_argument("--chart", action="store_true", help="only draw the saved results")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"{args.run}.json"
    if not args.chart:
        threshold = json.loads((ROOT / f"reports/eval/{args.run}_val.json").read_text())["threshold"]
        with ProcessPoolExecutor(max_workers=8) as pool:
            report = {"run": args.run, "split": "val", "threshold": threshold,
                      "clean": measure(args.run, pool, "clean", 0, threshold), "disturbed": []}
            for kind, strengths in LEVELS.items():
                for strength in strengths:
                    report["disturbed"].append(measure(args.run, pool, kind, strength, threshold))
                    print(kind, strength, round(100 * report["disturbed"][-1]["mAP50-95"], 1), flush=True)
        target.write_text(json.dumps(report, indent=2) + "\n")
    chart(json.loads(target.read_text()))


if __name__ == "__main__":
    main()
