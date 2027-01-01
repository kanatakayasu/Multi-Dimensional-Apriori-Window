"""Replace timing trials overlapping a declared external workload, keeping all originals.

Run only after the original runner exits:
python3 -m experiments.taimma.remeasure taimma-RUN
"""
from __future__ import annotations

from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import random
import shutil
import signal
import sys

from experiments.run.taimma_experiments import cancel_trial
from experiments.common import digest, write_json
from experiments.thesis.runtime import execute
from experiments.taimma.runner import ROOT, archive_exact, key


def overlaps(record, interval, ended_epoch=None):
    if record['job']['mode'] != 'timing':
        return False
    start = datetime.fromisoformat(record['started_at']).timestamp()
    end = ended_epoch if ended_epoch is not None else start + record['wall_seconds']
    return start <= interval['end_epoch'] and end >= interval['start_epoch']


def select_records(originals, replacements):
    by_job = {key(r['job']): r for r in replacements}
    if len(by_job) != len(replacements):
        raise ValueError('duplicate replacement job')
    expected = {key(r['job']) for r in originals}
    if not by_job.keys() <= expected:
        raise ValueError('replacement job is outside the original run')
    return [by_job.get(key(r['job']), r) for r in originals]


def selection_reasons(record, interval, ended_epoch):
    if record['job']['mode'] != 'timing':
        return []
    reasons = []
    if overlaps(record, interval, ended_epoch):
        reasons.append('manuscript_compile_overlap')
    start = datetime.fromisoformat(record['started_at']).timestamp()
    if abs(ended_epoch - start - record['wall_seconds']) > 5:
        reasons.append('clock_difference_over_5_seconds')
    return reasons


def remeasure(run_id):
    if Path(run_id).name != run_id or not run_id.startswith('taimma-'):
        raise ValueError('invalid run ID')
    folder = ROOT / 'runs' / run_id
    with (ROOT / 'runs' / f'.{run_id}.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, cancel_trial)
        manifest = json.loads((folder / 'manifest.json').read_text())
        if 'finished_at' not in manifest:
            raise RuntimeError('finish the original run before remeasurement')
        for rel, checksum in manifest['sources'].items():
            if digest(ROOT / rel) != checksum:
                raise RuntimeError(f'frozen source changed: {rel}')
        binary = folder / 'bin/timing'
        if digest(binary) != manifest['binaries']['timing']['sha256']:
            raise RuntimeError('frozen timing binary changed')
        interval = json.loads((folder / 'compile_overlap.json').read_text())
        original_path = folder / 'records.jsonl'
        originals = [json.loads(line) for line in original_path.read_text().splitlines()]
        affected = []
        reasons = {}
        for record in originals:
            # File mtime captures completion even if the host suspended and its
            # monotonic clock excluded sleep from wall_seconds.
            meta = folder / 'trials' / key(record['job']) / 'measurement.json'
            why = selection_reasons(record, interval, meta.stat().st_mtime)
            if why:
                affected.append(record)
                reasons[key(record['job'])] = why
        random.Random(manifest['config']['order_seed'] + 1).shuffle(affected)
        ledger = dict(reason=interval, original_records_sha256=digest(original_path),
                      clock_difference_threshold_seconds=5, selection_reasons=reasons,
                      script_sha256=digest(Path(__file__)), replacement_jobs=[r['job'] for r in affected])
        write_json(folder / 'remeasurements.json', ledger)
        shutil.copy2(Path(__file__), folder / 'remeasure_source.py')
        replacement_path = folder / 'replacement_records.jsonl'
        replacement_path.touch(exist_ok=True)
        replacements = ([json.loads(line) for line in replacement_path.read_text().splitlines()]
                        if replacement_path.exists() else [])
        done = {key(r['job']) for r in replacements}
        refs = {r['equality_group']: r['output_sha256'] for r in originals if r['status'] == 'ok'}
        cfg = manifest['config']
        for index, original in enumerate(affected):
            ident = key(original['job'])
            if ident in done:
                continue
            trial = folder / 'replacements' / ident
            if trial.exists():
                trial.rename(trial.with_name(ident + '-interrupted-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')))
            trial.mkdir(parents=True)
            config = trial / 'config.json'
            shutil.copy2(folder / 'trials' / ident / 'config.json', config)
            output = trial / 'patterns.jsonl'
            measured = execute([binary, config, output], trial, cfg['timeout_seconds'], cfg['memory_limit_bytes'], threads=1)
            record = {k: original[k] for k in ('job', 'stage', 'equality_group', 'input_sha256', 'worker_config_sha256')}
            record.update(measured)
            record['remeasured'] = True
            record['replacement_reasons'] = reasons[ident]
            record['clock_difference_seconds'] = ((trial / 'measurement.json').stat().st_mtime -
                datetime.fromisoformat(record['started_at']).timestamp() - record['wall_seconds'])
            if record['status'] == 'ok':
                checksum, equal = archive_exact(output, folder / 'outputs', record['equality_group'], refs)
                record.update(output_sha256=checksum, exact_output_equal=equal)
                if not equal or record['metrics_enabled']:
                    record['status'] = 'invalid_output'
            with replacement_path.open('a') as log:
                log.write(json.dumps(record, allow_nan=False) + '\n')
            replacements.append(record)
            print(f'remeasurement {index+1}/{len(affected)}: {record["status"]} {record["job"]}', flush=True)
        selected = select_records(originals, replacements)
        analysis = folder / 'analysis_records.jsonl'
        with analysis.open('w') as out:
            for record in selected:
                out.write(json.dumps(record, allow_nan=False) + '\n')
        ledger.update(completed_at=datetime.now(timezone.utc).isoformat(),
                      replacement_records_sha256=digest(replacement_path), analysis_records_sha256=digest(analysis))
        write_json(folder / 'remeasurements.json', ledger)
        manifest['remeasurements'] = ledger
        write_json(folder / 'manifest.json', manifest)
        from experiments.taimma.report import report
        report(folder)


if __name__ == '__main__':
    remeasure(sys.argv[1])
