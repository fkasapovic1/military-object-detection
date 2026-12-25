import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from bootstrap_test import interval, rows_of, score


def test_rows_follow_the_chosen_images():
    offsets = np.array([0, 2, 2, 5])
    assert rows_of(offsets, [2, 0, 0]).tolist() == [2, 3, 4, 0, 1, 0, 1]
    assert rows_of(offsets, [1]).tolist() == []


def test_score_depends_on_the_chosen_images():
    result = {"names": np.array(["tank"]), "prediction_offsets": np.array([0, 1, 2]),
              "object_offsets": np.array([0, 1, 2]), "tp": np.array([[True] * 10, [False] * 10]),
              "conf": np.array([0.5, 0.9]), "pred_cls": np.zeros(2), "target_cls": np.zeros(2)}
    assert score(result, [0])["mAP50-95"] > 0.99
    assert score(result, [0, 1])["tank"] < 0.6


def test_interval_covers_the_middle_95_percent():
    assert interval(np.arange(1001) / 1000) == [0.025, 0.975]
