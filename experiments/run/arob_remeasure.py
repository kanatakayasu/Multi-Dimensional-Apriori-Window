#!/usr/bin/env python3
"""Fresh isolated AROB measurements, exact output comparisons, and provenance.

python3 experiments/run/arob_remeasure.py --run-id arob-YYYYMMDD-HHMMSS
The Rust release binaries must be built first. No historical timings are read.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def command(args):
    p = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=True)
    return p.stdout.strip()


def conditions(cfg):
    rows = []

    def add(key, stage, source, w, threshold, mode='batch', variant='Full', delta=None,
            cap=None, group=None, axis=None, value=None):
        rows.append(dict(id=key, stage=stage, equality_group=group, axis=axis, value=value,
                         worker=dict(mode=mode, variant=variant, window=w, threshold=threshold,
                                     delta=delta, max_length=cap, source=source)))

    def synthetic(t, n, profile='standard'):
        return dict(kind='synthetic', t=t, n=n, seed=cfg['data_seed'], profile=profile)

    ex = cfg['ex1']
    source = synthetic(ex['T'], ex['N'])
    add('ex1-batch', 'EX-1', source, ex['W'], ex['theta'], group='ex1')
    for delta in ex['deltas']:
        add(f'ex1-d{delta}', 'EX-1', source, ex['W'], ex['theta'], mode='stream',
            delta=delta, group='ex1', axis='delta', value=delta)
    ex = cfg['ex2']
    for axis in ['T', 'N']:
        for value in ex[axis]:
            t = value if axis == 'T' else ex['base_T']
            n = value if axis == 'N' else ex['base_N']
            add(f'ex2-{axis}{value}', 'EX-2', synthetic(t, n), ex['W'], ex['theta'],
                group=f'ex2-T{t}-N{n}', axis=axis, value=value)
    ex = cfg['ex3']
    for variant in ex['variants']:
        add(f'ex3-{variant}', 'EX-3', synthetic(ex['T'], ex['N'], 'ablation'), ex['W'],
            ex['theta'], variant=variant, group='ex3')
    ex = cfg['ex4']
    for data in ex['datasets']:
        source = dict(kind='file', path=data['path'])
        add(f'ex4-{data["name"]}-batch', 'EX-4', source, ex['W'], data['theta'],
            cap=ex['max_length'], group=data['name'])
        for delta in ex['deltas']:
            add(f'ex4-{data["name"]}-d{delta}', 'EX-4', source, ex['W'], data['theta'],
                mode='stream', delta=delta, cap=ex['max_length'], group=data['name'])
    return rows


def source_files():
    paths = [ROOT/'apriori_window/Cargo.toml', ROOT/'apriori_window/Cargo.lock',
             ROOT/'experiments/configs/arob2027.json', Path(__file__).resolve()]
    paths += sorted((ROOT/'apriori_window/src').rglob('*.rs'))
    paths += sorted((ROOT/'apriori_window/tests').glob('*.rs'))
    paths += [ROOT/'apriori_window/python/multidim/arob_streaming_reference.py',
              ROOT/'apriori_window/python/multidim/tests/test_arob_streaming_reference.py',
              ROOT/'apriori_window/python/multidim/tests/test_arob_streaming_cli.py']
    return paths


def measure(run, condition, repeat, cfg, worker):
    name = f'{condition["id"]}-r{repeat}'
    config_path = run/'configs'/f'{name}.json'
    config_path.write_bytes(json_bytes(condition['worker']))
    invocation = ['/usr/bin/time', '-l', str(worker), str(config_path)]
    started = datetime.now(timezone.utc).isoformat()
    tick = time.perf_counter()
    proc = subprocess.run(invocation, cwd=ROOT, env={**os.environ,
                          'RAYON_NUM_THREADS': str(cfg['rayon_threads'])},
                          capture_output=True, timeout=cfg['timeout_seconds'])
    wall_seconds = time.perf_counter() - tick
    out = run/'raw'/f'{name}.json'
    err = run/'raw'/f'{name}.stderr.txt'
    out.write_bytes(proc.stdout)
    err.write_bytes(proc.stderr)
    if proc.returncode:
        raise RuntimeError(f'{name}: worker exit {proc.returncode}; see {err}')
    raw = json.loads(proc.stdout)
    match = re.search(rb'(\d+)\s+maximum resident set size', proc.stderr)
    if not match:
        raise RuntimeError(f'{name}: missing peak RSS')
    result = raw.pop('result')
    summary = dict(condition=condition['id'], stage=condition['stage'], repeat=repeat,
                   started_at_utc=started, command=invocation, wall_seconds=wall_seconds,
                   peak_rss_bytes=int(match[1]), stdout=str(out.relative_to(ROOT)),
                   stderr=str(err.relative_to(ROOT)), stdout_sha256=digest(proc.stdout),
                   result_sha256=digest(json_bytes(result)), **raw)
    with (run/'trials.jsonl').open('a') as f:
        f.write(json.dumps(summary, ensure_ascii=False) + '\n')
    return summary, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', default='arob-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S'))
    parser.add_argument('--config', type=Path, default=ROOT/'experiments/configs/arob2027.json')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.run_id):
        parser.error('run-id must be a simple identifier')
    cfg = json.loads(args.config.read_text())
    if cfg['repetitions'] < 2 or cfg['rayon_threads'] < 1:
        parser.error('at least two repetitions and a positive thread count are required')
    run = ROOT/'runs'/args.run_id
    run.mkdir(parents=True, exist_ok=False)
    for name in ['raw', 'configs', 'sources']:
        (run/name).mkdir()
    rows = conditions(cfg)
    worker = ROOT/'apriori_window/target/release/arob_worker'
    hashes = {}
    for path in source_files():
        rel = path.relative_to(ROOT)
        destination = run/'sources'/rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
        hashes[str(rel)] = digest(path.read_bytes())
    file_hashes = {d['path']: digest((ROOT/d['path']).read_bytes()) for d in cfg['ex4']['datasets']}
    environment = dict(platform=platform.platform(), machine=platform.machine(),
                       cpu=command(['sysctl','-n','machdep.cpu.brand_string']),
                       memory_bytes=int(command(['sysctl','-n','hw.memsize'])),
                       logical_cpus=int(command(['sysctl','-n','hw.ncpu'])),
                       rustc=command(['rustc','-Vv']), cargo=command(['cargo','-V']),
                       python=platform.python_version(),
                       git_head=command(['git','rev-parse','HEAD']),
                       git_status=command(['git','status','--short']),
                       worker_sha256=digest(worker.read_bytes()), source_sha256=hashes,
                       file_sha256=file_hashes, rayon_threads=cfg['rayon_threads'],
                       timing_scope='mining plus streaming ingestion/output collection; excludes input load/generation, fingerprinting, sorting and serialization',
                       rss_scope='entire worker process including preloaded input, mining and collected output',
                       warmup='no mining warmup; Rayon pool initialized before timing')
    (run/'environment.json').write_bytes(json_bytes(environment))
    (run/'suite.json').write_bytes(json_bytes(cfg))
    (run/'conditions.json').write_bytes(json_bytes(rows))
    rng = random.Random(cfg['order_seed'])
    jobs = [(condition, repeat) for repeat in range(1, cfg['repetitions']+1) for condition in rows]
    rng.shuffle(jobs)
    (run/'execution_order.json').write_bytes(json_bytes([(c['id'], r) for c, r in jobs]))
    reference = {}
    trials = []
    comparisons = 0
    try:
        for i, (condition, repeat) in enumerate(jobs, 1):
            trial, result = measure(run, condition, repeat, cfg, worker)
            group = condition['equality_group']
            value = (trial['input_fingerprint_fnv1a64'], result)
            if group in reference:
                if reference[group] != value:
                    raise RuntimeError(f'exact input/output mismatch in {group}: {condition["id"]}')
                comparisons += 1
                check = 'matches group reference'
            else:
                reference[group] = value
                check = 'group reference stored'
            trials.append(trial)
            print(f'[{i}/{len(jobs)}] {condition["id"]} r{repeat}: '
                  f'{trial["elapsed_ms"]:.3f} ms; {trial["patterns"]} patterns; {check}', flush=True)
        for path in source_files():
            if hashes[str(path.relative_to(ROOT))] != digest(path.read_bytes()):
                raise RuntimeError(f'source changed during measurements: {path}')
        summaries = []
        for condition in rows:
            samples = [t for t in trials if t['condition'] == condition['id']]
            values = [t['elapsed_ms'] for t in samples]
            rss = [t['peak_rss_bytes'] for t in samples]
            summaries.append(dict(**condition, repetitions=len(samples), mean_ms=statistics.mean(values),
                median_ms=statistics.median(values), stdev_ms=statistics.stdev(values),
                min_ms=min(values), max_ms=max(values), mean_rss_bytes=statistics.mean(rss),
                stdev_rss_bytes=statistics.stdev(rss),
                output={k: v for k,v in samples[0].items() if k in (
                    'patterns','multi_patterns','intervals','input_fingerprint_fnv1a64','result_sha256',
                    'max_buffered_events','max_open_components','online_intervals','eof_intervals',
                    'max_confirmation_delay','mean_confirmation_delay','scans')}))
        report = dict(run_id=args.run_id, status='completed', conditions=summaries,
                      measured_trials=len(trials), result_comparisons=comparisons,
                      reference_groups=len(reference), repetitions=cfg['repetitions'], environment=environment)
        (run/'report.json').write_bytes(json_bytes(report))
        target=ROOT/'experiments/reports'/args.run_id
        target.mkdir(parents=True, exist_ok=False)
        for name in ['report.json','environment.json','suite.json','conditions.json','trials.jsonl','execution_order.json']:
            shutil.copy2(run/name,target/name)
        write_registry(args.run_id,rows,trials,target,run)
        print(f'Report: {target/"report.json"}',flush=True)
    except Exception as exc:
        (run/'failure.json').write_bytes(json_bytes(dict(error=str(exc),completed_trials=len(trials))))
        raise


def write_registry(run_id, conditions, trials, report, run):
    path=ROOT/'experiments/registry/experiments.csv'
    with path.open(newline='') as f:
        fields=csv.DictReader(f).fieldnames
    records_hash=digest((report/'trials.jsonl').read_bytes())
    with path.open('a',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        for stage in ['EX-1','EX-2','EX-3','EX-4']:
            count=sum(c['stage']==stage for c in conditions)
            entry={key:0 for key in fields}
            entry.update(run_id=run_id,stage=stage,status='completed',expected_conditions=count,
                         completed_conditions=count,successful_records=sum(t['stage']==stage for t in trials),
                         report_path=str((report/'report.json').relative_to(ROOT)),records_sha256=records_hash,
                         updated_at_utc=datetime.now(timezone.utc).isoformat(),source_run_dir=str(run))
            writer.writerow(entry)


if __name__=='__main__':
    main()
