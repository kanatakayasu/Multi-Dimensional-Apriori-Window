from itertools import product
import random

import pytest

from apriori_window.python.lagged.common import I64_MAX, Parameters, RangeParameters
from apriori_window.python.lagged.prototype import mine as fixed
from apriori_window.python.lagged.range_prototype import mine
from apriori_window.python.lagged.reference import mine as reference


def pattern(rows, left, right):
    return next(row for row in rows if row["left"] == left and row["right"] == right)


def test_occurrences_at_different_lags_combine_into_one_pattern():
    baskets = [[1], [], [2], [1], [], [], [2]]
    params = RangeParameters(6, 2, 1, 3)
    assert mine(baskets, params) == [{
        "left": [1], "right": [2], "min_lag": 1, "max_lag": 3,
        "dense_start_ranges": [[0, 0]], "intervals": [[0, 6]],
    }]
    assert not any(row["left"] == [1] and row["right"] == [2]
                   for lag in (1, 2, 3) for row in fixed(baskets, Parameters(6, 2, lag)))


def test_multiple_completions_do_not_multiply_one_start():
    assert mine([[1], [2], [2]], RangeParameters(2, 2, 1, 2)) == []


def test_multiple_starts_can_share_a_single_completion():
    assert mine([[1], [1], [1], [2]], RangeParameters(3, 3, 1, 3)) == [{
        "left": [1], "right": [2], "min_lag": 1, "max_lag": 3,
        "dense_start_ranges": [[0, 0]], "intervals": [[0, 3]],
    }]


def test_antecedent_controls_window_boundaries_even_with_outside_consequent():
    baskets = [[], [], [], [], [1], [], [2], [], [2]]
    got = pattern(mine(baskets, RangeParameters(5, 1, 1, 5)), [1], [2])
    assert got["dense_start_ranges"] == [[0, 4]]
    assert got["intervals"] == [[0, 9]]


def test_minimum_lag_is_inclusive_and_earlier_consequents_are_ignored():
    baskets = [[1], [2], [], [2]]
    assert pattern(mine(baskets, RangeParameters(3, 1, 2, 3)), [1], [2])[
        "dense_start_ranges"] == [[0, 0]]
    assert not any(row["left"] == [1] and row["right"] == [2]
                   for row in mine(baskets, RangeParameters(3, 1, 2, 2)))


def test_large_maximum_lag_does_not_discard_short_occurrences_or_overflow():
    baskets = [[-(1 << 63)], [I64_MAX]]
    params = RangeParameters(1, 1, 1, I64_MAX)
    assert mine(baskets, params) == reference(baskets, params)
    assert len(mine(baskets, params)) == 1
    assert mine(baskets, RangeParameters(I64_MAX - 2, 1, 1, I64_MAX)) == reference(
        baskets, RangeParameters(I64_MAX - 2, 1, 1, I64_MAX))


def test_consequent_items_at_different_times_cannot_be_unioned():
    got = mine([[1], [2], [3]], RangeParameters(2, 1, 1, 2))
    assert pattern(got, [1], [2])
    assert pattern(got, [1], [3])
    assert not any(row["right"] == [2, 3] for row in got)


def test_later_simultaneous_consequent_survives_different_parent_earliest_ends():
    baskets = [[1], [2], [3], [2, 3]]
    got = pattern(mine(baskets, RangeParameters(3, 1, 1, 3)), [1], [2, 3])
    assert got["dense_start_ranges"] == [[0, 0]]


def test_left_items_must_also_be_simultaneous():
    got = mine([[1], [3], [2]], RangeParameters(2, 1, 1, 2))
    assert pattern(got, [1], [2])
    assert pattern(got, [3], [2])
    assert not any(row["left"] == [1, 3] for row in got)


def test_self_transitions_duplicates_and_direction():
    baskets = [[7, 7], [], [7], [7]]
    params = RangeParameters(3, 2, 1, 3)
    assert mine(baskets, params) == reference(baskets, params)
    assert pattern(mine(baskets, params), [7], [7])
    assert mine([[1, 2]], RangeParameters(4, 1, 1, 3)) == []
    assert {(tuple(r["left"]), tuple(r["right"]))
            for r in mine([[1], [], [2]], RangeParameters(2, 1, 1, 2))} == {((1,), (2,))}


def test_dense_start_gaps_are_preserved_despite_overlapping_coverage():
    got = pattern(mine([[1], [2], [], [], [1], [2]], RangeParameters(2, 1, 1, 2)), [1], [2])
    assert got["dense_start_ranges"] == [[0, 0], [2, 4]]
    assert got["intervals"] == [[0, 2], [2, 6]]


def test_no_implicit_size_limit_and_explicit_limit_is_respected():
    baskets = [[1, 2, 3], [4, 5]]
    assert len(mine(baskets, RangeParameters(1, 1, 1, 5))) == 21
    assert len(mine(baskets, RangeParameters(1, 1, 1, 5, max_length=2))) == 6


@pytest.mark.parametrize("params", [
    RangeParameters(-1, 1, 1, 2), RangeParameters(2, 0, 1, 2),
    RangeParameters(2, 1, False, 2), RangeParameters(2, 1, -1, 2),
    RangeParameters(2, 1, 3, 2), RangeParameters(2, 1, 1, True),
    RangeParameters(2, 1, 1, 1 << 63), RangeParameters(2, 1, 1, 2, max_length=1),
])
def test_invalid_range_parameters(params):
    with pytest.raises(ValueError):
        mine([], params)


def test_coordinate_overflow_is_rejected():
    with pytest.raises(ValueError, match="coordinates"):
        mine([[1]], RangeParameters(I64_MAX, 1, 1, 2))


def test_exhaustive_short_streams_match_direct_window_oracle():
    alphabet = ([], [1], [2], [1, 2])
    for length in range(4):
        for baskets in product(alphabet, repeat=length):
            for lo, hi in ((0, 0), (0, 2), (1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 5)):
                for width, threshold in product((0, 1, 2, 4), (1, 2, 3)):
                    params = RangeParameters(width, threshold, lo, hi)
                    got = mine(baskets, params)
                    assert got == reference(baskets, params), (baskets, params)
                    if lo == hi:
                        comparable = [{**{k: v for k, v in row.items() if k not in ("min_lag", "max_lag")},
                                       "lag": lo} for row in got]
                        assert comparable == fixed(baskets, Parameters(width, threshold, lo))


def test_seeded_streams_match_direct_oracle_including_larger_itemsets():
    rng = random.Random(2026112801)
    for _ in range(140):
        baskets = [[item for item in (-7, 2, 5, 13) if rng.random() < 0.5]
                   for _ in range(rng.randrange(0, 14))]
        lo = rng.randrange(0, 5)
        params = RangeParameters(rng.randrange(0, 12), rng.randrange(1, 5), lo,
                                 rng.randrange(lo, 8), rng.choice((None, 2, 3, 4, 5)))
        assert mine(baskets, params) == reference(baskets, params), (baskets, params)


def test_no_lag_evaluation_for_globally_frequent_but_never_dense_left(monkeypatch):
    from apriori_window.python.lagged import range_prototype

    def unexpected_evaluation(*args):
        pytest.fail("ordinary prepass should reject every left before lag matching")

    monkeypatch.setattr(range_prototype, "_dense_ranges", unexpected_evaluation)
    assert mine([[1], [2], [], [], [], [1], [2]], RangeParameters(2, 2, 1, 2)) == []


def test_full_left_dense_intervals_restrict_lag_evaluation(monkeypatch):
    from apriori_window.python.lagged import range_prototype
    from apriori_window.python.lagged.ordinary_prototype import dense_itemsets

    baskets = [[1, 2], [1], [2], [3], [], [], [1, 2], [1, 2], [3]]
    params = RangeParameters(4, 2, 1, 4)
    ordinary = dense_itemsets(baskets, 4, 2)
    assert ordinary[(1, 2)] == [(3, 6)]
    evaluations = []
    original = range_prototype._dense_ranges

    def capture(left, right, params, allowed):
        if left == [0, 6, 7] and right == [3, 8]:
            evaluations.append(allowed)
        return original(left, right, params, allowed)

    monkeypatch.setattr(range_prototype, "_dense_ranges", capture)
    got = mine(baskets, params)
    assert evaluations == [[(3, 6)]]
    assert pattern(got, [1], [3])["dense_start_ranges"] == [[0, 0], [3, 6]]
    assert pattern(got, [2], [3])["dense_start_ranges"] == [[0, 0], [2, 6]]
    assert pattern(got, [1, 2], [3])["dense_start_ranges"] == [[3, 6]]
    assert got == reference(baskets, params)


def test_mixed_zero_and_positive_lags_count_a_start_once():
    baskets = [[1, 2], [2], [1], [2]]
    params = RangeParameters(3, 2, 0, 2)
    got = mine(baskets, params)
    assert got == reference(baskets, params)
    assert pattern(got, [1], [2])["dense_start_ranges"] == [[0, 0]]
