import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from compare_earlier import link_unseen, seen_images


def test_seen_images_follow_copies_inside_validation():
    changes = [{"reason": "exact_copy_of_val_or_test", "related": "val/a"},
               {"reason": "near_copy_of_val_or_test", "related": "test/x"},
               {"reason": "exact_duplicate_in_train", "related": "train/y"}]
    issues = [{"split": "val", "image": "b", "issue": "exact_copy_of_val/a"},
              {"split": "val", "image": "c", "issue": "exact_copy_of_val/b"},
              {"split": "val", "image": "d", "issue": "empty_label"}]
    assert seen_images(changes, issues) == {"a", "b", "c"}


def test_only_unseen_images_are_linked(tmp_path):
    for kind, ending in (("images", "jpg"), ("labels", "txt")):
        folder = tmp_path / "source/val" / kind
        folder.mkdir(parents=True)
        for name in "ab":
            (folder / f"{name}.{ending}").touch()
    for _ in range(2):  # a second run gives the same folder
        assert link_unseen(tmp_path / "source", tmp_path / "target", {"a"}) == 1
    assert [p.name for p in (tmp_path / "target/val/labels").iterdir()] == ["b.txt"]
