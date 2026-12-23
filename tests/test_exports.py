import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from compare_exports import number, table
from export_android import calibration_data


def dataset(folder):
    (folder / "train.txt").write_text("".join(f"train/images/{i % 20}.jpg\n" for i in range(30)))
    config = {"path": str(folder), "train": "train.txt", "val": "val/images", "test": "test/images", "names": {0: "a"}}
    (folder / "data.yaml").write_text(yaml.safe_dump(config))
    return folder / "data.yaml"


def test_calibration_uses_only_different_training_images(tmp_path):
    config = yaml.safe_load(calibration_data(dataset(tmp_path), tmp_path, 12).read_text())
    images = Path(config["val"]).read_text().split()
    assert len(images) == len(set(images)) == 12
    assert all("/train/images/" in image for image in images)
    assert "test" not in config


def test_calibration_sample_is_repeatable(tmp_path):
    data = dataset(tmp_path)
    first = Path(yaml.safe_load(calibration_data(data, tmp_path, 5).read_text())["val"]).read_text()
    second = Path(yaml.safe_load(calibration_data(data, tmp_path, 5).read_text())["val"]).read_text()
    assert first == second


def test_loss_is_relative_to_pytorch_with_the_same_input():
    def report(size, variant, value):
        return {"imgsz": size, "variant": variant, "file_mb": 10, "mAP50-95": value, "mAP50": 0.7,
                "precision": 0.8, "recall": 0.6}
    rows = table([report(416, "int8", 0.45), report(416, "pytorch", 0.46), report(640, "pytorch", 0.50)]).splitlines()
    assert rows[2].startswith("| 640 | PyTorch")
    assert rows[4].endswith("| −1,0 |")


def test_zero_loss_has_no_sign():
    assert number(0.00001, sign=True) == number(-0.00001, sign=True) == "0,0"
