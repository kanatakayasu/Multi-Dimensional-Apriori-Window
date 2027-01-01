"""Meaningful checks of common encoding, independent GT, and count-floor semantics."""
from fractions import Fraction

import numpy as np
import pytest

from apriori_window.python.lagged.common import RangeParameters
from experiments.iccde.f1_grid import direct_ground_truth, pattern_set
from experiments.iccde.glsp_common_f1 import (
    atomic_encode, count_floor, decode_evidence, direct_atomic_ground_truth,
    verify_integer_selection,
)
from experiments.iccde.local_paper_methods import glsp_procedure_evidence, select_procedure


def test_common_encoding_is_lossless_and_keeps_empty_times():
    original = [[2, 1, 2], [], [1], [1, 2], [3]]
    data, book = atomic_encode(original)
    assert len(data) == len(original)
    assert all(len(b) <= 1 for b in data)
    assert [book[str(b[0])] if b else [] for b in data] == [[1, 2], [], [1], [1, 2], [3]]
    assert data[0] == data[3] and data[0] != data[2]


def test_atomic_oracle_equals_full_cartesian_ground_truth():
    rng = np.random.default_rng(43131)
    for _ in range(12):
        data = [[int(x)] if x else [] for x in rng.integers(0, 4, size=9)]
        for bounds in [(1, 1), (1, 3)]:
            params = RangeParameters(3, 2, *bounds)
            assert direct_atomic_ground_truth(data, params) == direct_ground_truth(data, params)
    with pytest.raises(ValueError, match='at most one'):
        direct_atomic_ground_truth([[1, 2]], RangeParameters(3, 1, 1, 1))


def test_renaming_does_not_change_any_glsp_evidence():
    data, book = atomic_encode([[1, 2], [], [3, 4], [1, 2], [3], [3, 4]])
    original = [book[str(b[0])] if b else [] for b in data]
    for mode in ['pairs-strict', 'tail-strict']:
        encoded = glsp_procedure_evidence(data, 3, count_mode=mode)
        native = glsp_procedure_evidence(original, 3, count_mode=mode)
        assert decode_evidence(encoded, book) == native


def test_nine_partial_patterns_become_one_common_atomic_pattern():
    original = [[1, 2], [3, 4], [], [], [1, 2], [3, 4], [], []]
    params = RangeParameters(5, 2, 1, 1)
    assert len(direct_ground_truth(original, params)) == 9
    data, book = atomic_encode(original)
    gt = direct_atomic_ground_truth(data, params)
    assert len(gt) == 1
    evidence = glsp_procedure_evidence(data, 1, count_mode='tail-strict')
    assert select_procedure(evidence, '1/8', '1/2') == pattern_set(gt)


def test_floor_removes_single_occurrence_but_is_not_proposed_window_filter():
    params = RangeParameters(3, 2, 1, 1)
    data = [[1], [2], [], [], [], [], [], [], [1], [2]]
    evidence = glsp_procedure_evidence(data, 1, count_mode='tail-strict')
    assert direct_atomic_ground_truth(data, params) == []
    # Two sparse occurrences in a long candidate interval still pass the
    # added count floor. It is not GT filtering or the proposed density test.
    filtered = count_floor(evidence, 2)
    assert select_procedure(filtered, '1/8', '1/2') == {((1,), (2,))}
    single = glsp_procedure_evidence([[1], [2]], 1, count_mode='tail-strict')
    assert count_floor(single, 2) == []
    assert count_floor(single, 1) == single
    with pytest.raises(ValueError):
        count_floor(single, 0)


def test_count_interpretations_are_not_replaced_with_head_counting():
    data = [[1], [1], [2]]
    pairs = glsp_procedure_evidence(data, 2, count_mode='pairs-strict')
    tails = glsp_procedure_evidence(data, 2, count_mode='tail-strict')
    assert select_procedure(count_floor(pairs, 2), '1/4', '1/4') == {((1,), (2,))}
    assert select_procedure(count_floor(tails, 2), '1/4', '1/4') == set()
    for rows in [pairs, tails]:
        for minimum in [1, 2, 6]:
            for threshold in ['1/8', '1/2', '1']:
                assert verify_integer_selection(rows, minimum, threshold, threshold) == select_procedure(
                    count_floor(rows, minimum), Fraction(threshold), Fraction(threshold))
