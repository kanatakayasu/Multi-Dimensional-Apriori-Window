"""Contract regression checks for the antecedent-only observation window."""
from itertools import product
import random

import pytest

from apriori_window.python.lagged.common import RangeParameters, consecutive_ranges
from apriori_window.python.lagged.range_prototype import _stride_ranges, mine
from apriori_window.python.lagged.reference import mine as reference


@pytest.mark.parametrize("width,threshold,expected", [
    (0, 1, [[0, 1]]), (1, 2, [[0, 0]]), (2, 2, [[0, 0]]),
])
def test_lag_longer_than_window_and_shared_future_consequent(width, threshold, expected):
    data = [[1, 1], [1], [], [], [2], [2]]
    params = RangeParameters(width, threshold, 3, 5)
    rows = mine(data, params)
    assert rows == reference(data, params)
    row = next(r for r in rows if r["left"] == [1] and r["right"] == [2])
    assert row["dense_start_ranges"] == expected


def test_missing_unobserved_future_does_not_count():
    assert mine([[], [], [1]], RangeParameters(2, 1, 1, 10)) == []


def test_stride_matches_direct_counts_on_fragmented_candidate_ranges():
    rng = random.Random(20261201)
    for _ in range(300):
        n = rng.randrange(1, 50)
        times = [t for t in range(n) if rng.random() < .4]
        allowed_starts = [s for s in range(n) if rng.random() < .6]
        allowed = consecutive_ranges(allowed_starts)
        for width, threshold in product((0, 1, 8, 2 * n), (1, 2, 5)):
            params = RangeParameters(width, threshold, 0, 0)
            expected = consecutive_ranges([
                s for s in allowed_starts if sum(s <= t <= s + width for t in times) >= threshold
            ])
            assert _stride_ranges(times, params, allowed) == [tuple(r) for r in expected]


def test_stride_actually_skips_dense_and_sparse_starts(monkeypatch):
    from apriori_window.python.lagged import range_prototype
    original = range_prototype.bisect_left
    evaluated = []

    def capture(times, start):
        evaluated.append(start)
        return original(times, start)

    monkeypatch.setattr(range_prototype, "bisect_left", capture)
    times = [100, 101, 102, 103, 104]
    result = _stride_ranges(times, RangeParameters(100, 3, 0, 0), [(0, 104)])
    assert result == [(2, 102)]
    assert 1 not in evaluated  # Insufficient entries until start 2.
    assert 50 not in evaluated  # Density is guaranteed across this start.
    assert len(evaluated) < 10
