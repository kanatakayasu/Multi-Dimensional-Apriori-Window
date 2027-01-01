"""Check threshold-grid output against raw evidence and frozen-input handling."""
from fractions import Fraction
import gzip
from itertools import product
import json

import pytest

from experiments.iccde.f1_grid import direct_ground_truth
from experiments.iccde.local_paper_f1 import copy_case, grid
from experiments.iccde.local_paper_methods import (
    glsp_procedure_evidence, select_frontiers, select_procedure,
    ssp_procedure_evidence, threshold_frontiers,
)
from apriori_window.python.lagged.common import RangeParameters
from experiments.thesis.runtime import digest, write_json


def test_frontier_queries_preserve_all_threshold_outcomes():
    data = [[1, 3], [1], [2], [], [2], [1], [1, 3], [2]]
    evidence = [glsp_procedure_evidence(data, 3, count_mode=m)
                for m in ['pairs-strict', 'tail-strict']]
    evidence += [ssp_procedure_evidence(data, 2, '1/8', count_mode=m)
                 for m in ['head', 'tail', 'nonoverlap']]
    for rows in evidence:
        thresholds = {Fraction('1/100'), Fraction(1)}
        for row in rows:
            for w in row['windows']:
                thresholds.update(Fraction(w[k]) for k in ['support', 'confidence'])
        thresholds = {x for x in thresholds if 0 < x <= 1}
        index = threshold_frontiers(rows)
        for support, confidence in product(thresholds, repeat=2):
            assert select_frontiers(index, support, confidence) == select_procedure(
                rows, support, confidence)


@pytest.mark.parametrize('family,mode,expected', [('SSPMTW', 'head', 8), ('G-LSP', 'pairs-strict', 4)])
def test_grid_records_match_native_evidence(tmp_path, family, mode, expected):
    cfg = dict(minwin_grid=[2, 4], local_support_grid=['1/8', '1/2'],
               confidence_grid=['1/2', '1'])
    data = [[1], [1], [2], [], [1], [2], [], []]
    rows = list(grid(tmp_path, cfg, data, [1, 2], family, mode))
    assert len(rows) == expected
    for params, prediction, raw, sha in rows:
        assert digest(tmp_path / raw) == sha
        with gzip.open(tmp_path / raw, 'rt') as f:
            evidence = json.load(f)
        # Recompute selection directly from integer counts, independently of
        # the support/confidence strings and the frontier index.
        selected = set()
        for row in evidence:
            for w in row['windows']:
                support = Fraction(w['count'], w['denominator'])
                if family == 'G-LSP':
                    support = min(support, Fraction(w['candidate_count'],
                                                   w['end']-w['candidate_start']+1))
                confidence = Fraction(w['count'], w['antecedent_count'])
                if support >= Fraction(params['local_support']) and confidence >= Fraction(params['confidence']):
                    selected.add((tuple(row['left']), tuple(row['right'])))
        assert prediction == selected


def test_copy_case_verifies_hashes_and_recomputes_ground_truth(tmp_path):
    source, case = tmp_path / 'source', tmp_path / 'case'
    source.mkdir()
    case.mkdir()
    data = dict(baskets=[[1], [2], [], [1], [2]],
                params=dict(window_span=2, threshold=1, min_lag=1, max_lag=1))
    expected = direct_ground_truth(data['baskets'], RangeParameters(**data['params']))
    write_json(source / 'input.json', data)
    write_json(source / 'ground-truth.json', expected)
    hashes = {p.name: digest(p) for p in source.iterdir()}
    assert copy_case(source, case, hashes) == (data, expected)
    assert (source / 'input.json').read_bytes() == (case / 'input.json').read_bytes()
    write_json(source / 'ground-truth.json', [])
    with pytest.raises(ValueError, match='checksum'):
        copy_case(source, case, hashes)
    hashes['ground-truth.json'] = digest(source / 'ground-truth.json')
    with pytest.raises(ValueError, match='ground truth'):
        copy_case(source, case, hashes)
