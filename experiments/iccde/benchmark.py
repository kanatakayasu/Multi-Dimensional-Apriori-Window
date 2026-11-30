"""EX-2 serial isolated workers with exact output archives and frozen inputs."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import random
import signal

from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.run.taimma_experiments import cancel_trial
from experiments.taimma.generate import generate, write_input
from experiments.taimma.runner import archive_exact, key
from experiments.thesis.runtime import digest, execute, write_json


def conditions(cfg):
    rows = []
    def add(profile, length, lo, hi, methods, auxiliary):
        source = dict(profile=profile, T=length, N=cfg['base']['N'])
        params = dict(window_span=cfg['base']['W'], threshold=cfg['base']['theta'],
                      min_lag=lo, max_lag=hi, max_length=None)
        for method in methods:
            rows.append(dict(id=f'{profile}-{length}-{lo}-{hi}-{method}', source=source,
                             params=params, method=method, auxiliary=auxiliary))
    for profile in cfg['profiles']:
        for length in cfg['lengths']:
            add(profile, length, cfg['base']['min_lag'], cfg['base']['max_lag'], cfg['methods'], False)
    for length in cfg['extra_localized_lengths']:
        add('localized', length, cfg['base']['min_lag'], cfg['base']['max_lag'], cfg['methods'], False)
    for lag in cfg['fixed_lags']:
        add('localized', cfg['fixed_length'], lag, lag, cfg['fixed_methods'], True)
    return rows


def run(config_path, run_id, resume=False):
    cfg = json.loads(config_path.read_text())
    folder = ROOT / 'runs' / run_id
    if resume:
        manifest = json.loads((folder / 'manifest.json').read_text())
        if manifest['config'] != cfg:
            raise RuntimeError('configuration changed after freezing')
        for rel, sha in manifest['sources'].items():
            if digest(ROOT / rel) != sha:
                raise RuntimeError(f'frozen source changed: {rel}')
        if digest(folder / 'worker') != manifest['binary_sha256']:
            raise RuntimeError('frozen worker changed')
    else:
        folder, manifest = freeze(run_id, cfg, config_path)
        rows = conditions(cfg)
        inputs = {}
        (folder / 'inputs').mkdir()
        for row in rows:
            for seed in cfg['seeds']:
                spec = row['source'] | dict(seed=seed)
                ident = key(spec)
                if ident in inputs:
                    continue
                path = folder / 'inputs' / f'{ident}.txt'
                data = generate(spec['T'], spec['N'], seed, spec['profile'])
                stats = write_input(path, data)
                del data
                inputs[ident] = spec | stats | dict(sha256=digest(path), path=str(path))
        jobs = [dict(condition=row['id'], seed=seed, repeat=repeat)
                for row in rows for seed in cfg['seeds'] for repeat in range(cfg['repetitions'])]
        random.Random(cfg['order_seed']).shuffle(jobs)
        manifest.update(conditions=rows, inputs=inputs, execution_order=jobs)
        write_json(folder / 'manifest.json', manifest)
    for meta in manifest['inputs'].values():
        if digest(meta['path']) != meta['sha256']:
            raise RuntimeError('frozen input changed')
    rows = {r['id']: r for r in manifest['conditions']}
    outputs = folder / 'outputs'
    outputs.mkdir(exist_ok=True)
    records_path = folder / 'records.jsonl'
    records = [json.loads(s) for s in records_path.read_text().splitlines()] if records_path.exists() else []
    done = {key(r['job']) for r in records if r['measurement_valid']}
    refs = {r['equality_group']: r['output_sha256'] for r in records if r.get('exact_output_equal')}
    for position, job in enumerate(manifest['execution_order']):
        if key(job) in done:
            continue
        row = rows[job['condition']]
        source = manifest['inputs'][key(row['source'] | dict(seed=job['seed']))]
        group = key(dict(input=source['sha256'], params=row['params']))
        for attempt in range(1, 4):
            trial_dir = folder / 'trials' / key(job) / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
            trial_dir.mkdir(parents=True)
            worker_cfg = dict(input=source['path'], params=row['params'], method=row['method'])
            write_json(trial_dir / 'config.json', worker_cfg)
            output = trial_dir / 'patterns.jsonl'
            measurement = execute([folder / 'worker', trial_dir / 'config.json', output], trial_dir,
                                  cfg['timeout_seconds'], cfg['memory_limit_bytes'], threads=1)
            ended = datetime.now(timezone.utc)
            civil = (ended - datetime.fromisoformat(measurement['started_at'])).total_seconds()
            drift = civil - measurement['wall_seconds']
            valid = abs(drift) <= cfg['clock_discontinuity_seconds']
            record = dict(job=job, stage=cfg['stage'], equality_group=group, trial=str(trial_dir.relative_to(folder)),
                input_sha256=source['sha256'], worker_config_sha256=digest(trial_dir / 'config.json'),
                finished_at=ended.isoformat(), civil_monotonic_difference_seconds=drift,
                measurement_valid=valid, **measurement)
            if record['status'] == 'ok':
                checksum, equal = archive_exact(output, outputs, group, refs)
                record.update(output_sha256=checksum, exact_output_equal=equal)
                if not equal or record['metrics_enabled']:
                    record['status'] = 'invalid_output'
            records.append(record)
            with records_path.open('a') as log:
                log.write(json.dumps(record, allow_nan=False) + '\n')
                log.flush()
            print(f'{position + 1}/{len(manifest["execution_order"])} {job} '
                  f'{record["status"]} {record.get("mining_seconds")} valid={valid}', flush=True)
            if record['status'] in {'invalid_output', 'error'}:
                raise RuntimeError(f'trial failed: {trial_dir}')
            if valid:
                break
            if attempt == 3:
                raise RuntimeError('three clock discontinuities; resume after stabilizing host clock')
    publish_metadata(folder, ['manifest.json', 'records.jsonl'])
    print(f'Finished {run_id}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id or not args.run_id.startswith('iccde-'):
        parser.error('invalid ICCDE run-id')
    with (ROOT / 'runs' / f'.{args.run_id}.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, cancel_trial)
        run(args.config.resolve(), args.run_id, args.resume)


if __name__ == '__main__':
    main()
