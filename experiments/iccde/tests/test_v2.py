"""Protect the approved experiment scope, long-lag inputs and exact comparisons."""
import json

import numpy as np

from experiments.iccde.v2 import ROOT, conditions
from experiments.iccde.native_outputs import periodic_intervals
from experiments.taimma.generate import generate


def test_v2_design_has_factorial_ablations_and_no_external_timing_or_real_data():
    cfg = json.loads((ROOT / 'experiments/configs/iccde2027_v2_ex23.json').read_text())
    rows = conditions(cfg)
    assert {r['stage'] for r in rows} == {'EX-2', 'EX-3'}
    assert len(rows) == len({r['id'] for r in rows})
    assert all(r['params']['max_length'] is None for r in rows)
    for profile in cfg['ex2']['profiles']:
        group = [r for r in rows if r['stage'] == 'EX-2' and r['source']['profile'] == profile]
        assert {'full', 'start-scan', 'no-interval', 'no-interval-no-skip'} <= {r['variant'] for r in group}
        assert len({json.dumps(r['source'], sort_keys=True) for r in group}) == 1
        assert len({json.dumps(r['params'], sort_keys=True) for r in group}) == 1
    assert any(r['params']['min_lag'] > r['params']['window_span'] for r in rows)
    assert all(r['id'] in {x['id'] for x in rows} for r in conditions(cfg, pilot=True))


def test_long_lag_inputs_keep_prefixes_and_frequency_control():
    for profile in ('localized', 'fragmented', 'misaligned', 'dense'):
        short = generate(1800, 24, 17, profile, (361, 372))
        long = generate(3000, 24, 17, profile, (361, 372))
        assert np.array_equal(short, long[:1800])
    original = generate(3000, 24, 17, planted_lag=(361, 372))
    shuffled = generate(3000, 24, 17, 'shuffled', (361, 372))
    assert np.array_equal(original.sum(axis=0), shuffled.sum(axis=0))
    assert np.array_equal(np.sort(original.sum(axis=1)), np.sort(shuffled.sum(axis=1)))
    assert not np.array_equal(original, generate(3000, 24, 17))


def test_periodic_definition_matches_the_published_example():
    # Lorpunmanee & Kamonsantiroj (2019), p.405, definitions 6--11: pattern bc.
    times = [2, 4, 5, 8, 10, 16]
    assert periodic_intervals(times, per=2, min_ps=2, min_rec=2) == [
        {'interval': [2, 5], 'periodic_support': 3},
        {'interval': [8, 10], 'periodic_support': 2},
    ]
    assert periodic_intervals(times, per=2, min_ps=2, min_rec=3) == []
    # Matching the local count threshold still leaves a difference in the target.
    assert periodic_intervals([0, 2, 4, 6], per=2, min_ps=3) == [
        {'interval': [0, 6], 'periodic_support': 4},
    ]
