"""List train images whose labels disagree with a trained model. Nothing is changed here.

Two kinds of candidates are written for manual review:
  * class_mismatch: a confident detection overlaps a label of a different class
  * missing_label: a confident detection overlaps no label at all
"""

import argparse
import csv
from pathlib import Path

import numpy as np
from ultralytics import YOLO


def iou(a, b):
    """IoU matrix of two xyxy box arrays."""
    a, b = np.asarray(a, float).reshape(-1, 4), np.asarray(b, float).reshape(-1, 4)
    top = np.maximum(a[:, None, :2], b[None, :, :2])
    low = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.clip(low - top, 0, None).prod(axis=2)
    area_a, area_b = (a[:, 2:] - a[:, :2]).prod(axis=1), (b[:, 2:] - b[:, :2]).prod(axis=1)
    return inter / np.maximum(area_a[:, None] + area_b[None] - inter, 1e-12)


def disagreements(detections, labels, same_iou=0.7, free_iou=0.1):
    """detections: (cls, conf, x1, y1, x2, y2); labels: (cls, x1, y1, x2, y2)."""
    if not detections:
        return []
    overlap = iou([d[2:] for d in detections], [row[1:] for row in labels])
    found = []
    for d, row in zip(detections, overlap):
        if not len(row) or row.max() < free_iou:
            found.append(("missing_label", d, None))
        elif row.max() >= same_iou:
            touching = {labels[i][0] for i in np.flatnonzero(row >= same_iou)}
            if d[0] not in touching:
                found.append(("class_mismatch", d, labels[int(row.argmax())][0]))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--images", type=Path, default=Path("data/military10/train/images"))
    ap.add_argument("--output", type=Path, default=Path("reports/data/label_candidates.csv"))
    ap.add_argument("--conf", type=float, default=0.6)
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()
    model = YOLO(args.weights)
    rows = []
    for r in model.predict(str(args.images), conf=args.conf, batch=args.batch, device="mps",
                           stream=True, verbose=False):
        path = Path(r.path)
        labels = []
        for line in (path.parents[1] / "labels" / f"{path.stem}.txt").read_text().splitlines():
            c, x, y, w, h = map(float, line.split())
            labels.append((int(c), x - w / 2, y - h / 2, x + w / 2, y + h / 2))
        found = [(int(c), float(p), *map(float, b))
                 for c, p, b in zip(r.boxes.cls, r.boxes.conf, r.boxes.xyxyn.cpu().numpy())]
        for kind, d, old in disagreements(found, labels):
            rows.append([path.stem, kind, model.names[old] if old is not None else "", model.names[d[0]],
                         f"{d[1]:.3f}", *(f"{v:.4f}" for v in d[2:])])
    rows.sort(key=lambda r: -float(r[4]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["image", "kind", "label", "prediction", "confidence", "x1", "y1", "x2", "y2"])
        w.writerows(rows)
    print(f"{len(rows)} candidates in {len({r[0] for r in rows})} images")


if __name__ == "__main__":
    main()
