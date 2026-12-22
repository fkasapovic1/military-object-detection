"""Train or resume a detector. Defaults come from configs/train.yaml; key=value overrides them.

python scripts/train.py --data data/military/balanced.yaml --name main
python scripts/train.py --data data/military/original.yaml --name pilot epochs=3 time=null fraction=0.3
python scripts/train.py --resume runs/main/weights/last.pt
"""

import argparse
from pathlib import Path

import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, default=ROOT / "configs/train.yaml")
    ap.add_argument("--data", type=Path)
    ap.add_argument("--name")
    ap.add_argument("--resume", type=Path)
    ap.add_argument("overrides", nargs="*", metavar="key=value")
    args = ap.parse_args()
    if args.resume:
        YOLO(args.resume).train(resume=True)
        return
    if not (args.data and args.name):
        ap.error("--data and --name are required unless --resume is used")
    cfg = yaml.safe_load(args.config.read_text())
    for item in args.overrides:
        key, value = item.split("=", 1)
        cfg[key] = yaml.safe_load(value)
    model = YOLO(cfg.pop("model"))
    model.train(data=str(args.data.resolve()), project=str(ROOT / "runs"), name=args.name, **cfg)


if __name__ == "__main__":
    main()
