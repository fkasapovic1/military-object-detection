"""Compare trained runs on the validation split, overall and per class. Never uses the test split.

python scripts/compare_runs.py baseline_3ep balanced_3ep --output reports/pilot
"""

import argparse
import csv
import json
from pathlib import Path

import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
SHOWN = ("data", "epochs", "time", "imgsz", "batch", "optimizer", "lr0", "mosaic", "mixup", "close_mosaic", "seed")


def evaluate(run, data, device):
    folder = ROOT / "runs" / run
    m = YOLO(folder / "weights/best.pt").val(data=str(data), split="val", device=device, plots=False, verbose=False)
    args = yaml.safe_load((folder / "args.yaml").read_text())
    args["data"] = Path(args["data"]).name
    with open(folder / "results.csv") as f:
        rows = list(csv.DictReader(f))
    return {
        "settings": {k: args.get(k) for k in SHOWN},
        "hours": round(float(rows[-1]["time"]) / 3600, 2),
        "mAP50-95": float(m.box.map), "mAP50": float(m.box.map50),
        "precision": float(m.box.mp), "recall": float(m.box.mr),
        "classes": {m.names[int(c)]: {"AP50": float(m.box.ap50[i]), "AP50-95": float(m.box.ap[i])}
                    for i, c in enumerate(m.box.ap_class_index)},
    }


def to_markdown(results):
    runs = list(results)
    head = "| | " + " | ".join(runs) + " |\n|---|" + "---:|" * len(runs)
    lines = [head]
    for key in ("mAP50-95", "mAP50", "precision", "recall"):
        lines.append(f"| **{key}** | " + " | ".join(f"{100 * results[r][key]:.1f}" for r in runs) + " |")
    lines += ["", "AP50-95 po klasi (%):", "", head]
    for name in results[runs[0]]["classes"]:
        lines.append(f"| {name} | " + " | ".join(f"{100 * results[r]['classes'][name]['AP50-95']:.1f}" for r in runs) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--data", type=Path, default=ROOT / "data/military/original.yaml")
    ap.add_argument("--output", type=Path, default=ROOT / "reports/pilot")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()
    results = {run: evaluate(run, args.data.resolve(), args.device) for run in args.runs}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    table = to_markdown(results)
    (args.output / "comparison.md").write_text("# Poređenje na validaciji\n\n" + table)
    print(table)


if __name__ == "__main__":
    main()
