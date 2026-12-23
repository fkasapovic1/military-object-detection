"""Find every error of a model on validation, count them by type and size, and draw a sample for review.

python scripts/analyze_errors.py find main       # reports/errors/summary.json and errors.csv
python scripts/analyze_errors.py sheets          # images for manual review in data/review_errors/

The confidence threshold is the one evaluate.py chose on validation. The test split is not used.
"""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from check_android import iou
from PIL import Image, ImageDraw
from prepare_dataset import NAMES

ROOT = Path(__file__).resolve().parents[1]
VAL = ROOT / "data/military10/val"
OUT = ROOT / "reports/errors"
SHEETS = ROOT / "data/review_errors"
INPUT = 640
SIZES = (("small", 32), ("medium", 96), ("large", float("inf")))  # COCO limits, side in pixels at the model input
SAMPLE = {"class": 20, "missed": 20, "background": 15, "location": 5}
FIELDS = ("image", "type", "size", "true_class", "predicted_class", "score", "true_box", "predicted_box")


def size_name(box, width, height):
    """Object size as the model sees it, after the image is scaled to its input."""
    scale = INPUT / max(width, height)
    side = ((box[2] - box[0]) * width * (box[3] - box[1]) * height) ** 0.5 * scale
    return next(name for name, limit in SIZES if side < limit)


def find_errors(objects, predictions):
    """Match predictions to labelled objects and return (correct count, errors).

    class: right place, wrong class. location: right class, IoU 0.1 to 0.5.
    duplicate: a second box on an object that is already matched. background: nothing is labelled there.
    missed: a labelled object without any prediction.
    """
    pairs = sorted(((iou(o["box"], p["box"]), i, j) for i, o in enumerate(objects)
                    for j, p in enumerate(predictions)), key=lambda x: -x[0])
    used_objects, used_predictions, errors, correct = set(), set(), [], 0

    def take(allowed):
        for overlap, i, j in pairs:
            if i not in used_objects and j not in used_predictions and allowed(overlap, objects[i], predictions[j]):
                used_objects.add(i)
                used_predictions.add(j)
                yield objects[i], predictions[j]

    def same(o, p):
        return o["class"] == p["class"]

    correct += sum(1 for _ in take(lambda v, o, p: v >= 0.5 and same(o, p)))
    errors += [("class", o, p) for o, p in take(lambda v, o, p: v >= 0.5)]
    errors += [("location", o, p) for o, p in take(lambda v, o, p: v >= 0.1 and same(o, p))]
    errors += [("missed", o, None) for i, o in enumerate(objects) if i not in used_objects]
    for j, p in enumerate(predictions):
        if j not in used_predictions:
            repeated = any(iou(o["box"], p["box"]) >= 0.5 for o in objects)
            errors.append(("duplicate" if repeated else "background", None, p))
    return correct, errors


def read_objects(path):
    objects = []
    for line in path.read_text().splitlines():
        c, x, y, w, h = map(float, line.split())
        objects.append({"class": NAMES[int(c)], "box": [x - w / 2, y - h / 2, x + w / 2, y + h / 2]})
    return objects


def find(run):
    from ultralytics import YOLO
    threshold = json.loads((ROOT / f"reports/eval/{run}_val.json").read_text())["threshold"]
    model = YOLO(ROOT / "runs" / run / "weights/best.pt")
    rows, correct = [], 0
    totals, missed = Counter(), Counter()
    for r in model.predict(VAL / "images", stream=True, conf=threshold, imgsz=INPUT, device="mps", verbose=False):
        height, width = r.orig_shape
        name = Path(r.path).stem
        objects = read_objects(VAL / "labels" / f"{name}.txt") if (VAL / "labels" / f"{name}.txt").exists() else []
        predictions = [{"class": r.names[int(c)], "score": s, "box": b} for c, s, b in
                       zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxyn.tolist())]
        right, errors = find_errors(objects, predictions)
        correct += right
        totals.update(size_name(o["box"], width, height) for o in objects)
        for kind, o, p in errors:
            size = size_name((o or p)["box"], width, height)
            missed[size] += kind == "missed"
            rows.append({"image": name, "type": kind, "size": size, "true_class": o["class"] if o else "",
                         "predicted_class": p["class"] if p else "", "score": f"{p['score']:.3f}" if p else "",
                         "true_box": " ".join(f"{v:.4f}" for v in o["box"]) if o else "",
                         "predicted_box": " ".join(f"{v:.4f}" for v in p["box"]) if p else ""})
    rows.sort(key=lambda r: (r["image"], r["type"], r["true_box"], r["predicted_box"]))
    kinds = defaultdict(Counter)
    for r in rows:
        kinds[r["type"]][f"{r['true_class']} -> {r['predicted_class']}".strip(" ->") if r["type"] == "class"
                         else r["true_class"] or r["predicted_class"]] += 1
    summary = {"run": run, "threshold": threshold, "objects": sum(totals.values()), "correct": correct,
               "errors": dict(Counter(r["type"] for r in rows)),
               "missed_by_size": {s: {"objects": totals[s], "missed": missed[s]} for s, _ in SIZES},
               "details": {k: dict(c.most_common()) for k, c in kinds.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "errors.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


def sample_errors(rows, seed=42):
    """Random errors of every type, at most one per image. Warships are skipped: val has no warship labels."""
    rng, chosen, images = random.Random(seed), [], set()
    for kind, count in SAMPLE.items():
        group = [r for r in rows if r["type"] == kind and r["predicted_class"] != "military_warship"]
        rng.shuffle(group)
        for r in group:
            if count and r["image"] not in images:
                images.add(r["image"])
                chosen.append(r)
                count -= 1
    return chosen


def draw_sheets(rows, columns=2, lines=2, cell=760, height=560):
    SHEETS.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(rows), columns * lines):
        sheet = Image.new("RGB", (columns * cell, lines * (height + 40)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, r in enumerate(rows[start:start + columns * lines]):
            x, y = i % columns * cell, i // columns * (height + 40)
            text = f"#{start + i + 1} {r['type']}: {r['true_class'] or '-'} -> {r['predicted_class'] or '-'} {r['score']}"
            draw.text((x + 6, y + 6), text, fill="black", font_size=24)
            with Image.open(next((VAL / "images").glob(f"{r['image']}.*"))) as photo:
                photo = photo.convert("RGB")
            photo.thumbnail((cell - 10, height - 10))
            pen = ImageDraw.Draw(photo)
            for line in read_objects(VAL / "labels" / f"{r['image']}.txt"):
                pen.rectangle([v * photo.size[k % 2] for k, v in enumerate(line["box"])], outline="magenta", width=2)
            for key, color in (("true_box", "lime"), ("predicted_box", "red")):
                if r[key]:
                    box = [float(v) * photo.size[k % 2] for k, v in enumerate(r[key].split())]
                    pen.rectangle(box, outline=color, width=4)
            sheet.paste(photo, (x, y + 38))
        sheet.save(SHEETS / f"errors_{start // (columns * lines) + 1:02d}.jpg", quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("find", "sheets"))
    ap.add_argument("run", nargs="?", default="main")
    args = ap.parse_args()
    if args.step == "find":
        return find(args.run)
    with open(OUT / "errors.csv", newline="") as f:
        rows = sample_errors(list(csv.DictReader(f)))
    draw_sheets(rows)
    print(f"{len(rows)} errors drawn in {SHEETS}: green = label, red = model, thin magenta = other labels")


if __name__ == "__main__":
    main()
