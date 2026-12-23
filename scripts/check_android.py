"""Check that the Android app finds the same objects as Python on 10 validation images.

python scripts/check_android.py prepare    # choose images, run the models in Python
# run ModelCheck on the phone (commands are in android/README.md)
python scripts/check_android.py compare    # writes reports/android/parity.json

Needs the packages from requirements-export.txt.
"""

import argparse
import json
import random
import shutil
import statistics
from pathlib import Path

from prepare_dataset import NAMES

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "runs/android_check"
VAL = ROOT / "data/military10/val"
OUT = ROOT / "reports/android"
MIN_SCORE = 0.1  # the same limits as YoloDecoder.kt
MAX_IOU = 0.6
MAX_RESULTS = 100
COMPARED_SCORE = 0.25  # weaker detections are not compared, they are never shown on their own


def choose_images(labels, count=10, seed=42):
    """One random image per class that has labels, filled up with other labelled images."""
    rng = random.Random(seed)
    by_class = {}
    for name in sorted(labels):
        for c in set(labels[name]):
            by_class.setdefault(c, []).append(name)
    chosen = []
    for c in sorted(by_class):
        chosen.append(rng.choice([n for n in by_class[c] if n not in chosen] or by_class[c]))
    rest = [n for n in sorted(labels) if labels[n] and n not in chosen]
    return (chosen + rng.sample(rest, min(len(rest), max(0, count - len(chosen)))))[:count]


def iou(a, b):
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return 0.0
    shared = width * height
    return shared / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - shared)


def match(expected, found, min_score=COMPARED_SCORE, min_iou=0.5):
    """Pair boxes of the same class. A strong box may pair with one just under the limit."""
    pairs, free = [], list(found)
    missing = 0
    for e in sorted(expected, key=lambda d: -d["score"]):
        options = [f for f in free if f["class"] == e["class"] and iou(e["box"], f["box"]) >= min_iou]
        best = max(options, key=lambda f: iou(e["box"], f["box"]), default=None)
        if best:
            free.remove(best)
            if max(e["score"], best["score"]) >= min_score:
                pairs.append((iou(e["box"], best["box"]), abs(e["score"] - best["score"])))
        elif e["score"] >= min_score:
            missing += 1
    return pairs, missing, sum(f["score"] >= min_score for f in free)


def prepare():
    from ultralytics import YOLO
    labels = {p.stem: [int(line.split()[0]) for line in p.read_text().splitlines()]
              for p in (VAL / "labels").glob("*.txt")}
    WORK.mkdir(parents=True, exist_ok=True)
    images = []
    for name in choose_images(labels):
        source = next(p for p in (VAL / "images").glob(f"{name}.*"))
        images.append(shutil.copyfile(source, WORK / f"{name}.jpg"))
    expected = {}
    for path in sorted((ROOT / "runs/main/weights").glob("best_*_*.tflite")):
        shutil.copyfile(path, WORK / path.name)
        model, size = YOLO(path, task="detect"), int(path.stem.split("_")[1])
        expected[path.stem] = {}
        for image in images:
            boxes = model.predict(image, imgsz=size, conf=MIN_SCORE, iou=MAX_IOU, max_det=MAX_RESULTS,
                                  device="cpu", verbose=False)[0].boxes
            expected[path.stem][image.name] = [
                {"class": NAMES[int(c)], "score": s, "box": b}
                for c, s, b in zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxyn.tolist())]
    (WORK / "expected.json").write_text(json.dumps(expected))
    print(f"{len(images)} images and {len(expected)} models are in {WORK}")


def compare():
    expected = json.loads((WORK / "expected.json").read_text())
    phone = json.loads((WORK / "results.json").read_text())
    report = {}
    for model, images in expected.items():
        results = [match(images[name], phone[model]["detections"][name]) for name in images]
        pairs = [p for r in results for p in r[0]]
        times = sorted(phone[model]["ms"][10:])  # the first runs warm up the phone
        report[model] = {
            "accelerator": phone[model]["accelerator"], "images": len(images), "same_objects": len(pairs),
            "only_python": sum(r[1] for r in results), "only_phone": sum(r[2] for r in results),
            "mean_iou": round(statistics.mean(p[0] for p in pairs), 3) if pairs else None,
            "min_iou": round(min(p[0] for p in pairs), 3) if pairs else None,
            "max_score_difference": round(max(p[1] for p in pairs), 3) if pairs else None,
            "median_ms": round(statistics.median(times), 1), "p95_ms": round(times[int(0.95 * (len(times) - 1))], 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "parity.json").write_text(json.dumps({"image_names": sorted(next(iter(expected.values()))),
                                                 "models": report}, indent=2) + "\n")
    for model, r in report.items():
        print(model, r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("prepare", "compare"))
    {"prepare": prepare, "compare": compare}[ap.parse_args().step]()
