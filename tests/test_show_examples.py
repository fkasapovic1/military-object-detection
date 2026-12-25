import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from show_examples import crop_window, judge, overlap, read_objects


def test_overlap():
    assert overlap((0, 0, 2, 2), (1, 0, 3, 2)) == pytest.approx(1 / 3)
    assert overlap((0, 0, 1, 1), (2, 2, 3, 3)) == 0


def test_labels_become_pixels():
    assert read_objects("4 0.5 0.5 0.2 0.4\n", 100, 50) == [(4, pytest.approx((40, 15, 60, 35)))]


def test_wrong_class_is_not_missed():
    objects = [(1, (0, 0, 10, 10)), (2, (50, 50, 60, 60))]
    correct, missed = judge([(3, (0, 0, 10, 10))], objects)
    assert correct == [False]
    assert missed == [objects[1]]


def test_crop_is_centred():
    assert crop_window(300, 300) == (0, 50, 300, 250)
    assert crop_window(400, 200) == (50, 0, 350, 200)
