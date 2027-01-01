from itertools import product
import random

import pytest

from apriori_window.python.lagged.common import Parameters, read_baskets
from apriori_window.python.lagged.prototype import mine
from apriori_window.python.lagged.reference import mine as reference


def test_two_baskets_grow_on_each_side():
    got = mine([[1, 3], [2], [1, 3], [2]], Parameters(3, 2))
    assert got == [
        {"left": left, "right": [2], "lag": 1,
         "dense_start_ranges": [[0, 0]], "intervals": [[0, 3]]}
        for left in ([1], [1, 3], [3])
    ]


def test_only_antecedent_must_be_inside_window():
    assert mine([[1], [2]], Parameters(0, 1)) == [
        {"left": [1], "right": [2], "lag": 1,
         "dense_start_ranges": [[0, 0]], "intervals": [[0, 0]]}
    ]
    assert mine([[1], [2]], Parameters(1, 1)) == [
        {"left": [1], "right": [2], "lag": 1,
         "dense_start_ranges": [[0, 0]], "intervals": [[0, 1]]}
    ]


def test_covered_overlap_does_not_merge_separate_dense_start_components():
    assert mine([[1], [2], [], [], [1], [2]], Parameters(2, 1)) == [
        {"left": [1], "right": [2], "lag": 1,
         "dense_start_ranges": [[0, 0], [2, 4]], "intervals": [[0, 2], [2, 6]]}
    ]


def test_empty_positions_and_unclipped_tail():
    assert mine([[], [], [1], [2]], Parameters(5, 1)) == [
        {"left": [1], "right": [2], "lag": 1,
         "dense_start_ranges": [[0, 2]], "intervals": [[0, 7]]}
    ]


def test_item_duplicates_are_not_event_multiplicity():
    assert mine([[1, 1], [2, 2]], Parameters(1, 2)) == []
    assert mine([[1, 1], [2, 2]], Parameters(1, 1)) == mine([[1], [2]], Parameters(1, 1))


def test_same_item_on_both_sides_and_fixed_lag():
    assert mine([[7], [], [7]], Parameters(2, 1, lag=2)) == [
        {"left": [7], "right": [7], "lag": 2,
         "dense_start_ranges": [[0, 0]], "intervals": [[0, 2]]}
    ]
    assert mine([[7], [], [7]], Parameters(2, 1, lag=1)) == []


def test_pairwise_presence_does_not_imply_joint_left_basket():
    got = mine([[1], [2], [3], [2]], Parameters(3, 1))
    assert any(row["left"] == [1] and row["right"] == [2] for row in got)
    assert any(row["left"] == [3] and row["right"] == [2] for row in got)
    assert not any(row["left"] == [1, 3] for row in got)


def test_direction_is_not_an_unordered_pair():
    assert {(tuple(row["left"]), tuple(row["right"]))
            for row in mine([[1], [2]], Parameters(1, 1))} == {((1,), (2,))}


def test_full_item_id_range_is_safe():
    baskets = [[-(1 << 63)], [(1 << 63) - 1]]
    assert mine(baskets, Parameters(1, 1)) == reference(baskets, Parameters(1, 1))


def test_no_implicit_pattern_length_cap():
    baskets = [[1, 2, 3], [4, 5]]
    got = mine(baskets, Parameters(1, 1))
    assert len(got) == 21
    assert any(len(row["left"]) + len(row["right"]) == 5 for row in got)
    assert len(mine(baskets, Parameters(1, 1, max_length=2))) == 6


@pytest.mark.parametrize("params", [
    Parameters(-1, 1), Parameters(1, 0), Parameters(1, 1, True),
    Parameters(1, 1, -1), Parameters(1, 1, max_length=1),
    Parameters(True, 1), Parameters(1, True), Parameters(1 << 63, 1),
])
def test_invalid_parameters(params):
    with pytest.raises(ValueError):
        mine([], params)


@pytest.mark.parametrize("item", [True, "1", 1.5, 1 << 63, -(1 << 63) - 1])
def test_invalid_item_ids(item):
    with pytest.raises(ValueError):
        mine([[item]], Parameters(1, 1))


def test_coordinate_overflow_rejected():
    with pytest.raises(ValueError, match="coordinates"):
        mine([[1], [2]], Parameters((1 << 63) - 1, 1))


def test_text_reader_preserves_empty_lines(tmp_path):
    path = tmp_path / "baskets.txt"
    path.write_text("\n1 1\n\n2\n\n")
    assert read_baskets(path) == [[], [1, 1], [], [2], []]


def test_exhaustive_short_streams_match_original_window_oracle():
    alphabet = ([], [1], [2], [1, 2])
    for length in range(4):
        for baskets in product(alphabet, repeat=length):
            for lag, span, threshold in product((0, 1, 2, 3), (0, 1, 2, 4), (1, 2, 3)):
                params = Parameters(span, threshold, lag)
                assert mine(baskets, params) == reference(baskets, params), (baskets, params)


def test_seeded_streams_match_original_window_oracle():
    rng = random.Random(2711)
    for _ in range(100):
        baskets = [[item for item in (-7, 3, 11) if rng.random() < 0.45]
                   for _ in range(rng.randrange(1, 13))]
        params = Parameters(rng.randrange(10), rng.randrange(1, 5), rng.randrange(1, 5),
                            rng.choice((None, 2, 3, 4)))
        assert mine(baskets, params) == reference(baskets, params), (baskets, params)
