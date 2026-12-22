"""Build a cleaned working copy of the dataset. The source folder is only read.

Rules (every train change is logged in reports/data/changes.csv):
  * classes in DROPPED are left out of every split and the rest are renumbered
  * val and test images are copied byte for byte; in their labels only the class
    numbers change and rows of dropped classes go; other problems are only reported
  * train images that match a val/test image (same bytes or near-identical) are removed
  * exact duplicates inside train are reduced to the copy with the most boxes; if the
    copies give one object different classes, all of them are removed
  * train images marked "remove" in reports/data/label_review.csv are removed
  * train images with an empty label file are removed (review showed unlabelled objects)
  * polygon rows become boxes; malformed, zero-size and repeated rows are removed
  * blocks of warship images move to a diagnostic holdout, as val/test have no warship labels
"""

import argparse
import csv
import hashlib
import json
import math
import random
import shutil
import warnings
from collections import Counter, defaultdict
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

SOURCE_NAMES = ["camouflage_soldier", "weapon", "military_tank", "military_truck", "military_vehicle",
                "civilian", "soldier", "civilian_vehicle", "military_artillery", "trench",
                "military_aircraft", "military_warship"]
DROPPED = ("civilian", "trench")  # 52 and 4 train objects: too few to learn or to measure
NAMES = [n for n in SOURCE_NAMES if n not in DROPPED]
NEW_ID = {i: NAMES.index(n) for i, n in enumerate(SOURCE_NAMES) if n not in DROPPED}
SPLITS = ("train", "val", "test")
WARSHIP = NAMES.index("military_warship")
HOLDOUT = "warship_holdout"


def parse_labels(text):
    """Return (valid rows, issues). A row is (class, x, y, w, h), normalised."""
    rows, issues = [], []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        try:
            cls, values = int(parts[0]), [float(v) for v in parts[1:]]
        except ValueError:
            issues.append("unparseable_row_removed")
            continue
        if not 0 <= cls < len(SOURCE_NAMES) or not all(map(math.isfinite, values)):
            issues.append("invalid_value_row_removed")
            continue
        if len(values) >= 6 and len(values) % 2 == 0:
            xs, ys = values[0::2], values[1::2]
            values = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
                      max(xs) - min(xs), max(ys) - min(ys)]
            issues.append("polygon_converted_to_box")
        if len(values) != 4:
            issues.append("wrong_column_count_row_removed")
            continue
        x, y, w, h = values
        if w <= 0 or h <= 0:
            issues.append("zero_size_row_removed")
            continue
        x1, y1, x2, y2 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        if min(x1, y1) < -1e-3 or max(x2, y2) > 1 + 1e-3:
            x1, y1, x2, y2 = (min(max(v, 0.0), 1.0) for v in (x1, y1, x2, y2))
            if x2 <= x1 or y2 <= y1:
                issues.append("outside_image_row_removed")
                continue
            x, y, w, h = (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1
            issues.append("box_clipped_to_image")
        row = (cls, x, y, w, h)
        if row in rows:
            issues.append("repeated_row_removed")
            continue
        rows.append(row)
    return rows, issues


def renumber(text):
    """Drop rows of dropped classes and renumber the others; the rest of each row is unchanged."""
    lines = []
    for line in text.splitlines(keepends=True):
        first = line.split(maxsplit=1)[:1]
        if first and first[0].isdigit() and int(first[0]) < len(SOURCE_NAMES):
            if int(first[0]) not in NEW_ID:
                continue
            line = line.replace(first[0], str(NEW_ID[int(first[0])]), 1)
        lines.append(line)
    return "".join(lines)


def same_object_clash(a, b, min_iou=0.6):
    """True if a box in a and a box in b cover the same object but differ in class."""
    for c1, x1, y1, w1, h1 in a:
        for c2, x2, y2, w2, h2 in b:
            iw = min(x1 + w1 / 2, x2 + w2 / 2) - max(x1 - w1 / 2, x2 - w2 / 2)
            ih = min(y1 + h1 / 2, y2 + h2 / 2) - max(y1 - h1 / 2, y2 - h2 / 2)
            inter = max(0, iw) * max(0, ih)
            if c1 != c2 and inter / (w1 * h1 + w2 * h2 - inter) >= min_iou:
                return True
    return False


def fingerprint(path):
    """Return (md5, 256-bit difference hash, 32x32 grey thumbnail)."""
    warnings.filterwarnings("ignore", category=UserWarning, module="PIL")
    md5 = hashlib.md5(path.read_bytes()).hexdigest()
    with Image.open(path) as image:
        grey = image.convert("L")
    small = np.asarray(grey.resize((17, 16), Image.BILINEAR)).astype(int)
    dhash = np.packbits((small[:, 1:] > small[:, :-1]).ravel())
    thumb = np.asarray(grey.resize((32, 32), Image.BILINEAR)).astype(np.int16).ravel()
    return md5, dhash, thumb


def near_matches(queries, references, prints, max_bits, max_diff):
    """Map each query that is near-identical to a reference to its closest reference."""
    if not queries or not references:
        return {}
    hashes = np.stack([prints[r][1] for r in references])
    thumbs = np.stack([prints[r][2] for r in references])
    found = {}
    for q in queries:
        bits = np.bitwise_count(hashes ^ prints[q][1]).sum(axis=1)
        candidates = np.flatnonzero(bits <= max_bits)
        if len(candidates):
            diff = np.abs(thumbs[candidates] - prints[q][2]).mean(axis=1)
            best = int(diff.argmin())
            if diff[best] <= max_diff:
                found[q] = references[candidates[best]]
    return found


def repeat_factors(image_classes, threshold, cap):
    """LVIS-style repeat factor per image, driven by its rarest class."""
    freq = Counter(c for classes in image_classes.values() for c in classes)
    n = len(image_classes)
    per_class = {c: min(cap, max(1.0, math.sqrt(threshold / (k / n)))) for c, k in freq.items()}
    return {k: max((per_class[c] for c in cls), default=1.0) for k, cls in image_classes.items()}, per_class


def count(labels):
    objects, images = Counter(), Counter()
    for rows in labels:
        objects.update(r[0] for r in rows)
        images.update({r[0] for r in rows})
    return {n: {"images": images[i], "objects": objects[i]} for i, n in enumerate(NAMES)}


def write_yaml(path, root, train):
    names = "\n".join(f"  {i}: {n}" for i, n in enumerate(NAMES))
    path.write_text(f"path: {root}\ntrain: {train}\nval: val/images\ntest: test/images\nnames:\n{names}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--output", type=Path, default=Path("data/military10"))
    ap.add_argument("--reports", type=Path, default=Path("reports/data"))
    ap.add_argument("--max-bits", type=int, default=16)
    ap.add_argument("--max-diff", type=float, default=10.0)
    ap.add_argument("--repeat-threshold", type=float, default=0.05)
    ap.add_argument("--repeat-cap", type=float, default=3.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    source, out = args.source.resolve(), args.output.resolve()
    if out.exists():
        raise SystemExit(f"{out} already exists; choose another --output or move it away first")
    if out.is_relative_to(source) or source.is_relative_to(out):
        raise SystemExit("--output and --source must not contain each other")

    images = {s: sorted((source / s / "images").glob("*.jpg")) for s in SPLITS}
    keys = [(s, p.stem) for s in SPLITS for p in images[s]]
    paths = {(s, p.stem): p for s in SPLITS for p in images[s]}
    with Pool(args.workers) as pool:
        prints = dict(zip(keys, pool.map(fingerprint, [paths[k] for k in keys], chunksize=64)))
    raw = {k: (source / k[0] / "labels" / f"{k[1]}.txt").read_text() for k in keys}
    parsed, dropped_rows = {}, {}
    for k, text in raw.items():
        rows, issues = parse_labels(text)
        parsed[k] = [(NEW_ID[r[0]], *r[1:]) for r in rows if r[0] in NEW_ID], issues
        dropped_rows[k] = len(rows) - len(parsed[k][0])

    log = []
    train = [k for k in keys if k[0] == "train"]
    held_out = [k for k in keys if k[0] != "train"]
    removed = set()

    def drop(key, reason, related=None):
        removed.add(key)
        log.append((key[0], key[1], "image_removed", reason, "/".join(related) if related else ""))

    by_md5 = defaultdict(list)
    for k in keys:
        by_md5[prints[k][0]].append(k)
    for group in by_md5.values():
        outside = [k for k in group if k[0] != "train"]
        if outside:
            for k in group:
                if k[0] == "train":
                    drop(k, "exact_copy_of_val_or_test", outside[0])
    review = args.reports / "label_review.csv"
    if review.exists():
        with open(review, newline="") as f:
            for row in csv.DictReader(f):
                k = ("train", row["image"])
                if k not in paths:
                    raise SystemExit(f"{review}: unknown train image {row['image']}")
                if row["decision"] == "remove" and k not in removed:
                    drop(k, "missing_label_found_in_review")
    left = [k for k in train if k not in removed]
    for k, ref in near_matches(left, held_out, prints, args.max_bits, args.max_diff).items():
        drop(k, "near_copy_of_val_or_test", ref)
    conflicts = clashing = 0
    for group in by_md5.values():
        inside = [k for k in group if k[0] == "train" and k not in removed]
        if any(same_object_clash(parsed[a][0], parsed[b][0]) for a, b in combinations(inside, 2)):
            clashing += 1
            for k in inside:
                drop(k, "conflicting_duplicate_labels", next(o for o in inside if o != k))
            continue
        if len(inside) > 1:
            conflicts += len({frozenset(r[0] for r in parsed[k][0]) for k in inside}) > 1
            keep = min(inside, key=lambda k: (-len(parsed[k][0]), k))
            for k in inside:
                if k != keep:
                    drop(k, "exact_duplicate_in_train", keep)
    for k in train:
        if k not in removed and not parsed[k][0]:
            drop(k, "only_dropped_classes" if dropped_rows[k] else "no_valid_label")

    # Neighbouring ids are often augmented versions of one photo, so hold out whole blocks.
    ships = [k for k in train if k not in removed and any(r[0] == WARSHIP for r in parsed[k][0])]
    block = max(1, len(ships) // 100)
    holdout = [k for i, k in enumerate(ships) if (i // block) % 10 == 5]
    left = [k for k in train if k not in removed and k not in set(holdout)]
    for k, ref in near_matches(left, holdout, prints, args.max_bits, args.max_diff).items():
        drop(k, "near_copy_of_warship_holdout", ref)
    for k in holdout:
        log.append((k[0], k[1], "moved_to_warship_holdout", "class_absent_from_val_and_test", ""))
    final = [k for k in train if k not in removed and k not in set(holdout)]

    for k in final + holdout:
        for issue, n in Counter(parsed[k][1]).items():
            log.append((k[0], k[1], "label_fixed", issue, f"rows={n}"))
        if dropped_rows[k]:
            log.append((k[0], k[1], "label_fixed", "dropped_class_removed", f"rows={dropped_rows[k]}"))

    for split, group in (("train", final), (HOLDOUT, holdout), ("val", None), ("test", None)):
        group = [k for k in keys if k[0] == split] if group is None else group
        for sub in ("images", "labels"):
            (out / split / sub).mkdir(parents=True)
        for k in group:
            shutil.copyfile(paths[k], out / split / "images" / paths[k].name)
            text = renumber(raw[k]) if split in ("val", "test") else "".join(
                f"{r[0]} " + " ".join(f"{v:.6f}" for v in r[1:]) + "\n" for r in parsed[k][0])
            (out / split / "labels" / f"{k[1]}.txt").write_text(text)
    for k in held_out:  # the locked splits must match the source apart from class numbers
        assert hashlib.md5((out / k[0] / "images" / paths[k].name).read_bytes()).hexdigest() == prints[k][0]
        assert (out / k[0] / "labels" / f"{k[1]}.txt").read_text() == renumber(raw[k])

    rng = random.Random(args.seed)
    factors, per_class = repeat_factors({k: {r[0] for r in parsed[k][0]} for k in final},
                                        args.repeat_threshold, args.repeat_cap)
    repeated = []
    for k in final:
        whole, part = divmod(factors[k], 1)
        repeated += [k] * (int(whole) + (rng.random() < part))
    (out / "train_balanced.txt").write_text(
        "".join(f"{out / 'train' / 'images' / paths[k].name}\n" for k in repeated))
    write_yaml(out / "original.yaml", out, "train/images")
    write_yaml(out / "balanced.yaml", out, "train_balanced.txt")
    write_yaml(out / "warship_holdout.yaml", out, "train/images")
    y = out / "warship_holdout.yaml"
    y.write_text(y.read_text().replace("val: val/images", f"val: {HOLDOUT}/images"))

    args.reports.mkdir(parents=True, exist_ok=True)
    with open(args.reports / "changes.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["split", "image", "action", "reason", "related"])
        w.writerows(sorted(log))
    with open(args.reports / "val_test_issues.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["split", "image", "issue"])
        for k in held_out:
            # Names describe the train fix; in val/test nothing is changed.
            found = {i.replace("_row_removed", "").replace("_converted_to_box", "").replace("_clipped_to_image", "_crosses_border").replace("_removed", "")
                     for i in parsed[k][1]}
            if not raw[k].strip():
                found.add("empty_label")
            if dropped_rows[k]:
                found.add("dropped_class_removed" if parsed[k][0] else "only_dropped_classes")
            for other in by_md5[prints[k][0]]:
                if other[0] != "train" and other != k:
                    found.add(f"exact_copy_of_{other[0]}/{other[1]}")
            w.writerows((k[0], k[1], i) for i in sorted(found))
    summary = {
        "parameters": {"max_bits": args.max_bits, "max_diff": args.max_diff, "seed": args.seed,
                       "repeat_threshold": args.repeat_threshold, "repeat_cap": args.repeat_cap},
        "images": {"train_before": len(train), "train_after": len(final), HOLDOUT: len(holdout),
                   "val": len(images["val"]), "test": len(images["test"]), "train_balanced": len(repeated)},
        "removed_train_images": dict(Counter(r[3] for r in log if r[2] == "image_removed")),
        "images_with_label_fixes": dict(Counter(r[3] for r in log if r[2] == "label_fixed")),
        "train_duplicate_groups_removed_for_conflicting_labels": clashing,
        "train_duplicate_groups_with_missing_boxes": conflicts,
        "dropped_classes": {n: {s: sum(r[0] == SOURCE_NAMES.index(n) for k in keys if k[0] == s
                                       for r in parse_labels(raw[k])[0]) for s in SPLITS} for n in DROPPED},
        "repeat_factor": {NAMES[c]: round(v, 2) for c, v in sorted(per_class.items())},
        "classes": {
            "train_before": count(parsed[k][0] for k in train),
            "train_after": count(parsed[k][0] for k in final),
            "train_balanced": count(parsed[k][0] for k in repeated),
            HOLDOUT: count(parsed[k][0] for k in holdout),
            "val": count(parsed[k][0] for k in keys if k[0] == "val"),
            "test": count(parsed[k][0] for k in keys if k[0] == "test"),
        },
    }
    (args.reports / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "classes"}, indent=2))


if __name__ == "__main__":
    main()
