"""Summarize the training labels for the data notebook, so it works without the dataset.

python scripts/summarize_labels.py   # writes reports/data/label_stats.json
"""

import json
from collections import Counter
from pathlib import Path

import numpy as np
from prepare_dataset import NAMES

ROOT = Path(__file__).resolve().parents[1]
GRID = 20  # cells per side of the position map


def summarize(labels):
    """labels: one list of (class id, x, y, width, height) per image, with values from 0 to 1."""
    sizes = {name: [] for name in NAMES}
    per_image, together, grid = Counter(), Counter(), np.zeros((GRID, GRID), int)
    for rows in labels:
        per_image[len(rows)] += 1
        present = sorted({c for c, *_ in rows})
        together.update((a, b) for a in present for b in present)
        for c, x, y, w, h in rows:
            sizes[NAMES[c]].append(640 * (w * h) ** 0.5)
            grid[min(int(y * GRID), GRID - 1), min(int(x * GRID), GRID - 1)] += 1
    quantiles = {name: [round(float(q), 1) for q in np.percentile(v, (10, 25, 50, 75, 90))]
                 for name, v in sizes.items() if v}
    return {"objects_per_image": dict(sorted(per_image.items())),
            "size_quantiles_10_25_50_75_90": quantiles,
            "images_with_both_classes": [[together[a, b] for b in range(len(NAMES))] for a in range(len(NAMES))],
            "classes": NAMES, "object_centres": grid.tolist()}


def read_labels(path):
    rows = (line.split() for line in path.read_text().splitlines() if line.strip())
    return [(int(c), *map(float, box)) for c, *box in rows]


def main():
    files = sorted((ROOT / "data/military10/train/labels").glob("*.txt"))
    report = {"split": "train", "images": len(files), **summarize(map(read_labels, files))}
    (ROOT / "reports/data/label_stats.json").write_text(json.dumps(report) + "\n")
    print(f"{len(files)} label files")


if __name__ == "__main__":
    main()
