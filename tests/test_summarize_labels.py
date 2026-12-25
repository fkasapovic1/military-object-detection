import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from summarize_labels import summarize


def test_summary_of_two_images():
    report = summarize([[(0, 0.5, 0.5, 0.1, 0.1), (2, 1.0, 0.0, 0.2, 0.2)], [(0, 0.5, 0.5, 0.1, 0.1)]])
    assert report["objects_per_image"] == {1: 1, 2: 1}
    assert report["size_quantiles_10_25_50_75_90"]["camouflage_soldier"][2] == 64
    assert report["images_with_both_classes"][0][:3] == [2, 0, 1]
    assert report["object_centres"][10][10] == 2
    assert report["object_centres"][0][19] == 1  # a centre on the edge stays in the last cell
