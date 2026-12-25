"""Evaluate a trained model on validation, the warship holdout or the locked test split.

The confidence threshold is chosen on validation (highest mean F1) and reused elsewhere.
Models with 12 and 10 classes are both measured on the same 10 classes, matched by name.
Every run also saves the precision-recall curves to <output>/<run>_<split>_pr.csv and the matches of
every image to runs/eval/<run>_<split>_images.npz, so later analysis does not need another run.

python scripts/evaluate.py main --split val
python scripts/evaluate.py main --split warship
python scripts/evaluate.py main --split test --final   # once, for final models only
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from prepare_dataset import NAMES, SOURCE_NAMES

ROOT = Path(__file__).resolve().parents[1]
DATA = {len(SOURCE_NAMES): "military", len(NAMES): "military10"}


def class_ids(model_names):
    """Ids of the evaluated classes in the model's own numbering."""
    if list(model_names.values()) not in (SOURCE_NAMES, NAMES):
        raise SystemExit("The model's classes do not match this project")
    return [i for i, name in model_names.items() if name in NAMES]


def best_threshold(confidences, f1_curves):
    """Confidence with the highest mean F1, smoothed so that one noisy point cannot win."""
    mean = np.asarray(f1_curves).mean(axis=0)
    width = len(mean) // 20 | 1
    padded = np.pad(mean, width // 2, mode="edge")
    return float(confidences[np.convolve(padded, np.ones(width) / width, mode="valid").argmax()])


def value_at(confidences, curve, threshold):
    return float(np.interp(threshold, confidences, curve))


def summarize(box, names, threshold):
    """Overall and per-class metrics; precision and recall are taken at the threshold."""
    classes = {}
    for i, c in enumerate(box.ap_class_index):
        p, r = (value_at(box.px, curve[i], threshold) for curve in (box.p_curve, box.r_curve))
        classes[names[int(c)]] = {"AP50": float(box.ap50[i]), "AP50-95": float(box.ap[i]),
                                  "precision": p, "recall": r, "F1": 2 * p * r / (p + r) if p + r else 0.0}
    mean = {k: float(np.mean([c[k] for c in classes.values()])) for k in next(iter(classes.values()))}
    return {"mAP50-95": mean["AP50-95"], "mAP50": mean["AP50"], "precision": mean["precision"],
            "recall": mean["recall"], "classes": classes}


def pr_rows(box, names):
    """Header and rows of the precision-recall curves at IoU 0.5, for recall 0, 0.01, ..., 1."""
    recall = np.linspace(0, 1, 101)
    curves = [np.interp(recall, box.px, curve) for curve in box.prec_values]
    header = ["recall", *(names[int(c)] for c in box.ap_class_index)]
    return [header, *([f"{v:.4f}" for v in row] for row in zip(recall, *curves))]


def pack_images(stats, image_names):
    """Join the per-image lists; image i owns the predictions and objects between its offsets."""
    if not len(image_names) == len(stats["conf"]) == len(stats["target_cls"]):
        raise SystemExit("The per-image results do not match the images")
    return {"images": np.array(image_names),
            "prediction_offsets": np.cumsum([0, *map(len, stats["conf"])]),
            "object_offsets": np.cumsum([0, *map(len, stats["target_cls"])]),
            **{k: np.concatenate(stats[k]) for k in ("tp", "conf", "pred_cls", "target_cls")}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="folder name in runs/")
    ap.add_argument("--split", choices=("val", "warship", "test"), default="val")
    ap.add_argument("--final", action="store_true", help="required for the test split")
    ap.add_argument("--output", type=Path, default=ROOT / "reports/eval")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()
    target = args.output / f"{args.run}_{args.split}.json"
    val_report = args.output / f"{args.run}_val.json"
    if args.split == "test" and not args.final:
        ap.error("the test split is locked; add --final only for a final model")
    if args.split == "test" and target.exists():
        ap.error(f"{target} exists; the test split is evaluated once per model")
    if args.split != "val" and not val_report.exists():
        ap.error("run --split val first; it chooses the confidence threshold")

    from ultralytics import YOLO
    model = YOLO(ROOT / "runs" / args.run / "weights/best.pt")
    ids = class_ids(model.names)
    folder = ROOT / "data" / DATA[len(model.names)]
    yaml = folder / ("warship_holdout.yaml" if args.split == "warship" else "original.yaml")
    options = dict(data=str(yaml), split="test" if args.split == "test" else "val", classes=ids,
                   device=args.device, plots=False, verbose=False, project=str(ROOT / "runs/eval"))
    images = {}

    def keep_images(validator):  # Ultralytics clears these lists before validation ends
        images["stats"] = {k: list(v) for k, v in validator.metrics.stats.items()}
        images["names"] = list(validator.metrics.box.image_metrics)

    model.add_callback("on_val_batch_end", keep_images)
    result = model.val(**options)
    packed = pack_images(images["stats"], images["names"])
    threshold = best_threshold(result.box.px, result.box.f1_curve) if args.split == "val" \
        else json.loads(val_report.read_text())["threshold"]
    # Ultralytics fills the confusion matrix only when plots are on
    matrix = model.val(**{**options, "plots": True}, conf=threshold).confusion_matrix.matrix
    if not matrix.sum():
        raise SystemExit("The confusion matrix is empty")
    keep = [*ids, len(model.names)]  # the last row and column are background

    report = {"run": args.run, "split": args.split, "threshold": round(threshold, 4),
              "threshold_source": "max mean F1 on val",
              **summarize(result.box, model.names, threshold),
              "ms_per_image": {k: round(v, 2) for k, v in result.speed.items()},
              "confusion_matrix": {"rows": "predicted", "columns": "true", "labels": [*NAMES, "background"],
                                   "values": matrix[np.ix_(keep, keep)].astype(int).tolist()}}
    args.output.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n")
    with open(args.output / f"{args.run}_{args.split}_pr.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(pr_rows(result.box, model.names))
    np.savez_compressed(ROOT / f"runs/eval/{args.run}_{args.split}_images.npz", names=list(model.names.values()), **packed)
    print(f"\n{args.run} on {args.split}, threshold {threshold:.3f}")
    for k in ("mAP50-95", "mAP50", "precision", "recall"):
        print(f"  {k:<10}{100 * report[k]:6.1f}")
    for name, c in report["classes"].items():
        print(f"  {name:<20}AP50 {100 * c['AP50']:5.1f}  AP50-95 {100 * c['AP50-95']:5.1f}")


if __name__ == "__main__":
    main()
