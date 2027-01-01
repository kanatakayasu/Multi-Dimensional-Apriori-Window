"""Independent output checks for the same-task comparison methods."""
import random

import pytest

from apriori_window.python.lagged.common import RangeParameters
from apriori_window.python.lagged.comparators import _search, mine
from apriori_window.python.lagged.reference import mine as reference


@pytest.mark.parametrize("method", ["window-apriori", "global-localize", "fixed-tag"])
def test_comparators_against_direct_windows(method):
    rng = random.Random(20261130)
    for _ in range(80):
        data = [[i for i in range(3) if rng.random() < .4] for _ in range(rng.randrange(0, 16))]
        lo = rng.randrange(4)
        hi = lo if method == "fixed-tag" else rng.randrange(lo, 6)
        p = RangeParameters(rng.randrange(7), rng.randrange(1, 5), lo, hi)
        assert mine(data, p, method=method) == reference(data, p)


@pytest.mark.parametrize("method", ["window-apriori", "global-localize"])
def test_rare_joint_consequent_and_duplicates(method):
    data = [[1, 1], [1], [1], [2], [3], [2, 3], []]
    p = RangeParameters(5, 3, 1, 5)
    result = mine(data, p, method=method)
    assert result == reference(data, p)
    assert any(r["left"] == [1] and r["right"] == [2, 3] for r in result)


def test_global_search_keeps_nonlocally_dense_parents():
    data = [[1, 2], [3], [], [], [], [1, 2], [3]]
    p = RangeParameters(1, 2, 1, 1)
    ts = lambda key: [t for t, b in enumerate(data) if set(key) <= set(b)]
    # No window reaches support 2, but the global candidate lattice must grow.
    assert ((1, 2), (3,)) in dict(_search(ts, [1, 2, 3], p))
    assert mine(data, p, method="global-localize") == []


def test_fixed_tag_rejects_range_lags():
    with pytest.raises(ValueError, match="single lag"):
        mine([[1], [2]], RangeParameters(2, 1, 1, 2), method="fixed-tag")
