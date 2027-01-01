"""Validate independent ground truth and meaning-preserving output adapters."""
from fractions import Fraction
import json

import numpy as np
import pytest

from apriori_window.python.lagged.common import RangeParameters
from apriori_window.python.lagged.reference import mine as direct_reference
from experiments.iccde.cpgrowth_reference import mine as cp_mine
from experiments.iccde.fiti_reference import mine as fiti_mine
from experiments.iccde.f1_grid import (ROOT, cp_select, direct_ground_truth, generate_case,
                                      parse_native, project_tags, score)
from experiments.iccde.v2 import conditions


def test_vectorized_oracle_matches_independent_direct_windows():
    rng = np.random.default_rng(45)
    for _ in range(24):
        baskets = [np.flatnonzero(rng.random(3) < .4).tolist() for _ in range(8)]
        low = int(rng.integers(0, 5))
        params = RangeParameters(int(rng.integers(0, 9)), int(rng.integers(1, 6)),
                                 low, low+int(rng.integers(0, 3)))
        assert direct_ground_truth(baskets, params) == direct_reference(baskets, params)
    assert direct_ground_truth([[], []], RangeParameters(2, 1, 1, 3)) == []


def test_output_adapters_keep_only_matching_temporal_structure():
    assert parse_native('EMMA', '@HEADER\n1 3 -1 2 4 -1 #SUP: 5\n1 -1 2 -1 3 -1 #SUP: 5\n', (1,3)) == {((1,3),(2,4))}
    assert parse_native('MIPER', 'Rule|Spans|Support|Confidence\n1->2|[1]|3|1.0\n1->2|[3]|3|1.0\n1->2|[4]|3|1.0\n1->2@3|[1,2]|3|1.0\n', (1,3)) == {((1,),(2,))}
    assert parse_native('POERMH', '1 3 ==> 2 4 #SUP: 6 #CONF: 0.5\n', (1,3)) == {((1,3),(2,4))}
    with pytest.raises(ValueError):
        parse_native('POERM', 'unexpected format', (1,1))
    def tagged(tags):
        return dict(items=[dict(item=x, offset=d) for x,d in tags])
    rows = [tagged([(1,0),(3,0),(2,1),(4,1)]), tagged([(1,0),(3,0),(2,3),(4,3)]),
            tagged([(1,0),(2,1),(3,2)]), tagged([(1,1),(2,2)])]
    assert project_tags(rows, (1,3)) == {((1,3),(2,4))}


def test_exact_f1_and_empty_convention():
    p={((1,),(2,)), ((2,),(3,))}
    gt={((1,),(2,)), ((3,),(4,)), ((4,),(1,))}
    assert score(p,gt)['f1_exact'] == '2/5'
    assert score(set(),set())['f1'] == 1
    assert score(set(),gt)['f1'] == 0


def test_reference_grid_reuse_equals_full_remine_including_recurrence_bridging():
    datasets = [[[1],[2],[1,2],[],[1],[2],[],[1,2]],
                [[1],[1,2],[1,2],[1],[1,2],[1,2]]]
    for data in datasets:
        for per in (1,2,4):
            all_rows = cp_mine(data, 3, per, 1, 1)
            for minimum in (1,2,3):
                for recurrence in (1,2,3):
                    a={tuple((t['item'],t['offset']) for t in r['items'])
                       for r in cp_select(all_rows,minimum,recurrence)}
                    b={tuple((t['item'],t['offset']) for t in r['items'])
                       for r in cp_mine(data,3,per,minimum,recurrence)}
                    assert a==b
        denominator=sum(bool(x) for x in data)
        all_rows=fiti_mine(data,3,Fraction(1,denominator))
        for minimum in (1,2,3):
            assert [r for r in all_rows if r['support_count']>=minimum] == fiti_mine(data,3,Fraction(minimum,denominator))


def test_review_scope_and_generated_timestamps_are_preserved():
    cfg=json.loads((ROOT/'experiments/configs/iccde2027_review_ex1.json').read_text())
    for profile in cfg['profiles']:
        for bounds in cfg['lag_ranges']:
            data, meta=generate_case(cfg,profile,101,bounds)
            assert len(data)==256 and any(not b for b in data)
            assert all(b==sorted(set(b)) for b in data)
            for row in meta['planted']:
                assert set(row['left'])<=set(data[row['t']])
                assert set(row['right'])<=set(data[row['u']])
                assert bounds[0]<=row['u']-row['t']<=bounds[1]
    cfg=json.loads((ROOT/'experiments/configs/iccde2027_review_ex23.json').read_text())
    rows=conditions(cfg)
    assert {a['axis'] for r in rows if r['stage']=='EX-3' for a in r['axes']} == {'T','N','W','theta','lag_width'}
    assert all(r['variant']=='full' for r in rows if r['stage']=='EX-3')
    assert all(r['ordinary_variant']=='full' for r in rows)
    assert len([r for r in rows if r['stage']=='EX-2'])==20
