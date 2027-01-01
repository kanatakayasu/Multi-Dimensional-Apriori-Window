"""Independent counting checks for the thesis prefix-sum ground truth."""
from itertools import combinations, product
import random

import numpy as np
import pytest

from apriori_window.python.multidim.exact_reference import exact_blocks
from experiments.thesis.reference import dense_starts_array, exact_truth


def brute_regions(events, spans, threshold):
    """Enumerate every itemset, every start, and every input transaction."""
    if not events:
        return {}
    items = sorted({item for _, basket in events for item in basket})
    bounds = [max(coords[axis] for coords, _ in events) + 1 for axis in range(len(spans))]
    answer = {}
    for size in range(1, len(items) + 1):
        for pattern in combinations(items, size):
            cells = set()
            for start in product(*(range(bound) for bound in bounds)):
                count = sum(
                    set(pattern) <= set(basket)
                    and all(a <= c <= a + width for a, c, width in zip(start, coords, spans))
                    for coords, basket in events
                )
                if count >= threshold:
                    cells.update(product(*(range(a, a + width + 1)
                                           for a, width in zip(start, spans))))
            if cells:
                answer[pattern] = cells
    return answer


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
@pytest.mark.parametrize("threshold", [1, 2, 5])
def test_exact_truth_matches_sparse_reference_and_full_cartesian_brute_force(dimensions, threshold):
    for seed in range(3):
        rng = random.Random(seed)
        shape = [5, 3, 2, 2][:dimensions]
        events = [
            (tuple(rng.randrange(n) for n in shape), tuple(i for i in range(1, 5) if rng.random() < .5))
            for _ in range(11)
        ]
        # Neither item duplication nor coordinate duplication may alter basket identity.
        events.extend([(tuple(0 for _ in shape), (1, 1)), (tuple(0 for _ in shape), (2,))])
        spans = [2, 1, 0, 3][:dimensions]
        blocks, regions = exact_truth(events, spans, threshold)
        assert blocks == exact_blocks(events, spans, threshold)
        assert regions == brute_regions(events, spans, threshold)


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
def test_prefix_sum_counts_every_start_with_duplicates_and_oversized_windows(dimensions):
    shape = [5, 3, 2, 4][:dimensions]
    spans = [2, 0, 6, 1][:dimensions]
    occurrences = [tuple(0 for _ in shape), tuple(n - 1 for n in shape), tuple(n - 1 for n in shape)]
    actual = dense_starts_array(occurrences, spans, shape)
    expected = np.zeros(shape, dtype=np.int64)
    for start in np.ndindex(*shape):
        expected[start] = sum(all(a <= c <= a + w for a, c, w in zip(start, coord, spans))
                              for coord in occurrences)
    np.testing.assert_array_equal(actual, expected)


def test_duplicate_coordinates_remain_distinct_transactions_without_false_cooccurrence():
    events = [((0, 0), (1, 1)), ((0, 0), (2,)), ((0, 0), (1,))]
    assert exact_truth(events, [1, 0], 2) == (
        {((1,), (0,)): [(0, 0)]}, {(1,): {(0, 0), (1, 0)}}
    )


def test_dense_starts_and_covered_cells_keep_right_boundary_and_singleton_starts():
    assert exact_truth([((3,), (1,))], [2], 1) == (
        {((1,), ()): [(1, 3)]}, {(1,): {(1,), (2,), (3,), (4,), (5,)}}
    )
    assert exact_truth([((0,), (1,)), ((2,), (1,))], [2], 2) == (
        {((1,), ()): [(0, 0)]}, {(1,): {(0,), (1,), (2,)}}
    )


def test_empty_and_itemless_inputs_have_empty_truth():
    assert exact_truth([], [2], 1) == ({}, {})
    assert exact_truth([((100,), ())], [2], 1) == ({}, {})


def test_zero_padding_clamps_very_large_span_before_numpy_integer_arithmetic():
    np.testing.assert_array_equal(dense_starts_array([(0,), (2,)], [2**70], [3]), [2, 1, 1])


def test_list_coordinates_have_scalar_grid_indexing():
    events = [([0, 1], (1,)), ([2, 0], (1,))]
    assert exact_truth(events, [1, 0], 1)[1] == brute_regions(events, [1, 0], 1)


@pytest.mark.parametrize("events,spans,threshold", [
    ([], [2], 0), ([], [2], 1.0), ([], [], 1), ([], [0], 1),
    ([((-1,), (1,))], [2], 1), ([((0, -1), ())], [2, 0], 1),
    ([((0, 1), (1,))], [2], 1), ([((1.5,), (1,))], [2], 1),
])
def test_invalid_gt_inputs_are_rejected_even_when_no_pattern_is_supported(events, spans, threshold):
    with pytest.raises(ValueError):
        exact_truth(events, spans, threshold)


@pytest.mark.parametrize("occurrences,spans,shape", [
    ([], [2], []), ([], [2], [0]), ([], [2], [2, 2]),
    ([(-1,)], [2], [3]), ([(3,)], [2], [3]), ([(0, 1)], [2], [3]),
])
def test_invalid_dense_array_dimensions_or_coordinates_raise_value_error(occurrences, spans, shape):
    with pytest.raises(ValueError):
        dense_starts_array(occurrences, spans, shape)
