"""Compare the two output branches of YOLO26 on validation, without any training.

python scripts/compare_heads.py main

"one_to_many" gives several boxes per object and needs NMS; "one_to_one" gives one box and does not.
Each branch gets its own confidence threshold, chosen in the same way as in evaluate.py.
"""

import argparse
import json
from pathlib import Path

from evaluate import DATA, best_threshold, class_ids, summarize

ROOT = Path(__file__).resolve().parents[1]
BRANCHES = {"one_to_many": None, "one_to_one": False}  # the "nms" option that selects the branch


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", help="folder name in runs/")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()

    from ultralytics import YOLO
    report = {"run": args.run, "split": "val"}
    for branch, nms in BRANCHES.items():
        model = YOLO(ROOT / "runs" / args.run / "weights/best.pt")
        used = []  # validation works on its own copy of the model, so the branch is read from there
        model.add_callback("on_val_end", lambda validator: used.append(validator.end2end))
        result = model.val(data=str(ROOT / "data" / DATA[len(model.names)] / "original.yaml"), split="val",
                           classes=class_ids(model.names), nms=nms, device=args.device, plots=False,
                           verbose=False, project=str(ROOT / "runs/eval"))
        if used != [nms is False]:
            raise SystemExit(f"The {branch} branch was not used")
        threshold = best_threshold(result.box.px, result.box.f1_curve)
        report[branch] = {"threshold": round(threshold, 4), **summarize(result.box, model.names, threshold)}
        print(branch, {k: round(100 * report[branch][k], 1) for k in ("mAP50-95", "mAP50", "precision", "recall")})
    (ROOT / f"reports/eval/{args.run}_heads.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
