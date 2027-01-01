from itertools import product

import pytest

from apriori_window.python.lagged.common import CooccurrenceParameters, RangeParameters
from apriori_window.python.lagged.ordinary_prototype import mine
from apriori_window.python.lagged.range_prototype import mine as pairs
from apriori_window.python.lagged.reference import mine as reference


def test_ordinary_prepass_matches_exhaustive_windows_and_zero_lag_unions():
    for length in range(4):
        for baskets in product(([], [1], [2], [1, 2]), repeat=length):
            for width, threshold in product((0, 1, 2, 4), (1, 2, 3)):
                params = CooccurrenceParameters(width, threshold)
                got = mine(baskets, params)
                assert got == reference(baskets, params), (baskets, params)
                unions = {}
                for row in pairs(baskets, RangeParameters(width, threshold, 0, 0)):
                    key = tuple(sorted(set(row["left"]) | set(row["right"])))
                    value = {"items": list(key), "dense_start_ranges": row["dense_start_ranges"],
                             "intervals": row["intervals"]}
                    if key in unions:
                        assert unions[key] == value
                    unions[key] = value
                assert [unions[key] for key in sorted(unions)] == got


def test_duplicate_items_zero_width_singletons_and_itemset_size_limit():
    baskets = [[2, 1, 1], [], [1, 2, 3]]
    assert mine(baskets, CooccurrenceParameters(0, 2)) == []
    assert len(mine(baskets, CooccurrenceParameters(0, 1))) == 7
    got = mine(baskets, CooccurrenceParameters(0, 1, 1))
    assert [row["items"] for row in got] == [[1], [2], [3]]
    assert got[0]["dense_start_ranges"] == [[0, 0], [2, 2]]


@pytest.mark.parametrize("params", [CooccurrenceParameters(-1, 1), CooccurrenceParameters(2, 0),
                                    CooccurrenceParameters(2, 1, 0), CooccurrenceParameters(2, 1, True)])
def test_invalid_ordinary_parameters(params):
    with pytest.raises(ValueError):
        mine([], params)
