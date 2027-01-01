"""CASAS EX-4 preparation and exact mining under antecedent-window semantics."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import csv
import fcntl
import gzip
import json
from pathlib import Path
import random
import shutil
import signal

import numpy as np

from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.run.taimma_experiments import cancel_trial
from experiments.taimma.runner import archive_exact, key
from experiments.common import digest, write_json
from experiments.thesis.runtime import execute


def prepare_house(path, folder, pilot_minutes=10080):
    events, messages, rows, bad_order = [], Counter(), 0, 0
    previous = None
    with path.open(newline='') as stream:
        for row in csv.reader(stream):
            if not row:
                continue
            if len(row) < 4:
                raise ValueError(f'{path}:{rows + 1}: fewer than four fields')
            stamp = datetime.fromisoformat(row[0].strip() + 'T' + row[1].strip())
            if stamp.tzinfo is not None:
                raise ValueError('expected timestamps without a declared time zone')
            bad_order += int(previous is not None and stamp < previous)
            previous = stamp
            rows += 1
            message = row[3].strip()
            messages[message] += 1
            if message == 'ON':
                events.append((stamp, row[2].strip()))
    events.sort()
    if not events:
        raise ValueError('no ON events')
    names = sorted({name for _, name in events})
    if len(names) > 63:
        raise ValueError('bit mask storage supports at most 63 room labels')
    mapping = {name: i + 1 for i, name in enumerate(names)}
    # Match the archived 15-minute coordinate origin exactly.
    origin = events[0][0].replace(minute=0, second=0, microsecond=0)
    length = (events[-1][0] - origin) // timedelta(minutes=1) + 1
    masks = np.zeros(length, dtype=np.uint64)
    for stamp, name in events:
        minute = (stamp - origin) // timedelta(minutes=1)
        masks[minute] |= np.uint64(1 << (mapping[name] - 1))
    encoding = {}
    def line(mask):
        m = int(mask)
        if m not in encoding:
            encoding[m] = ' '.join(str(i + 1) for i in range(len(names)) if m & (1 << i)) + '\n'
        return encoding[m]
    def write(path, data):
        with path.open('w') as stream:
            for offset in range(0, len(data), 10000):
                stream.writelines(line(m) for m in data[offset:offset + 10000])
    folder.mkdir(parents=True, exist_ok=False)
    np.save(folder / 'all.npy', masks)
    segments = {}
    for name, offset, data in [('pilot', 0, masks[:pilot_minutes]), ('evaluation', pilot_minutes, masks[pilot_minutes:])]:
        if not len(data):
            raise ValueError('not enough data for pilot and evaluation split')
        target = folder / f'{name}.txt'
        write(target, data)
        item_counts = {label: int(np.count_nonzero(data & np.uint64(1 << (i - 1)))) for label, i in mapping.items()}
        sizes = np.array([int(m).bit_count() for m in data], dtype=np.int8)
        segments[name] = dict(path=str(target.resolve()), sha256=digest(target), T=len(data),
            offset_minutes=offset, origin=(origin + timedelta(minutes=offset)).isoformat(),
            nonempty=int(np.count_nonzero(data)), occurrences=int(sizes.sum()),
            mean_basket_size=float(sizes.mean()), max_basket_size=int(sizes.max()),
            item_counts=item_counts, basket_size_histogram=np.bincount(sizes).tolist())
    padding = (-len(masks)) % 15
    coarse = np.bitwise_or.reduce(np.pad(masks, (0, padding)).reshape(-1, 15), axis=1)
    coarse_path = folder / 'reconstructed_15min.txt'
    write(coarse_path, coarse)
    legacy = ROOT / 'dataset/casas' / f'{path.stem}_0.25h.txt'
    legacy_equal = digest(coarse_path) == digest(legacy) if legacy.exists() else None
    if legacy_equal is False:
        raise AssertionError('new ON/empty-time handling differs from archived 15-minute input')
    meta = dict(house=path.stem, source=str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        source_sha256=digest(path), source_rows=rows, messages=dict(messages),
        out_of_order_rows=bad_order, on_events=len(events), source_first_on=events[0][0].isoformat(),
        source_last_on=events[-1][0].isoformat(), origin=origin.isoformat(), T=len(masks),
        bin_minutes=1, time_zone='Unspecified in source; recorded local civil timestamps, no UTC/DST inference.',
        dictionary=mapping, pilot_minutes=pilot_minutes, segments=segments,
        legacy_15min_exact=legacy_equal, legacy_15min_sha256=digest(coarse_path),
        all_masks_sha256=digest(folder / 'all.npy'))
    write_json(folder / 'metadata.json', meta)
    return meta


def settings(cfg):
    base = cfg['base']
    result = {key(base): base}
    for name, values in cfg['sensitivity'].items():
        for value in values:
            p = base | (dict(min_lag=value[0], max_lag=value[1]) if name == 'lag' else {name: value})
            result[key(p)] = p
    return list(result.values())


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    if cfg.get('support_semantics') != 'antecedent-window-v2':
        raise ValueError('Use a current-definition EX-4 config; legacy runs retain their frozen sources')
    folder, manifest = freeze(run_id, cfg, config_path)
    data_root = ROOT / cfg['prepared_data']
    sources = {h: json.loads((data_root / h / 'metadata.json').read_text()) for h in cfg['houses']}
    for h, meta in sources.items():
        assert digest(ROOT / meta['source']) == meta['source_sha256']
        assert digest(data_root / h / 'all.npy') == meta['all_masks_sha256']
        for name, source in meta['segments'].items():
            original = Path(source['path'])
            assert digest(original) == source['sha256']
            target = folder / 'inputs' / h / original.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, target)
            source['path'] = str(target.resolve())
        shutil.copy2(data_root / h / 'all.npy', folder / 'inputs' / h / 'all.npy')
    jobs = [dict(house=h, params=p | dict(max_length=None), repeat=r)
            for h in cfg['houses'] for p in settings(cfg) for r in range(cfg['repetitions'])]
    random.Random(cfg['order_seed']).shuffle(jobs)
    manifest.update(data=sources, execution_order=jobs,
                    support_semantics=cfg['support_semantics'], execution_status='running')
    write_json(folder / 'manifest.json', manifest)
    outputs = folder / 'outputs'; outputs.mkdir()
    references, records = {}, []
    for index, job in enumerate(jobs):
        source = sources[job['house']]['segments'][cfg['segment']]
        assert digest(source['path']) == source['sha256']
        group = key(dict(input=source['sha256'], params=job['params']))
        for attempt in range(3):
            trial = folder / 'trials' / key(job) / str(attempt)
            trial.mkdir(parents=True)
            worker_cfg = dict(input=source['path'], params=job['params'], method='full')
            write_json(trial / 'config.json', worker_cfg)
            output = trial / 'patterns.jsonl'
            measurement = execute([folder / 'worker', trial / 'config.json', output], trial,
                cfg['timeout_seconds'], cfg['memory_limit_bytes'], threads=1)
            if measurement['status'] == 'ok':
                if measurement['metrics_enabled'] or measurement['input_length'] != source['T']:
                    raise RuntimeError('Unexpected worker build or input length')
                measurement['kernel_peak_rss_bytes'] = measurement.get('peak_rss_bytes')
                measurement['peak_rss_bytes'] = max(measurement.get('peak_rss_bytes') or 0,
                    measurement.get('sampled_peak_tree_rss_bytes') or 0)
            drift = (datetime.now(timezone.utc) - datetime.fromisoformat(measurement['started_at'])).total_seconds() - measurement['wall_seconds']
            record = dict(job=job, input_sha256=source['sha256'], equality_group=group,
                          measurement_valid=abs(drift) <= 5, clock_difference_seconds=drift, **measurement)
            if measurement['status'] == 'ok':
                checksum, equal = archive_exact(output, outputs, group, references)
                record.update(output_sha256=checksum, exact_output_equal=equal)
                if not equal: record['status'] = 'invalid_output'
            with (folder / 'records.jsonl').open('a') as stream:
                stream.write(json.dumps(record) + '\n')
            records.append(record)
            print(index + 1, '/', len(jobs), job, record['status'], record.get('mining_seconds'), flush=True)
            if record['status'] in {'error', 'invalid_output'}:
                raise RuntimeError(f'failed trial: {trial}')
            if record['measurement_valid']: break
        else:
            raise RuntimeError('three clock discontinuities')
    manifest.update(execution_status='completed', finished_at=datetime.now(timezone.utc).isoformat(),
                    records_sha256=digest(folder / 'records.jsonl'))
    write_json(folder / 'manifest.json', manifest)
    publish_metadata(folder, ['manifest.json', 'records.jsonl'])
    print('Completed', run_id, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    prepare = sub.add_parser('prepare'); prepare.add_argument('--run-id', required=True)
    run_parser = sub.add_parser('run'); run_parser.add_argument('--run-id', required=True)
    run_parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id or not args.run_id.startswith('iccde-'):
        parser.error('run-id must be a single name beginning iccde-')
    if args.action == 'prepare':
        root = ROOT / 'runs' / args.run_id
        root.mkdir(parents=True, exist_ok=False)
        for house in ['hh113', 'mv001']:
            print(json.dumps(prepare_house(ROOT / 'dataset/casas/labeled_data/labeled' / f'{house}.csv', root / house), indent=2), flush=True)
    else:
        with (ROOT / 'runs' / f'.{args.run_id}.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for sig in (signal.SIGINT, signal.SIGTERM):
                signal.signal(sig, cancel_trial)
            run(args.config.resolve(), args.run_id)


if __name__ == '__main__':
    main()
