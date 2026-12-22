"""Export a detector to LiteRT (FP32) and copy it with its class names into the Android app.

python scripts/export_android.py yolo26n.pt               # ready-made COCO model for testing
python scripts/export_android.py runs/main/weights/best.pt
"""

import argparse
import shutil
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "android/app/src/main/assets"


def install(model_file, names, assets=ASSETS):
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(model_file, assets / "model.tflite")
    (assets / "labels.txt").write_text("\n".join(names[i] for i in range(len(names))) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("weights")
    ap.add_argument("--imgsz", type=int, default=640)
    args = ap.parse_args()
    from ultralytics import YOLO
    model = YOLO(args.weights)
    install(model.export(format="litert", imgsz=args.imgsz), model.names)
    print(f"Model and labels copied to {ASSETS}")


if __name__ == "__main__":
    main()
