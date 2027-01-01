from itertools import product

import pytest

from apriori_window.python.lagged.common import RangeParameters
from apriori_window.python.lagged.comparators import localize_candidates
from apriori_window.python.lagged.reference import mine


@pytest.mark.parametrize('lo,hi', [(0,0),(0,3),(1,3),(2,4)])
def test_external_superset_is_localized_with_original_window_semantics(lo, hi):
    data = [[0,0], [0], [], [0,1], [1], []]
    p = RangeParameters(3, 2, lo, hi)
    candidates = list(product([(0,), (1,), (0,1)], repeat=2))
    assert localize_candidates(data, p, candidates + candidates) == mine(data, p)


def test_localization_never_repairs_missing_external_candidates():
    assert localize_candidates([[0],[1]], RangeParameters(1,1,1,1), []) == []


def test_empty_candidate_side_is_rejected():
    with pytest.raises(ValueError):
        localize_candidates([[0]], RangeParameters(1,1,0,1), [((),(0,))])
