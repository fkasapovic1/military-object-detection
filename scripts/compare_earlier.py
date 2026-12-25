"""Compare the final model with an earlier YOLOv8m on validation.

The earlier model was trained on the original, uncleaned data with 12 classes, so it has already seen
copies of some validation images. Those images are left out for both models. Test is not used.

python scripts/compare_earlier.py /path/to/yolov8m/best.pt
"""

import argparse
import csv
import json
from pathlib import Path

from evaluate import DATA, ROOT, best_threshold, class_ids, summarize


def seen_images(changes, issues):
    """Validation images with a copy in the original train split, including copies inside validation."""
    seen = {r["related"].split("/")[1] for r in changes
            if "copy_of_val" in r["reason"] and (r["related"] or "").startswith("val/")}
    pairs = [(r["image"], r["issue"].split("/")[1]) for r in issues
             if r["split"] == "val" and "copy_of_val/" in r["issue"]]
    while True:
        linked = {b for a, b in pairs if a in seen} | {a for a, b in pairs if b in seen}
        if linked <= seen:
            return seen
        seen |= linked


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def link_unseen(source, target, seen):
    """Link the remaining validation images and labels into a separate folder."""
    for kind in ("images", "labels"):
        folder = target / "val" / kind
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.iterdir():
            if old.is_symlink():
                old.unlink()
        for file in (source / "val" / kind).iterdir():
            if file.stem not in seen:
                (folder / file.name).symlink_to(file.resolve())
    return len(list((target / "val/images").iterdir()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("earlier", type=Path, help="best.pt of the earlier YOLOv8m")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()

    from ultralytics import YOLO
    seen = seen_images(read_csv(ROOT / "reports/data/changes.csv"), read_csv(ROOT / "reports/data/val_test_issues.csv"))
    report = {"split": "val", "images_left_out": len(seen), "models": {}}
    for name, weights, size in (("earlier_yolov8m", args.earlier, 800),
                                ("main", ROOT / "runs/main/weights/best.pt", 640)):
        model = YOLO(weights)
        folder = ROOT / "runs/eval/unseen_val" / DATA[len(model.names)]
        report["images"] = link_unseen(ROOT / "data" / folder.name, folder, seen)
        yaml = folder / "data.yaml"
        yaml.write_text(json.dumps({"path": str(folder), "train": "val/images", "val": "val/images",
                                    "names": model.names}))
        box = model.val(data=str(yaml), classes=class_ids(model.names), imgsz=size, batch=8, device=args.device,
                        plots=False, verbose=False, project=str(ROOT / "runs/eval")).box
        fused = YOLO(weights).model.fuse(verbose=False)
        report["models"][name] = {"imgsz": size, "parameters": sum(p.numel() for p in fused.parameters()),
                                  **summarize(box, model.names, best_threshold(box.px, box.f1_curve))}
    target = ROOT / "reports/earlier_model/comparison.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n")
    for name, m in report["models"].items():
        print(name, {k: round(100 * m[k], 1) for k in ("mAP50-95", "mAP50", "precision", "recall")})


if __name__ == "__main__":
    main()
