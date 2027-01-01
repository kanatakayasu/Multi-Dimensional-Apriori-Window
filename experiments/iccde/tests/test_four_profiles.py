import json
from pathlib import Path

import pytest

from experiments.iccde.f1_grid import generate_case as previous_generate
from experiments.iccde.four_profile_inputs import PROFILES, generate_case
from experiments.iccde.four_profile_run import summarize_accuracy


CONFIG = Path(__file__).resolve().parents[2] / 'configs/iccde2027_ex1_four_profiles.json'


def config():
    return json.loads(CONFIG.read_text())


def test_localized_is_identical_to_previous_single_burst_inputs():
    cfg = config()
    for seed in cfg['seeds']:
        for bounds in cfg['lag_ranges']:
            actual, meta = generate_case(cfg, 'localized', seed, bounds)
            previous, old_meta = previous_generate(cfg, 'single_burst', seed, bounds)
            assert actual == previous
            assert meta['shift'] == old_meta['shift']


@pytest.mark.parametrize('bounds', [(1, 1), (1, 3)])
def test_shared_background_and_retained_timestamps_across_profiles(bounds):
    cfg = config()
    for seed in cfg['seeds']:
        background = None
        for profile in PROFILES:
            baskets, meta = generate_case(cfg, profile, seed, bounds)
            if background is None:
                background = meta['background']
            assert meta['background'] == background
            assert len(baskets) == cfg['T']
            assert all(set(base) <= set(actual) <= set(range(1, 7)) for base, actual in zip(background, baskets))
            for event in meta['planted']:
                t, u = event['t'], event['u']
                assert 0 <= t < cfg['T'] and set(event['left']) <= set(baskets[t])
                if u is not None:
                    assert bounds[0] <= u - t <= bounds[1] and u < cfg['T']
                    assert set(event['right']) <= set(baskets[u])


def test_fragmented_has_four_separate_short_concentrations():
    _, meta = generate_case(config(), 'fragmented', 101, (1, 1))
    groups = {}
    for event in meta['planted']:
        if event['left'] == [1, 2]:
            groups.setdefault(event['role'], []).append(event['t'])
    assert len(groups) == 4
    starts = []
    for times in groups.values():
        assert len(times) == 6 and max(times) - min(times) == 20
        starts.append(min(times))
    assert [b - a for a, b in zip(starts, starts[1:])] == [64, 64, 64]


def test_misaligned_planted_partial_patterns_and_joint_antecedent_do_not_overlap():
    _, meta = generate_case(config(), 'misaligned', 102, (1, 3))
    ranges = []
    for role in ['first-partial-pattern', 'second-partial-pattern', 'joint-antecedent-only']:
        events = [e for e in meta['planted'] if e['role'] == role]
        assert len(events) == 8
        ranges.append((min(e['t'] for e in events), max(e['u'] or e['t'] for e in events)))
    assert all(a[1] < b[0] for a, b in zip(ranges, ranges[1:]))
    assert all(e['u'] is None and not e['right'] for e in meta['planted'] if e['role'] == 'joint-antecedent-only')


def test_dense_covers_whole_series_and_does_not_wrap_at_eof():
    _, meta = generate_case(config(), 'dense', 103, (1, 3))
    for left in ([1, 2], [5]):
        times = [e['t'] for e in meta['planted'] if e['left'] == left]
        assert min(times) <= 5 and max(times) >= 248
        assert all(b - a == 4 for a, b in zip(times, times[1:]))
    assert all(e['t'] < 0 or e['t'] >= 256 or e['u'] >= 256 for e in meta['dropped'])


def test_accuracy_summary_keeps_empty_truth_as_na_and_never_requires_timing(tmp_path):
    cfg = dict(profiles=['localized'], lag_ranges=[[1, 1]], seeds=[101, 102],
               profile_labels={'localized': '局所集中'}, scope='test')
    cases = []
    for seed in cfg['seeds']:
        name = f'localized-lag1-1-s{seed}'
        path = tmp_path / name
        path.mkdir()
        rows = [dict(case=name, method=method, profile='localized', lag_range=[1, 1],
                     f1=1.0, jaccard=None, ground_truth_count=0, alphabet_size=1, grid_trials=0)
                for method in ['Full', 'G-LSP/pairs-strict/min1', 'SSPMTW/nonoverlap']]
        (path / 'results.json').write_text(json.dumps(rows))
        cases.append(dict(name=name))
    report = summarize_accuracy(tmp_path, dict(config=cfg, cases=cases, native_output_checks=2))
    assert report['timing_trials'] == 0 and report['cost_comparison'] is False
    assert len(report['empty_ground_truth_cases']) == 2
    assert all(cell['jaccard'] is None and cell['jaccard_std'] is None and cell['jaccard_n'] == 0 for cell in report['cells'])
