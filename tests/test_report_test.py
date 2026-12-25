import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from report_test import matrix_shares


def test_shares_are_per_true_class():
    predicted_by_true = [[8, 1, 0], [0, 3, 0], [2, 0, 0]]  # the third true class has no objects
    shares = matrix_shares(predicted_by_true)
    assert np.allclose(shares[0], [0.8, 0, 0.2])
    assert np.allclose(shares[1], [0.25, 0.75, 0])
    assert not shares[2].any()
