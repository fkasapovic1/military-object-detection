import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from review_pairs import sample_pairs, wilson


def test_sample_is_repeatable_and_uses_only_near_copies():
    changes = [{"image": f"{i:03d}", "related": f"val/{i:03d}",
                "reason": "near_copy_of_val_or_test" if i % 2 else "no_valid_label"} for i in range(100)]
    first = sample_pairs(changes, 10, seed=7)
    assert first == sample_pairs(changes, 10, seed=7) and len(first) == 10
    assert all(int(image) % 2 for image, _ in first)


def test_wilson_interval_matches_known_values():
    assert wilson(0, 100) == pytest.approx((0, 0.0370), abs=1e-4)
    assert wilson(5, 100) == pytest.approx((0.0215, 0.1118), abs=1e-4)
