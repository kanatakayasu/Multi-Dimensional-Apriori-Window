"""Aggregate EX-2 by seed and audit archived complete outputs."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import statistics

from experiments.iccde.common import ROOT, publish_metadata
from experiments.taimma.report import csv_file, describe
from experiments.taimma.runner import key
from experiments.thesis.runtime import digest, write_json


def aggregate(manifest, records):
    selected = [r for r in records if r['measurement_valid']]
    jobs = [key(r['job']) for r in selected]
    expected = {key(job) for job in manifest['execution_order']}
    if len(jobs) != len(set(jobs)) or set(jobs) != expected:
        raise ValueError('incomplete or duplicate selected jobs')
    result = []
    numeric = ['mining_seconds', 'worker_wall_seconds', 'wall_seconds', 'peak_rss_bytes',
               'patterns', 'components', 'output_bytes', 'localization_seconds',
               'external_process_seconds', 'native_seconds', 'native_candidates',
               'sampled_peak_tree_rss_bytes', 'pipeline_peak_rss_upper_bound_bytes']
    for condition in manifest['conditions']:
        trials = [r for r in selected if r['job']['condition'] == condition['id']]
        per_seed = []
        for seed in manifest['config']['seeds']:
            rows = [r for r in trials if r['job']['seed'] == seed and r['status'] == 'ok']
            if len(rows) != manifest['config']['repetitions']:
                continue
            per_seed.append(dict(seed=seed, values={k: statistics.mean(r[k] for r in rows)
                for k in numeric if all(r.get(k) is not None for r in rows)}))
        result.append(condition | dict(statuses=dict(Counter(r['status'] for r in trials)),
            complete_seeds=len(per_seed), per_seed=per_seed,
            timing={k: describe(s['values'][k] for s in per_seed if k in s['values']) for k in numeric},
            max_peak_rss_bytes=max((r.get('peak_rss_bytes') or 0 for r in trials if r['status'] == 'ok'), default=0),
            max_pipeline_peak_rss_upper_bound_bytes=max((r.get('pipeline_peak_rss_upper_bound_bytes') or 0
                for r in trials if r['status'] == 'ok'), default=0)))
    return selected, result


def audit(folder, manifest, records):
    indexed = {r['id']: r for r in manifest['conditions']}
    groups = defaultdict(set)
    checked = set()
    for r in records:
        if r['status'] != 'ok':
            continue
        condition = indexed[r['job']['condition']]
        source = manifest['inputs'][key(condition['source'] | dict(seed=r['job']['seed']))]
        p = condition['params']
        group = key(dict(input=source['sha256'], params=p))
        if group != r['equality_group'] or r['metrics_enabled'] or not r['exact_output_equal']:
            raise AssertionError('record identity or build mode differs')
        sha = r['output_sha256']
        groups[group].add(sha)
        identity = (group, sha)
        if identity in checked:
            continue
        data = gzip.open(folder / 'outputs' / f'{sha}.jsonl.gz', 'rb').read()
        assert hashlib.sha256(data).hexdigest() == sha
        rows = [json.loads(line) for line in data.splitlines()]
        assert len(rows) == r['patterns']
        keys = [(row['left'], row['right']) for row in rows]
        assert keys == sorted(keys) and len({(tuple(a), tuple(b)) for a, b in keys}) == len(keys)
        for row in rows:
            assert row['left'] and row['right']
            assert row['left'] == sorted(set(row['left'])) and row['right'] == sorted(set(row['right']))
            assert (row['min_lag'], row['max_lag']) == (p['min_lag'], p['max_lag'])
            ranges = row['dense_start_ranges']
            assert ranges and all(0 <= a <= b < source['T'] for a, b in ranges)
            assert all(b + 1 < c for (_, b), (c, _) in zip(ranges, ranges[1:]))
            assert row['intervals'] == [[a, b + p['window_span']] for a, b in ranges]
        checked.add(identity)
    assert all(len(hashes) == 1 for hashes in groups.values())
    for source in manifest['inputs'].values():
        assert digest(source['path']) == source['sha256']
    return dict(status='passed', equality_groups=len(groups), archived_outputs_checked=len(checked),
                inputs_checked=len(manifest['inputs']))


def report(folder):
    manifest = json.loads((folder / 'manifest.json').read_text())
    records = [json.loads(s) for s in (folder / 'records.jsonl').read_text().splitlines()]
    selected, rows = aggregate(manifest, records)
    audited = audit(folder, manifest, selected)
    result = dict(run_id=folder.name, stage=manifest['config']['stage'], conditions=rows,
        statuses=dict(Counter(r['status'] for r in selected)), expected_records=len(manifest['execution_order']),
        completed_records=len(selected), executed_records=len(records),
        clock_exclusions=len(records) - len(selected), records_sha256=digest(folder / 'records.jsonl'),
        reporter_sha256=digest(Path(__file__)), audit=audited)
    native = 'java' in manifest
    if native:
        result.update(timing_scope=manifest['native_timing'], memory_scope=manifest['native_memory'])
    target = publish_metadata(folder, ['manifest.json', 'records.jsonl'])
    write_json(target / 'report.json', result)
    write_json(target / 'audit.json', audited)
    csv_file(target / 'trials.csv', [dict(**r['job'], status=r['status'],
        measurement_valid=r['measurement_valid'], mining_seconds=r.get('mining_seconds'),
        peak_rss_bytes=r.get('peak_rss_bytes'), patterns=r.get('patterns'),
        output_sha256=r.get('output_sha256'), trial=r['trial']) for r in records])
    lines = [f'# {folder.name}', '', f'{len(selected)} selected trials; statuses: {result["statuses"]}.',
             f'Complete-output equality: {audited["equality_groups"]} groups; audit passed.', '',
             'Mean ± sample SD across seeds after averaging repetitions within each seed.', '',
             '| Profile | T | G | Method | Seconds | Max RSS MiB | Mean patterns |',
             '|---|---:|---|---|---:|---:|---:|']
    if native:
        lines[6:6] = [manifest['native_timing'], '', manifest['native_memory'], '']
        lines = [line.replace('Seconds | Max RSS MiB', 'Worker wall seconds | Max RSS upper bound MiB') for line in lines]
    for row in rows:
        value = row['timing']['worker_wall_seconds' if native else 'mining_seconds']
        timing = f'{value["mean"]:.6f} ± {value["sd"]:.6f}' if value else str(row['statuses'])
        output = row['timing']['patterns']
        lines.append(f'| {row["source"]["profile"]} | {row["source"]["T"]} | '
            f'[{row["params"]["min_lag"]},{row["params"]["max_lag"]}] | {row["method"]} | '
            f'{timing} | {row["max_pipeline_peak_rss_upper_bound_bytes" if native else "max_peak_rss_bytes"]/2**20:.2f} | {output["mean"] if output else "--"} |')
    (target / 'summary.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'conditions'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    args = parser.parse_args()
    report(ROOT / 'runs' / args.run_id)
