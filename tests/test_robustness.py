import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from robustness import disturb, shrink

IMAGE = np.random.default_rng(1).integers(0, 256, (40, 60, 3), dtype=np.uint8)


def test_dark_and_fog_have_the_expected_strength():
    assert np.allclose(disturb(IMAGE, "dark", 0.5), IMAGE * 0.5, atol=1)
    assert np.allclose(disturb(IMAGE, "fog", 0.7), IMAGE * 0.3 + 235 * 0.7, atol=1)


def test_blur_is_horizontal_and_noise_is_repeatable():
    rows = np.zeros((20, 20, 3), np.uint8)
    rows[10] = 200
    assert np.array_equal(disturb(rows, "blur", 7), rows)
    assert np.array_equal(disturb(IMAGE, "noise", 30, seed=5), disturb(IMAGE, "noise", 30, seed=5))
    assert not np.array_equal(disturb(IMAGE, "noise", 30, seed=5), IMAGE)


def test_clean_image_is_unchanged_and_large_image_is_reduced():
    assert np.array_equal(disturb(IMAGE, "clean", 0), IMAGE)
    assert shrink(np.zeros((1000, 2000, 3), np.uint8)).shape == (320, 640, 3)
    assert shrink(IMAGE).shape == IMAGE.shape
