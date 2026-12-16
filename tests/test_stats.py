"""Statistics helpers against hand-checked values. Run: python tests/test_stats.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from survey.common import cramers_v, fisher, kappa, wilson  # noqa: E402


def test_wilson():
    lo, hi = wilson(9, 48)
    assert round(lo, 3) == 0.102 and round(hi, 3) == 0.319   # paper: 95% CI 10-32%
    assert wilson(0, 0) == (0.0, 0.0)


def test_fisher():
    assert abs(fisher(1, 9, 11, 3) - 0.00276) < 1e-4      # Fisher (1935) style 2x2 table
    assert abs(fisher(5, 0, 0, 5) - 0.00794) < 1e-4
    assert fisher(3, 3, 3, 3) == 1.0


def test_kappa():
    po, k = kappa([(1, 1), (1, 1), (0, 0), (0, 1)])
    assert po == 0.75 and abs(k - 0.5) < 1e-9
    assert kappa([(1, 1), (0, 0)])[1] == 1.0


def test_cramers_v():
    assert abs(cramers_v([('a', 'x')] * 5 + [('b', 'y')] * 5) - 1.0) < 1e-9


if __name__ == '__main__':
    for name, f in list(globals().items()):
        if name.startswith('test_'):
            f()
    print('test_stats: all passed')
