"""Draw chosen validation images with correct detections (top row) and errors (bottom row).

The images were picked by hand to show typical cases, so they say nothing about how often each happens.

python scripts/show_examples.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
VAL, OUT = ROOT / "data/military10/val", ROOT / "reports/examples"
BLUE, ORANGE, INK = "#257de0", "#e0651a", "#191919"
EXAMPLES = (("022813", "Tri aviona"), ("011673", "Artiljerija"),
            ("003759", "Skriven kamuflirani vojnik"), ("011493", "Kamioni"),
            ("011697", "Artiljerija nazvana tenkom"), ("011417", "Kamion nazvan tenkom"),
            ("003727", "Propušten kamuflirani vojnik"), ("011503", "Propušteni automobil i manji objekti"))


def overlap(a, b):
    """IoU of two boxes given as x1, y1, x2, y2."""
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return 0.0
    shared = width * height
    return shared / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - shared)


def read_objects(text, width, height):
    """Labelled objects as (class id, box in pixels)."""
    objects = []
    for line in text.splitlines():
        c, x, y, w, h = map(float, line.split())
        objects.append((int(c), ((x - w / 2) * width, (y - h / 2) * height, (x + w / 2) * width, (y + h / 2) * height)))
    return objects


def judge(predictions, objects):
    """Mark every prediction as correct or not and return the objects that no prediction covers."""
    correct = [any(c == k and overlap(box, b) >= 0.5 for k, b in objects) for c, box in predictions]
    missed = [(k, b) for k, b in objects if all(overlap(b, box) < 0.5 for _, box in predictions)]
    return correct, missed


def crop_window(width, height, ratio=1.5):
    """Centred part of the image with the given width to height ratio, as x1, y1, x2, y2."""
    w, h = min(width, height * ratio), min(height, width / ratio)
    return (width - w) / 2, (height - h) / 2, (width + w) / 2, (height + h) / 2


def draw(ax, box, color, text, dashed=False):
    ax.add_patch(Rectangle(box[:2], box[2] - box[0], box[3] - box[1], fill=False, edgecolor=color, linewidth=2.2,
                           linestyle="--" if dashed else "-"))
    if text:
        ax.annotate(text, box[:2], xytext=(0, 2), textcoords="offset points", fontsize=8, color="white",
                    va="bottom", clip_on=True, bbox={"facecolor": color, "edgecolor": "none", "pad": 1.5}, annotation_clip=True)


def main():
    from ultralytics import YOLO
    model = YOLO(ROOT / "runs/main/weights/best.pt")
    threshold = json.loads((ROOT / "reports/eval/main_val.json").read_text())["threshold"]
    plt.rcParams.update({"font.family": "sans-serif", "text.color": INK})
    fig, axes = plt.subplots(2, 4, figsize=(14, 5.7))
    for ax, (name, title) in zip(axes.flat, EXAMPLES):
        path = next((VAL / "images").glob(f"{name}.*"))
        image = Image.open(path).convert("RGB")
        found = model.predict(path, conf=threshold, device="cpu", verbose=False)[0].boxes
        predictions = [(int(b.cls), tuple(b.xyxy[0].tolist())) for b in found]
        correct, missed = judge(predictions, read_objects((VAL / f"labels/{name}.txt").read_text(), *image.size))
        x1, y1, x2, y2 = crop_window(*image.size)
        ax.imshow(image)
        ax.set_xlim(x1, x2)
        ax.set_ylim(y2, y1)
        for (c, box), b, ok in zip(predictions, found, correct):
            draw(ax, box, BLUE if ok else ORANGE, f"{model.names[c]} {100 * float(b.conf):.0f}%")
        for _, box in missed:
            draw(ax, box, ORANGE, "", dashed=True)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", pad=6)
        ax.axis("off")
        print(name, title, [(model.names[c], ok) for (c, _), ok in zip(predictions, correct)], "missed", len(missed))
    fig.text(0.01, 0.012, "Plavo: tačna detekcija.  Narandžasto: pogrešna klasa.  Isprekidano: propušten označeni objekat.", fontsize=10)
    fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=1.2, w_pad=1)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "detections.jpg", dpi=130, pil_kwargs={"quality": 88})


if __name__ == "__main__":
    main()
