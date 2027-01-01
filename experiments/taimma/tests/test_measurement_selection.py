"""External workload exclusions must be objective and retain one trial per job."""
from datetime import datetime, timezone
import math

import pytest

from experiments.taimma.remeasure import overlaps, select_records, selection_reasons
from experiments.taimma.report import aggregate


def record(seed, repeat, seconds):
    return dict(job=dict(condition='c', seed=seed, repeat=repeat, mode='timing'),
                status='ok', mining_seconds=seconds, prepass_seconds=0,
                worker_wall_seconds=seconds, wall_seconds=seconds,
                peak_rss_bytes=100, patterns=3, components=5, output_bytes=20)


def test_overlap_uses_declared_interval_and_ignores_counter_trials():
    trial = record(1, 0, 2)
    trial['started_at'] = datetime.fromtimestamp(10, timezone.utc).isoformat()
    assert overlaps(trial, dict(start_epoch=11, end_epoch=13))
    assert not overlaps(trial, dict(start_epoch=13, end_epoch=14))
    assert overlaps(trial, dict(start_epoch=13, end_epoch=14), ended_epoch=15)
    assert selection_reasons(trial, dict(start_epoch=20, end_epoch=21), 18) == ['clock_difference_over_5_seconds']
    assert not selection_reasons(trial, dict(start_epoch=20, end_epoch=21), 12)
    trial['job']['mode'] = 'metrics'
    assert not overlaps(trial, dict(start_epoch=11, end_epoch=13))


def test_selection_preserves_unaffected_trials_and_rejects_duplicate_or_unknown_jobs():
    originals = [record(1, 0, 10), record(1, 1, 20)]
    replacement = record(1, 0, 30)
    assert select_records(originals, [replacement]) == [replacement, originals[1]]
    assert originals[0]['mining_seconds'] == 10
    with pytest.raises(ValueError, match='duplicate'):
        select_records(originals, [replacement, replacement])
    with pytest.raises(ValueError, match='outside'):
        select_records(originals, [record(2, 0, 1)])


def test_aggregation_uses_seed_means_and_excludes_incomplete_seeds():
    manifest = dict(pilot=False, config=dict(seeds=[1, 2, 3], repetitions=3),
                    conditions=[dict(id='c')])
    trials = [record(1, i, x) for i, x in enumerate([1, 2, 3])]
    trials += [record(2, i, x) for i, x in enumerate([10, 20, 30])]
    trials += [record(3, 0, 10000)]
    summary = aggregate(manifest, trials)[0]
    assert summary['complete_seeds'] == 2
    assert summary['timing']['mining_seconds']['mean'] == 11
    assert summary['timing']['mining_seconds']['sd'] == pytest.approx(math.sqrt(162))
