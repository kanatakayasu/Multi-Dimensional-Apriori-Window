from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation import candidate_starts, covered_cells, scores, window_bins
from evaluation import select_best_reconstruction
from evaluation import block_reconstruction


def test_intersection_uses_starts_and_keeps_singletons():
    assert candidate_starts([[(0, 4)], [(2, 6)]], 4) == set()
    assert candidate_starts([[(0, 4)], [(0, 5)]], 4) == {0}
    assert candidate_starts([[(0, 4), (2, 6)], [(1, 5)]], 4) == set()


def test_windows_and_unclipped_coverage():
    assert window_bins([2, 0]) == (3, 1)
    assert covered_cells({((1,), (2,)): [(3, 3)]}, [2, 1]) == {
        (1,): {(t, x) for t in [3, 4, 5] for x in [2, 3]}}
    with pytest.raises(ValueError):
        window_bins([0])


def test_empty_and_missing_predictions():
    assert scores({}, {}) == dict(precision=1., recall=1., f1=1., mean_jaccard=None, gt_patterns=0)
    assert scores({}, {(1,): {(0,)}})['mean_jaccard'] == 0
    assert scores({(1,): {(0,)}}, {})['f1'] == 0
    assert scores({(1,): {(0,)}}, {(1,): {(0,), (1,)}})['mean_jaccard'] == .5


def test_region_union_does_not_define_component_equality():
    separate = {((1,), ()): [(0, 0), (2, 2)]}
    joined = {((1,), ()): [(0, 2)]}
    assert separate != joined
    assert covered_cells(separate, [2]) == covered_cells(joined, [2])


def test_best_parameters_selected_separately_for_patterns_and_regions():
    truth = {(1,): {(0,), (1,)}, (2,): {(2,), (3,)}}
    trials = [
        dict(parameters={'x': 1}, patterns={(1,), (2,)},
             regions={(1,): {(0,)}, (2,): {(2,)}}),
        dict(parameters={'x': 2}, patterns={(1,), (2,), (3,)}, regions=truth),
    ]
    result = select_best_reconstruction(trials, truth)
    assert result['best_pattern']['parameters'] == {'x': 1}
    assert result['best_region']['parameters'] == {'x': 2}
    assert len(result['trials']) == 2


def test_conditional_regions_have_no_pattern_f1_and_empty_gt_is_na():
    trials = [dict(parameters={'x': 1}, regions={(1,): {(0,)}})]
    result = select_best_reconstruction(trials, {(1,): {(0,)}})
    assert result['best_pattern'] is None
    assert result['best_region']['score']['mean_jaccard'] == 1
    assert select_best_reconstruction(trials, {})['best_region'] is None


def test_parameter_ties_keep_declared_order_without_rounding():
    truth = {(1,): {(0,)}}
    trials = [dict(parameters={'x': 2}, patterns={(1,)}),
              dict(parameters={'x': 1}, patterns={(1,)})]
    assert select_best_reconstruction(trials, truth)['best_pattern']['parameters'] == {'x': 2}


def test_native_blocks_include_long_patterns_and_union_cells_without_gt():
    blocks = [dict(c_set={1, 2, 3, 4}, spatial_sets=[{0, 1}, {2}]),
              dict(c_set={1}, spatial_sets=[{3}, {2}])]
    result = block_reconstruction(blocks, 2)
    assert len(result['patterns']) == 15
    assert result['regions'][(1, 2, 3, 4)] == {(0, 2), (1, 2)}
    assert result['regions'][(1,)] == {(0, 2), (1, 2), (3, 2)}
