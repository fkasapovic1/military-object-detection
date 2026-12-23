import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from analyze_errors import find_errors, sample_errors, size_name


def box(left, name="military_tank", width=0.2):
    return {"class": name, "score": 0.8, "box": [left, 0.1, left + width, 0.5]}


def kinds(objects, predictions):
    correct, errors = find_errors(objects, predictions)
    return correct, [kind for kind, _, _ in errors]


def test_every_kind_of_error():
    assert kinds([box(0.1)], [box(0.1)]) == (1, [])
    assert kinds([box(0.1, "military_vehicle")], [box(0.1)]) == (0, ["class"])
    assert kinds([box(0.1)], [box(0.2)]) == (0, ["location"])
    assert kinds([box(0.1)], []) == (0, ["missed"])
    assert kinds([], [box(0.1)]) == (0, ["background"])
    assert kinds([box(0.1)], [box(0.1), box(0.1, "military_vehicle")]) == (1, ["duplicate"])


def test_right_class_is_matched_before_a_better_placed_wrong_class():
    objects = [box(0.1)]
    correct, errors = find_errors(objects, [box(0.1, "military_vehicle"), box(0.12)])
    assert correct == 1 and [e[0] for e in errors] == ["duplicate"]


def test_size_is_measured_at_the_model_input():
    assert size_name([0, 0, 0.1, 0.1], 640, 640) == "medium"
    assert size_name([0, 0, 0.04, 0.04], 6400, 6400) == "small"
    assert size_name([0, 0, 0.5, 0.5], 320, 320) == "large"


def test_sample_skips_warships_and_repeated_images():
    rows = [{"image": f"{i // 2}", "type": "background", "predicted_class": "soldier"} for i in range(60)]
    rows.append({"image": "ship", "type": "background", "predicted_class": "military_warship"})
    images = [r["image"] for r in sample_errors(rows)]
    assert len(images) == len(set(images)) == 15
    assert "ship" not in images
