"""Export a detector to LiteRT (FP32 or INT8) and copy it with its class names into the Android app.

python scripts/export_android.py yolo26n.pt               # ready-made COCO model for testing
python scripts/export_android.py runs/main/weights/best.pt --imgsz 512
python scripts/export_android.py runs/main/weights/best.pt --int8 --skip-install

INT8 is calibrated on random training images; validation and test images are never used for it.
Needs the packages from requirements-export.txt.
"""

import argparse
import random
import shutil
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "android/app/src/main/assets"
DATA = ROOT / "data/military10/balanced.yaml"


def install(model_file, names, assets=ASSETS):
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(model_file, assets / "model.tflite")
    (assets / "labels.txt").write_text("\n".join(names[i] for i in range(len(names))) + "\n")


def calibration_data(data, folder, count, seed=42):
    """Write a dataset file whose images are a random sample of different training images."""
    config = yaml.safe_load(Path(data).read_text())
    root = Path(config["path"])
    images = sorted({line.strip() for line in (root / config["train"]).read_text().splitlines() if line.strip()})
    sample = random.Random(seed).sample(images, min(count, len(images)))
    image_list = Path(folder) / "calibration.txt"
    image_list.write_text("\n".join(str((root / image).resolve()) for image in sample) + "\n")
    target = Path(folder) / "calibration.yaml"
    # Ultralytics calibrates on the "val" entry, so it points to the training sample here
    target.write_text(yaml.safe_dump({"path": str(root), "train": str(image_list), "val": str(image_list),
                                      "names": config["names"]}))
    return target


def export(weights, imgsz, int8, calibration_images):
    """Export the weights and keep every variant under its own name."""
    from ultralytics import YOLO
    model = YOLO(weights)
    options = dict(format="litert", imgsz=imgsz)
    with tempfile.TemporaryDirectory() as folder:
        if int8:
            options |= dict(quantize=8, data=str(calibration_data(DATA, folder, calibration_images)))
        exported = Path(model.export(**options))
    variant = exported.with_name(f"{Path(weights).stem}_{imgsz}_{'int8' if int8 else 'fp32'}.tflite")
    exported.replace(variant)
    return variant, model.names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("weights")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--int8", action="store_true")
    ap.add_argument("--calibration-images", type=int, default=300)
    ap.add_argument("--skip-install", action="store_true", help="only export, do not change the app")
    args = ap.parse_args()
    variant, names = export(args.weights, args.imgsz, args.int8, args.calibration_images)
    print(f"Exported {variant} ({variant.stat().st_size / 1e6:.1f} MB)")
    if not args.skip_install:
        install(variant, names)
        print(f"Model and labels copied to {ASSETS}")


if __name__ == "__main__":
    main()
