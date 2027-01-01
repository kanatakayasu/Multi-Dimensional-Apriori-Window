"""Serial independent-process trials, frozen provenance and exact output checks."""
from __future__ import annotations

from datetime import datetime, timezone
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess

from experiments.common import digest, write_json
from experiments.thesis.runtime import execute
from experiments.taimma.generate import generate, write_input

ROOT = Path(__file__).resolve().parents[2]


def key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:20]


def conditions(cfg, pilot=False):
    rows = []
    base = cfg['base']
    def add(stage, name, values, profile, variant, ordinary='full', axes=None):
        source = dict(T=values['T'], N=values['N'], profile=profile)
        params = dict(window_span=values['W'], threshold=values['theta'],
                      min_lag=values['min_lag'], max_lag=values['max_lag'], max_length=None)
        rows.append(dict(id=f'{stage.lower()}-{name}-{variant}-{ordinary}', stage=stage,
                         source=source, params=params, variant=variant,
                         ordinary_variant=ordinary, axes=axes or []))
    ex3_base = base | {'T': cfg['ex3'].get('T', base['T'])}
    for profile in cfg['ex3']['profiles'] + [cfg['ex3']['frequency_control']]:
        for variant in cfg['ex3']['variants']:
            add('EX-3', profile, ex3_base, profile, variant)
        if profile in cfg['ex3']['profiles']:
            for ordinary in cfg['ex3']['ordinary_variants']:
                add('EX-3', profile, ex3_base, profile, 'full', ordinary)
    unique = {}
    for axis, values in cfg['ex4']['axes'].items():
        for value in values:
            setting = base | {axis: value}
            if axis == 'min_lag':
                setting['max_lag'] = 24
            code = key(setting)
            if code not in unique:
                unique[code] = [setting, []]
            unique[code][1].append(dict(axis=axis, value=value))
    for code, (setting, axes) in unique.items():
        for variant in cfg['ex4']['variants']:
            add('EX-4', code, setting, 'localized', variant, axes=axes)
    if pilot:
        rows = [row for row in rows if row['stage'] == 'EX-3' or any(
            (axis['axis'], axis['value']) in {('T', 1000000), ('N', 96), ('W', 240), ('theta', 5)}
            for axis in row['axes'])]
    return rows


def command(args):
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else proc.stderr.strip()


def source_paths():
    paths = [ROOT / 'experiments/configs/taimma2027.json',
             ROOT / 'experiments/run/taimma_experiments.py',
             ROOT / 'experiments/thesis/runtime.py', ROOT / 'experiments/common.py',
             ROOT / 'experiments/run/thesis_ablation.py']
    for name in ['apriori_window_pair', 'apriori_window_1d']:
        paths += [ROOT / name / 'Cargo.toml', ROOT / name / 'Cargo.lock']
        paths += sorted((ROOT / name / 'src').rglob('*.rs'))
        paths += sorted((ROOT / name / 'tests').rglob('*.rs'))
    paths += sorted((ROOT / 'apriori_window_pair/python').rglob('*.py'))
    # Reporting can be edited during measurement; the mining/generation/runner
    # sources are frozen and checked before a resumed run.
    paths += [ROOT / 'experiments/taimma' / name for name in ('generate.py', 'runner.py')]
    return paths


def archive_exact(path, folder, group, references):
    """Archive full bytes; compare with the first complete output of this group."""
    checksum = digest(path)
    target = folder / f'{checksum}.jsonl.gz'
    old = references.get(group)
    if old is not None and old != checksum:
        # Preserve the discrepant output too, so a failed equality check is reviewable.
        equal = False
    else:
        equal = True
    if target.exists():
        with path.open('rb') as actual, gzip.open(target, 'rb') as expected:
            while True:
                chunk = actual.read(1 << 20)
                if chunk != expected.read(1 << 20):
                    raise RuntimeError('archive bytes differ despite the same SHA-256')
                if not chunk:
                    break
    else:
        with path.open('rb') as source, target.open('wb') as raw:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as out:
                shutil.copyfileobj(source, out)
    references.setdefault(group, checksum)
    path.unlink()
    return checksum, equal


def frequency_controls(inputs, T, N, seeds):
    """Audit the optional shuffled control without requiring it in every suite."""
    controls = []
    for seed in seeds:
        shuffled = inputs.get(key(dict(T=T, N=N, profile='shuffled', seed=seed)))
        if shuffled is None:
            continue
        original = inputs[key(dict(T=T, N=N, profile='localized', seed=seed))]
        equal = all(original[k] == shuffled[k] for k in ('item_counts', 'basket_size_histogram'))
        if not equal:
            raise RuntimeError('frequency control did not preserve marginals')
        controls.append(dict(seed=seed, exact_item_counts_and_basket_sizes=True))
    return controls


def run(cfg, run_id, pilot=False, resume=False, *, condition_rows=None,
        build_root='runs/taimma-build', run_prefix='taimma-', extra_sources=(),
        ablation_key='ex3', strict=False):
    if Path(run_id).name != run_id or not run_id.startswith(run_prefix):
        raise ValueError(f'run-id must be a single name beginning {run_prefix}')
    folder = ROOT / 'runs' / run_id
    if folder.exists() and not resume:
        raise FileExistsError(f'{folder}; use a new ID or --resume')
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / 'manifest.json'
    sources = {str(path.relative_to(ROOT)): digest(path) for path in source_paths() + list(extra_sources)}
    rows = conditions(cfg, pilot) if condition_rows is None else condition_rows
    seeds = [cfg['pilot_seed']] if pilot else cfg['seeds']
    repetitions = 1 if pilot else cfg['repetitions']
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if (manifest['sources'] != sources or manifest['config'] != cfg or manifest['pilot'] != pilot
                or manifest['conditions'] != rows):
            raise RuntimeError('frozen source/config changed; resume requires identical sources')
        for mode, meta in manifest['binaries'].items():
            if digest(folder / 'bin' / mode) != meta['sha256']:
                raise RuntimeError('frozen binary changed')
    else:
        (folder / 'bin').mkdir()
        binaries = {}
        for mode in ('timing', 'metrics'):
            original = ROOT / build_root / mode / 'release/taimma_worker'
            shutil.copy2(original, folder / 'bin' / mode)
            binaries[mode] = dict(sha256=digest(original), source=str(original.relative_to(ROOT)))
        for rel in sources:
            target = folder / 'source' / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, target)
        (folder / 'working-tree.patch').write_text(command(['git', 'diff', 'HEAD', '--binary']))
        manifest = dict(run_id=run_id, created_at=datetime.now(timezone.utc).isoformat(),
            pilot=pilot, config=cfg, conditions=rows, sources=sources, binaries=binaries,
            git_head=command(['git', 'rev-parse', 'HEAD']), git_status=command(['git', 'status', '--short']),
            environment=dict(platform=platform.platform(), python=platform.python_version(),
                numpy=importlib.metadata.version('numpy'),
                matplotlib=importlib.metadata.version('matplotlib'),
                rustc=command(['rustc', '-Vv']), cargo=command(['cargo', '-V']),
                cpu=command(['sysctl', '-n', 'machdep.cpu.brand_string']) if platform.system() == 'Darwin' else platform.processor(),
                memory=command(['sysctl', '-n', 'hw.memsize']) if platform.system() == 'Darwin' else None,
                cpus=os.cpu_count(), threads=1,
                cache_policy='No cache flush, no hidden warmup. Inputs generated before measurement; all process orders randomized.'))
        write_json(manifest_path, manifest)
    inputs = {}
    input_dir = folder / 'inputs'
    input_dir.mkdir(exist_ok=True)
    for row in rows:
        for seed in seeds:
            spec = row['source'] | dict(seed=seed)
            ident = key(spec)
            if ident in inputs:
                continue
            target = input_dir / f'{ident}.txt'
            meta_path = target.with_suffix('.json')
            if not target.exists():
                data = generate(spec['T'], spec['N'], seed, spec['profile'], spec.get('planted_lag', (1, 12)))
                stats = write_input(target, data)
                del data
                write_json(meta_path, spec | stats | dict(sha256=digest(target)))
                print(f'input {spec}: {stats["occurrences"]} occurrences', flush=True)
            meta = json.loads(meta_path.read_text())
            if digest(target) != meta['sha256']:
                raise RuntimeError('input checksum mismatch')
            inputs[ident] = meta | dict(path=str(target))
    # Audit the optional control before executing any condition.
    controls = frequency_controls(inputs, cfg[ablation_key].get('T', cfg['base']['T']),
                                  cfg['base']['N'], seeds)
    manifest['inputs'] = inputs
    manifest['frequency_controls'] = controls
    jobs = []
    for row in rows:
        for seed in seeds:
            for mode in ('timing', 'metrics'):
                for repeat in range(repetitions if mode == 'timing' else 1):
                    jobs.append(dict(condition=row['id'], seed=seed, mode=mode, repeat=repeat))
    random.Random(cfg['order_seed']).shuffle(jobs)
    manifest['execution_order'] = jobs
    write_json(manifest_path, manifest)
    records_path = folder / 'records.jsonl'
    records = [json.loads(line) for line in records_path.read_text().splitlines()] if records_path.exists() else []
    done = {key(record['job']) for record in records}
    refs = {}
    for record in records:
        if record['status'] == 'ok':
            refs[record['equality_group']] = record['output_sha256']
            if record.get('ordinary_sha256'):
                refs[record['ordinary_group']] = record['ordinary_sha256']
    outputs = folder / 'outputs'
    outputs.mkdir(exist_ok=True)
    indexed = {row['id']: row for row in rows}
    for position, job in enumerate(jobs):
        if key(job) in done:
            continue
        row = indexed[job['condition']]
        source_key = key(row['source'] | dict(seed=job['seed']))
        source = inputs[source_key]
        trial_dir = folder / 'trials' / key(job)
        if trial_dir.exists():
            # Preserve any interrupted attempt before retrying an unrecorded job.
            attempt = trial_dir.with_name(trial_dir.name + '-interrupted-' +
                datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f'))
            trial_dir.rename(attempt)
        trial_dir.mkdir(parents=True, exist_ok=True)
        worker_cfg = dict(input=source['path'], params=row['params'], options=dict(
            variant=row['variant'], ordinary_variant=row['ordinary_variant']))
        write_json(trial_dir / 'config.json', worker_cfg)
        output = trial_dir / 'patterns.jsonl'
        measurement = execute([folder / 'bin' / job['mode'], trial_dir / 'config.json', output],
                              trial_dir, cfg['timeout_seconds'], cfg['memory_limit_bytes'], threads=1)
        if strict:
            # Kernel high-water mark catches short peaks; sampled simultaneous
            # process-tree sum includes the measurement wrapper. Keep both.
            measurement['kernel_peak_rss_bytes'] = measurement.get('peak_rss_bytes')
            measurement['peak_rss_bytes'] = max(measurement.get('peak_rss_bytes') or 0,
                measurement.get('sampled_peak_tree_rss_bytes') or 0)
        equality_group = key(dict(input=source['sha256'], params=row['params']))
        record = dict(job=job, stage=row['stage'], equality_group=equality_group,
                      input_sha256=source['sha256'], worker_config_sha256=digest(trial_dir / 'config.json'),
                      **measurement)
        if record['status'] == 'ok':
            checksum, equal = archive_exact(output, outputs, equality_group, refs)
            record.update(output_sha256=checksum, exact_output_equal=equal)
            if not equal or record['metrics_enabled'] != (job['mode'] == 'metrics'):
                record['status'] = 'invalid_output'
            if job['mode'] == 'metrics':
                ordinary = output.with_suffix('.ordinary.jsonl')
                # Compare all ordinary solvers on the complete left index.
                ordinary_group = 'ordinary-' + key(dict(input=source['sha256'],
                    W=row['params']['window_span'], theta=row['params']['threshold'], cap=None))
                if row['variant'] in ('full', 'left-only', 'start-scan'):
                    checksum, equal = archive_exact(ordinary, outputs, ordinary_group, refs)
                    record.update(ordinary_sha256=checksum, ordinary_group=ordinary_group, ordinary_equal=equal)
                    if not equal:
                        record['status'] = 'invalid_output'
                else:
                    if ordinary.stat().st_size:
                        record['status'] = 'invalid_output'
                    ordinary.unlink()
                if strict:
                    counters = record['metrics']['counters']
                    starts = counters.get('candidate_starts', 0)
                    unit_scan = row['variant'] in ('start-scan', 'no-interval-no-skip')
                    evaluated = (counters.get('start_evaluations', 0) if unit_scan else
                                 counters.get('stride_evaluations', 0) + counters.get('stride_skipped_starts', 0))
                    record['counter_invariants_ok'] = (evaluated == starts and
                        (not unit_scan or counters.get('stride_evaluations', 0) == 0) and
                        (row['variant'] not in ('no-interval', 'no-interval-no-skip', 'parent-only') or
                         record['prepass_seconds'] == 0))
                    if not record['counter_invariants_ok']:
                        record['status'] = 'invalid_output'
        with records_path.open('a') as log:
            log.write(json.dumps(record, allow_nan=False) + '\n')
            log.flush()
            os.fsync(log.fileno())
        records.append(record)
        print(f'{position+1}/{len(jobs)} {job["mode"]} {row["id"]} seed={job["seed"]} '
              f'{record["status"]} {record.get("mining_seconds", 0):.4f}s', flush=True)
        if strict and record['status'] in ('invalid_output', 'error'):
            raise RuntimeError(f'correctness/execution failure in {trial_dir}; preserved for inspection')
    manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
    manifest['records_sha256'] = digest(records_path)
    manifest['completed_records'] = len(records)
    write_json(manifest_path, manifest)
    return folder
