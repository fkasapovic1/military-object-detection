"""Measure how much accuracy the exported LiteRT models lose on validation.

python scripts/compare_exports.py --size 640 --variant int8   # one model, repeat for each
python scripts/compare_exports.py --table                     # table from all results

Every image is padded to a square, as in the Android app. The numbers for PyTorch are therefore
a little different from evaluate.py, which uses rectangular batches.
"""

import argparse
import json
from pathlib import Path

from evaluate import DATA, summarize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/export"
VARIANTS = ("pytorch", "fp32", "int8")


def model_path(run, size, variant):
    name = "best.pt" if variant == "pytorch" else f"best_{size}_{variant}.tflite"
    return ROOT / "runs" / run / "weights" / name


def measure(run, size, variant):
    from ultralytics import YOLO
    path = model_path(run, size, variant)
    threshold = json.loads((ROOT / f"reports/eval/{run}_val.json").read_text())["threshold"]
    result = YOLO(path, task="detect").val(
        data=str(ROOT / "data" / DATA[10] / "original.yaml"), split="val", imgsz=size, rect=False,
        device="mps" if variant == "pytorch" else "cpu", plots=False, verbose=False, project=str(ROOT / "runs/eval"))
    report = {"run": run, "variant": variant, "imgsz": size, "file_mb": round(path.stat().st_size / 1e6, 1),
              "threshold": threshold, **summarize(result.box, result.names, threshold)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{run}_{size}_{variant}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{size} {variant}: mAP50-95 {100 * report['mAP50-95']:.1f}, mAP50 {100 * report['mAP50']:.1f}")


def number(value, sign=False):
    value = round(value, 1) or 0.0  # no "-0,0"
    return f"{value:{'+' if sign and value else ''}.1f}".replace(".", ",").replace("-", "−")


def table(reports):
    """Markdown rows, largest input first; the loss is relative to PyTorch with the same input size."""
    reference = {r["imgsz"]: r["mAP50-95"] for r in reports if r["variant"] == "pytorch"}
    lines = ["| Ulaz | Model | Veličina (MB) | mAP50-95 | mAP50 | Precision | Recall | Razlika mAP50-95 |",
             "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for r in sorted(reports, key=lambda r: (-r["imgsz"], VARIANTS.index(r["variant"]))):
        values = " | ".join(number(100 * r[k]) for k in ("mAP50-95", "mAP50", "precision", "recall"))
        loss = "-" if r["variant"] == "pytorch" else number(100 * (r["mAP50-95"] - reference[r["imgsz"]]), sign=True)
        name = {"pytorch": "PyTorch", "fp32": "LiteRT FP32", "int8": "LiteRT INT8"}[r["variant"]]
        lines.append(f"| {r['imgsz']} | {name} | {number(r['file_mb'])} | {values} | {loss} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="main")
    ap.add_argument("--size", type=int, default=640)
    ap.add_argument("--variant", choices=VARIANTS, default="fp32")
    ap.add_argument("--table", action="store_true")
    args = ap.parse_args()
    if not args.table:
        return measure(args.run, args.size, args.variant)
    reports = [json.loads(p.read_text()) for p in OUT.glob(f"{args.run}_*.json")]
    (OUT / "comparison.md").write_text(table(reports))
    print(table(reports))


if __name__ == "__main__":
    main()
