import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import evaluate
from prepare_dataset import NAMES, SOURCE_NAMES


def test_classes_are_matched_by_name():
    assert evaluate.class_ids(dict(enumerate(NAMES))) == list(range(10))
    assert evaluate.class_ids(dict(enumerate(SOURCE_NAMES))) == [0, 1, 2, 3, 4, 6, 7, 8, 10, 11]
    with pytest.raises(SystemExit):
        evaluate.class_ids({0: "cat"})


def test_threshold_is_at_the_f1_peak_and_ignores_a_spike():
    x = np.linspace(0, 1, 1001)
    curve = 1 - np.abs(x - 0.4)
    curve[900] = 1.5
    assert evaluate.best_threshold(x, [curve, curve]) == pytest.approx(0.4, abs=0.01)


def test_summary_reads_precision_and_recall_at_the_threshold():
    x = np.linspace(0, 1, 101)
    box = SimpleNamespace(ap_class_index=[2], ap50=[0.8], ap=[0.5], px=x, p_curve=[x], r_curve=[1 - x])
    report = evaluate.summarize(box, {2: "military_tank"}, 0.25)
    assert report["mAP50"] == 0.8 and report["mAP50-95"] == 0.5
    assert report["precision"] == pytest.approx(0.25) and report["recall"] == pytest.approx(0.75)


def test_pr_rows_have_one_column_per_class():
    x = np.linspace(0, 1, 1000)
    box = SimpleNamespace(ap_class_index=[2], px=x, prec_values=[1 - x])
    rows = evaluate.pr_rows(box, {2: "military_tank"})
    assert rows[0] == ["recall", "military_tank"] and len(rows) == 102
    assert rows[26] == ["0.2500", "0.7500"]


def test_packed_results_can_be_split_by_image():
    stats = {"tp": [np.ones((2, 10)), np.zeros((0, 10))], "conf": [np.array([0.9, 0.4]), np.array([])],
             "pred_cls": [np.array([1, 2]), np.array([])], "target_cls": [np.array([1]), np.array([2, 2])]}
    packed = evaluate.pack_images(stats, ["a.jpg", "b.jpg"])
    assert packed["prediction_offsets"].tolist() == [0, 2, 2]
    assert packed["object_offsets"].tolist() == [0, 1, 3]
    with pytest.raises(SystemExit):
        evaluate.pack_images(stats, ["a.jpg"])


@pytest.mark.parametrize("extra", [["--split", "test"], ["--split", "test", "--final"], ["--split", "warship"]])
def test_locked_splits_need_final_flag_and_val_threshold(monkeypatch, tmp_path, extra):
    monkeypatch.setattr(sys, "argv", ["evaluate.py", "demo", "--output", str(tmp_path), *extra])
    with pytest.raises(SystemExit):
        evaluate.main()


def test_test_split_is_evaluated_only_once(monkeypatch, tmp_path):
    for split in ("val", "test"):
        (tmp_path / f"demo_{split}.json").write_text('{"threshold": 0.3}')
    monkeypatch.setattr(sys, "argv", ["evaluate.py", "demo", "--output", str(tmp_path), "--split", "test", "--final"])
    with pytest.raises(SystemExit):
        evaluate.main()
