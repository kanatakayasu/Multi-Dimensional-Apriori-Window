"""Protect comparison coverage, discrepancy detection, and seed-level statistics."""
import copy
import json

import pytest

from experiments.iccde.benchmark import conditions
from experiments.iccde.common import ROOT
from experiments.iccde.correctness import collapse, difference
from experiments.iccde.report import aggregate


def test_conditions_preserve_no_cap_and_fixed_lag_scope():
    cfg = json.loads((ROOT / 'experiments/configs/iccde2027_ex2_pilot.json').read_text())
    rows = conditions(cfg)
    assert len(rows) == len({r['id'] for r in rows}) == 33
    assert all(r['params']['max_length'] is None for r in rows)
    assert all(r['params']['min_lag'] == r['params']['max_lag'] for r in rows if r['method'] == 'fixed-tag')


def test_output_checks_distinguish_missing_patterns_and_component_errors():
    original = dict(left=[0], right=[1], dense_start_ranges=[[0, 1]], intervals=[[0, 3]])
    changed = original | dict(dense_start_ranges=[[0, 0]], intervals=[[0, 2]])
    assert difference([original], [changed]) == dict(missing_patterns=0, extra_patterns=0,
        start_component_mismatches=1, coverage_mismatches=1, complete_output_mismatches=1)
    assert difference([original], [])['missing_patterns'] == 1
    assert difference([], [original])['extra_patterns'] == 1


def test_lag_zero_rejects_disagreement_between_decompositions():
    first = dict(left=[0], right=[0, 1], dense_start_ranges=[[0, 0]], intervals=[[0, 2]])
    second = dict(left=[0, 1], right=[0], dense_start_ranges=[[1, 1]], intervals=[[1, 3]])
    with pytest.raises(AssertionError, match='decompositions'):
        collapse([first, second])


def example():
    jobs = [dict(condition='a', seed=seed, repeat=repeat) for seed in [1, 2] for repeat in [0, 1]]
    manifest = dict(config=dict(seeds=[1, 2], repetitions=2), conditions=[dict(id='a')], execution_order=jobs)
    records = [dict(job=job, measurement_valid=True, status='ok', mining_seconds=value)
               for job, value in zip(jobs, [1, 3, 8, 12])]
    return manifest, records


def test_summary_uses_between_seed_variation_and_excludes_invalid_clock():
    manifest, records = example()
    records.append(records[0] | dict(mining_seconds=999, measurement_valid=False))
    selected, rows = aggregate(manifest, records)
    assert len(selected) == 4
    value = rows[0]['timing']['mining_seconds']
    assert value['mean'] == 6
    assert value['sd'] == pytest.approx(32 ** .5)
    assert value['n'] == 2


def test_summary_refuses_missing_and_duplicate_trials():
    manifest, records = example()
    with pytest.raises(ValueError, match='incomplete or duplicate'):
        aggregate(manifest, records[:-1])
    with pytest.raises(ValueError, match='incomplete or duplicate'):
        aggregate(manifest, records + records[:1])
