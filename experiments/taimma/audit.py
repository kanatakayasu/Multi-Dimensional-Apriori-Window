"""Audit complete outputs, counter accounting and parameter monotonicity."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import sys

from experiments.thesis.runtime import digest, write_json
from experiments.taimma.runner import ROOT, key as job_key


def contains_ranges(loose, strict):
    index = 0
    for lo, hi in strict:
        while index < len(loose) and loose[index][1] < lo:
            index += 1
        if index == len(loose) or loose[index][0] > lo or loose[index][1] < hi:
            return False
    return True


def audit(run_id):
    folder = ROOT / 'runs' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text())
    path = folder / 'analysis_records.jsonl'
    if not path.exists():
        path = folder / 'records.jsonl'
    records = [json.loads(line) for line in path.read_text().splitlines()]
    conditions = {r['id']: r for r in manifest['conditions']}
    assert len(records) == len(manifest['execution_order'])
    assert all(r['status'] == 'ok' for r in records), 'Audit requires all selected trials to succeed'
    expected_jobs = {json.dumps(job, sort_keys=True) for job in manifest['execution_order']}
    assert {json.dumps(r['job'], sort_keys=True) for r in records} == expected_jobs
    sources = {x['sha256']: x for x in manifest['inputs'].values()}
    by_setting = {}
    groups = defaultdict(set)
    metric_rows = {}
    max_clock_difference = 0
    for record in records:
        source = sources[record['input_sha256']]
        assert record['input_length'] == source['T']
        assert record['input_occurrences'] == source['occurrences']
        assert record['metrics_enabled'] == (record['job']['mode'] == 'metrics')
        if record['job']['mode'] == 'timing':
            subdir = 'replacements' if record.get('remeasured') else 'trials'
            end = (folder / subdir / job_key(record['job']) / 'measurement.json').stat().st_mtime
            difference = abs(end - datetime.fromisoformat(record['started_at']).timestamp() - record['wall_seconds'])
            assert difference <= 5, f'timing clock discontinuity: {record["job"]}'
            max_clock_difference = max(max_clock_difference, difference)
        groups[record['equality_group']].add(record['output_sha256'])
        by_setting[(record['job']['condition'], record['job']['seed'])] = record
        if record['job']['mode'] == 'metrics':
            c = record['metrics']['counters']
            assert c['generated'] == sum(record['metrics']['generated_by_size'].values())
            assert c['evaluated'] == sum(record['metrics']['evaluated_by_size'].values())
            assert c['generated'] == c['evaluated'] + c['rejected_left'] + c['rejected_missing_parent'] + c['rejected_empty_range']
            assert c['evaluated'] == c['output_patterns'] + c['rejected_non_dense']
            assert c['output_patterns'] == record['patterns']
            assert c['output_components'] == record['components']
            assert c['valid_contributions'] <= c['antecedents_visited'] <= c['left_posting_lengths']
            assert c['consequent_advances'] <= c['right_posting_lengths']
            assert c['distinct_endpoints'] <= 2 * c['clipped_pieces']
            if conditions[record['job']['condition']]['variant'] == 'start-scan':
                assert c['start_evaluations'] == c['candidate_starts']
            metric_rows[(record['job']['condition'], record['job']['seed'])] = record
    assert all(len(hashes) == 1 for hashes in groups.values())

    @lru_cache(maxsize=2)
    def output(checksum):
        patterns = {}
        sha = hashlib.sha256()
        nbytes = ncomponents = 0
        with gzip.open(folder / 'outputs' / f'{checksum}.jsonl.gz', 'rb') as source:
            for line in source:
                sha.update(line)
                nbytes += len(line)
                row = json.loads(line)
                left, right = row['left'], row['right']
                assert left and left == sorted(set(left))
                assert right and right == sorted(set(right))
                key = tuple(left), tuple(right)
                assert key not in patterns
                ranges = row['dense_start_ranges']
                assert ranges
                assert all(0 <= a <= b for a, b in ranges)
                assert all(ranges[i][1] + 1 < ranges[i+1][0] for i in range(len(ranges)-1))
                patterns[key] = row
                ncomponents += len(ranges)
        assert sha.hexdigest() == checksum
        return patterns, nbytes, ncomponents

    seen = set()
    for record in by_setting.values():
        condition = conditions[record['job']['condition']]
        identity = record['output_sha256'], json.dumps(condition['params'], sort_keys=True), condition['source']['T']
        if identity in seen:
            continue
        seen.add(identity)
        patterns, nbytes, ncomponents = output(record['output_sha256'])
        assert len(patterns) == record['patterns']
        assert nbytes == record['output_bytes'] and ncomponents == record['components']
        p = condition['params']
        for row in patterns.values():
            assert (row['min_lag'], row['max_lag']) == (p['min_lag'], p['max_lag'])
            assert row['intervals'] == [[a, b+p['window_span']] for a, b in row['dense_start_ranges']]
            assert row['dense_start_ranges'][-1][1] < condition['source']['T'] - p['min_lag']

    comparisons = []
    seeds = [manifest['config']['pilot_seed']] if manifest['pilot'] else manifest['config']['seeds']
    for seed in seeds:
        for axis in ('T', 'W', 'theta', 'max_lag', 'min_lag'):
            entries = sorted((a['value'], r['id']) for r in manifest['conditions']
                             if r['stage'] == 'EX-4' and r['variant'] == 'full'
                             for a in r['axes'] if a['axis'] == axis)
            for (a, first), (b, second) in zip(entries, entries[1:]):
                low = by_setting[(first, seed)]
                high = by_setting[(second, seed)]
                if axis == 'T':
                    # The generator must preserve the full shorter input prefix.
                    with Path(sources[low['input_sha256']]['path']).open('rb') as short, \
                         Path(sources[high['input_sha256']]['path']).open('rb') as long:
                        while chunk := short.read(1 << 20):
                            assert long.read(len(chunk)) == chunk
                else:
                    assert low['input_sha256'] == high['input_sha256']
                strict, loose = (high, low) if axis in ('theta', 'min_lag') else (low, high)
                strict_rows = output(strict['output_sha256'])[0]
                loose_rows = output(loose['output_sha256'])[0]
                for key, row in strict_rows.items():
                    assert key in loose_rows
                    assert contains_ranges(loose_rows[key]['dense_start_ranges'], row['dense_start_ranges'])
                comparisons.append(dict(seed=seed, axis=axis, lower=a, upper=b, contained=True))
    populations = []
    for seed in seeds:
        for profile in manifest['config']['ex3']['profiles'] + ['shuffled']:
            for first, second in [('no-interval','parent-only'), ('left-only','full'), ('full','start-scan')]:
                a = metric_rows[(f'ex-3-{profile}-{first}-full', seed)]['metrics']['generated_by_size']
                b = metric_rows[(f'ex-3-{profile}-{second}-full', seed)]['metrics']['generated_by_size']
                assert a == b
                populations.append(dict(seed=seed, profile=profile, first=first, second=second, equal=True))
    result = dict(run_id=run_id, status='passed', script_sha256=digest(Path(__file__)),
                  selected_records_sha256=digest(path), trials=len(records), equality_groups=len(groups),
                  output_setting_checks=len(seen), counter_runs=len(metric_rows),
                  max_selected_timing_clock_difference_seconds=max_clock_difference,
                  monotonicity=comparisons, candidate_population_checks=populations)
    write_json(folder / 'audit.json', result)
    out = ROOT / 'experiments/reports' / run_id
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / 'audit.json', result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('monotonicity','candidate_population_checks')}))
    return result


if __name__ == '__main__':
    audit(sys.argv[1])
