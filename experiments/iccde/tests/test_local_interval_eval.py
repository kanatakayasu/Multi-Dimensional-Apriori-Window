from fractions import Fraction
from itertools import product

import pytest

from experiments.iccde.local_interval_eval import (
    coverage, integer_evidence, metrics, period_mask, prepare, select_coverage,
    select_periods, selection_key, ssp_atomic_evidence,
)
from experiments.iccde.local_paper_methods import glsp_procedure_evidence, ssp_procedure_evidence


def test_interval_jaccard_uses_coverage_closed_endpoints_and_clips_only_evaluation():
    rows = [dict(left=[1], right=[2], dense_start_ranges=[[2, 4]], intervals=[[2, 7]])]
    truth = coverage(rows, 10, proposed=True)
    pred = {((1,), (2,)): period_mask(3, 6, 10)}
    assert metrics(pred, truth)['jaccard_exact'] == '2/3'
    assert metrics(pred, truth)['f1_exact'] == '1'
    assert period_mask(2, 99, 5) == 0b11100
    assert rows[0]['intervals'] == [[2, 7]]


def test_missing_patterns_zero_extra_patterns_f1_and_joint_empty_gt_na():
    a, b = ((1,), (2,)), ((2,), (1,))
    truth = {a: 3, b: 12}
    row = metrics({a: 3}, truth)
    assert row['jaccard_exact'] == '1/2'
    assert row['f1_exact'] == '2/3'
    row = metrics({a: 3, b: 12}, {a: 3})
    assert row['jaccard_exact'] == '1'
    assert row['joint_jaccard_exact'] == '1/2'
    assert metrics({}, {})['jaccard'] is None
    assert metrics({}, {})['f1'] == 1


def test_all_periods_retained_and_overlaps_counted_once():
    raw = glsp_procedure_evidence([[1], [2], [], [1], [2]], 1, count_mode='pairs-strict')
    selected = select_periods(raw, '1/8', '0')
    masks = select_coverage(prepare(raw, 5), '1/8', '0')
    assert masks == coverage(selected, 5)
    assert masks[((1,), (2,))] == 31
    assert len(selected[0]['windows']) > 1


@pytest.mark.parametrize('mode', ['nonoverlap', 'head', 'tail'])
def test_atomic_specialization_matches_general_python_procedure(mode):
    import random
    rng = random.Random(9301)
    for _ in range(6):
        baskets = [[] if (x := rng.randrange(4)) == 0 else [x] for _ in range(9)]
        for minwin, support in product([1, 2, 4, 11], ['1/8', '1/2', '1']):
            direct = ssp_atomic_evidence(baskets, minwin, support, mode)
            generic = ssp_procedure_evidence(baskets, minwin, support, count_mode=mode)
            assert integer_evidence(direct) == integer_evidence(generic)


def test_selection_f1_then_jaccard_then_grid_order_not_runtime():
    rows = [dict(grid_index=i, f1_exact=f, jaccard_exact=j)
            for i, f, j in [(0, '1/2', '1'), (1, '1', '1/4'), (2, '1', '1/2'), (3, '1', '1/2')]]
    assert max(rows, key=selection_key)['grid_index'] == 2
    assert selection_key(dict(grid_index=0, f1_exact='1', jaccard_exact=None))[:2] == (Fraction(1), Fraction())
