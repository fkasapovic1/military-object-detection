"""Manual check of the near-duplicate rule: were the removed train images really copies?

python scripts/review_pairs.py sheets --source /path/to/military_object_dataset
python scripts/review_pairs.py result --wrong 14 37     # numbers of pairs that are NOT the same photo
"""

import argparse
import csv
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CHANGES = ROOT / "reports/data/changes.csv"
REPORT = ROOT / "reports/data/pair_review.csv"
SHEETS = ROOT / "data/review_pairs"
CELL, ROWS, COLUMNS = 330, 5, 2


def sample_pairs(changes, size, seed):
    """Random sample of removed near copies as (train image, matching val/test image)."""
    pairs = sorted((r["image"], r["related"]) for r in changes if r["reason"] == "near_copy_of_val_or_test")
    return sorted(random.Random(seed).sample(pairs, min(size, len(pairs))))


def wilson(wrong, total, z=1.96):
    """95% confidence interval for a share; reliable for small counts, including zero."""
    share, z2 = wrong / total, z * z
    centre = share + z2 / (2 * total)
    margin = z * math.sqrt(share * (1 - share) / total + z2 / (4 * total * total))
    return max(0.0, (centre - margin) / (1 + z2 / total)), min(1.0, (centre + margin) / (1 + z2 / total))


def draw_sheets(pairs, source):
    SHEETS.mkdir(parents=True, exist_ok=True)
    per_sheet = ROWS * COLUMNS
    for start in range(0, len(pairs), per_sheet):
        sheet = Image.new("RGB", (COLUMNS * (2 * CELL + 30), ROWS * (CELL + 30)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, (image, related) in enumerate(pairs[start:start + per_sheet]):
            x, y = i % COLUMNS * (2 * CELL + 30), i // COLUMNS * (CELL + 30)
            split, name = related.split("/")
            draw.text((x + 4, y + 4), f"#{start + i + 1}   train/{image}   |   {related}", fill="black", font_size=18)
            for j, path in enumerate((source / "train/images" / f"{image}.jpg", source / split / "images" / f"{name}.jpg")):
                with Image.open(path) as photo:
                    photo = photo.convert("RGB")
                    photo.thumbnail((CELL - 4, CELL - 4))
                    sheet.paste(photo, (x + j * CELL, y + 28))
        sheet.save(SHEETS / f"pairs_{start // per_sheet + 1:02d}.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("sheets", "result"))
    ap.add_argument("--source", type=Path)
    ap.add_argument("--wrong", type=int, nargs="*", default=[])
    ap.add_argument("--size", type=int, default=100)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    with open(CHANGES, newline="") as f:
        pairs = sample_pairs(csv.DictReader(f), args.size, args.seed)
    if args.step == "sheets":
        if not args.source:
            ap.error("--source is required for sheets")
        draw_sheets(pairs, args.source)
        print(f"{len(pairs)} pairs written to {SHEETS}")
        return
    wrong = set(args.wrong)
    if not wrong <= set(range(1, len(pairs) + 1)):
        ap.error(f"pair numbers must be between 1 and {len(pairs)}")
    with open(REPORT, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["number", "train_image", "matched_image", "same_photo"])
        w.writerows((i, *p, "no" if i in wrong else "yes") for i, p in enumerate(pairs, 1))
    low, high = wilson(len(wrong), len(pairs))
    print(json.dumps({"checked": len(pairs), "wrong": len(wrong), "share": len(wrong) / len(pairs),
                      "ci95": [round(low, 3), round(high, 3)]}))


if __name__ == "__main__":
    main()
