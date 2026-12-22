import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from prepare_dataset import near_matches, parse_labels, renumber, repeat_factors, same_object_clash


def test_valid_row_is_kept():
    assert parse_labels("2 0.5 0.5 0.2 0.2\n") == ([(2, 0.5, 0.5, 0.2, 0.2)], [])


@pytest.mark.parametrize("line, issue", [
    ("0 tank.33 0.4 0.1 0.4", "unparseable_row_removed"),
    ("12 0.5 0.5 0.2 0.2", "invalid_value_row_removed"),
    ("2 nan 0.5 0.2 0.2", "invalid_value_row_removed"),
    ("2 0.5 0.5 0.2", "wrong_column_count_row_removed"),
    ("2 0.5 0.5 0 0.2", "zero_size_row_removed"),
])
def test_bad_rows_are_removed(line, issue):
    assert parse_labels(line) == ([], [issue])


def test_polygon_becomes_box():
    rows, issues = parse_labels("2 0.2 0.2 0.6 0.2 0.6 0.4 0.2 0.4")
    assert rows[0] == pytest.approx((2, 0.4, 0.3, 0.4, 0.2))
    assert issues == ["polygon_converted_to_box"]


def test_box_is_clipped_and_repeat_removed():
    rows, _ = parse_labels("2 0.0 0.5 0.4 0.2")
    assert rows[0] == pytest.approx((2, 0.1, 0.5, 0.2, 0.2))
    assert parse_labels("2 0.5 0.5 0.2 0.2\n" * 2)[1] == ["repeated_row_removed"]


def test_near_match_needs_similar_hash_and_thumbnail():
    base = ("", np.zeros(32, np.uint8), np.full(1024, 100, np.int16))
    prints = {"a": base, "same": ("", base[1], base[2] + 5), "dark": ("", base[1], base[2] - 50),
              "other": ("", np.full(32, 255, np.uint8), base[2])}
    assert near_matches(["same", "dark", "other"], ["a"], prints, 16, 10) == {"same": "a"}


def test_repeat_factor_uses_rarest_class_and_cap():
    data = {i: {0} for i in range(99)} | {99: {0, 1}}
    factors, _ = repeat_factors(data, threshold=0.04, cap=3)
    assert factors[0] == 1 and factors[99] == pytest.approx(2)
    assert repeat_factors(data, threshold=1, cap=3)[0][99] == 3


def test_renumber_drops_classes_and_keeps_the_rest_of_the_row():
    text = "5 0.1 0.1 0.2 0.2\n6 0.50 0.5 0.2 0.2\n9 0.1 0.1 0.2 0.2\n11 0.5 0.5 0.1 0.1\n0 tank.33 0.4"
    assert renumber(text) == "5 0.50 0.5 0.2 0.2\n9 0.5 0.5 0.1 0.1\n0 tank.33 0.4"


def test_clash_needs_same_place_and_other_class():
    box = (2, 0.5, 0.5, 0.4, 0.4)
    assert same_object_clash([box], [(4, 0.5, 0.5, 0.4, 0.42)])
    assert not same_object_clash([box], [box])
    assert not same_object_clash([box], [(4, 0.1, 0.1, 0.1, 0.1)])
