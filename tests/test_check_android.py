import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from check_android import choose_images, match


def box(left, score=0.8, name="soldier"):
    return {"class": name, "score": score, "box": [left, 0.1, left + 0.2, 0.5]}


def test_every_class_is_among_the_chosen_images():
    labels = {f"{i:02}": [i % 4] for i in range(40)} | {"empty": []}
    chosen = choose_images(labels)
    assert len(chosen) == len(set(chosen)) == 10
    assert {labels[name][0] for name in chosen} == {0, 1, 2, 3}
    assert chosen == choose_images(labels)


def test_same_boxes_are_paired():
    pairs, missing, extra = match([box(0.1), box(0.6)], [box(0.6), box(0.11, 0.75)])
    assert (len(pairs), missing, extra) == (2, 0, 0)


def test_other_class_is_a_difference():
    assert match([box(0.1)], [box(0.1, name="weapon")]) == ([], 1, 1)


def test_score_just_under_the_limit_still_pairs():
    pairs, missing, extra = match([box(0.1, 0.26)], [box(0.1, 0.24)])
    assert (len(pairs), missing, extra) == (1, 0, 0)
    assert match([box(0.1, 0.12)], []) == ([], 0, 0)
