"""EX-1: full-task pattern F1, native baseline grids and labelled definitions.

No external runtime comparison. Baseline mining never receives the proposed GT.
CP/FITI threshold sweeps reuse their unthresholded native-definition records;
selection uses only their own support/periodicity, never local window density.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from fractions import Fraction
import gzip
from itertools import combinations, product
import json
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np

from apriori_window_pair.python.common import RangeParameters, make_record, sort_records
from experiments.iccde.common import ROOT, freeze
from experiments.iccde.cpgrowth_reference import mine as cp_mine
from experiments.iccde.fiti_reference import mine as fiti_mine
from experiments.thesis.runtime import digest, write_json

JAVA = Path('/opt/homebrew/opt/openjdk/bin/java')
PREPARED = ROOT / 'runs/iccde-baseline-review-20261203'
METHODS = ['POERMH', 'POERM', 'EMMA', 'MIPER',
           'CP-growth-definition-reference', 'FITI-definition-reference']


def generate_case(cfg, profile, seed, bounds):
    rng = np.random.default_rng(seed)
    data = [set(np.flatnonzero(rng.random(cfg['N']) < cfg['background_probability']) + 1)
            for _ in range(cfg['T'])]
    planted = []
    shift = int(rng.integers(-2, 3))

    def plant(left, right, times):
        for k, t in enumerate(times):
            lag = bounds[0] + k % (bounds[1] - bounds[0] + 1)
            t = int(t + shift)
            data[t].update(left)
            data[t + lag].update(right)
            planted.append(dict(left=left, right=right, t=t, u=t + lag))

    if profile == 'shared_consequent':
        for left, right, first in [([1, 2], [3, 4], 35), ([5], [6], 107)]:
            groups = (8 + bounds[1] - 1) // bounds[1]
            for k in range(groups):
                u = first + shift + 4 * k
                data[u].update(right)
                for lag in range(bounds[0], bounds[1] + 1):
                    data[u - lag].update(left)
                    planted.append(dict(left=left, right=right, t=u-lag, u=u))
    else:
        plant([1, 2], [3, 4], range(32, 64, 4))
        plant([5], [6], range(8, 256, 32) if profile == 'mixed' else range(104, 136, 4))
        if profile == 'two_bursts':
            plant([1, 2], [3, 4], range(160, 192, 4))
            plant([5], [6], range(208, 240, 4))
        elif profile not in ('single_burst', 'mixed'):
            raise ValueError(profile)
    baskets = [sorted(map(int, b)) for b in data]
    # Record actual full-series counts: background may add incidental matches.
    counts = {}
    for left, right in [([1, 2], [3, 4]), ([5], [6])]:
        counts[str((left, right))] = sum(set(left) <= b and any(
            set(right) <= data[u] for u in range(t+bounds[0], min(t+bounds[1]+1, len(data))))
            for t, b in enumerate(data))
    return baskets, dict(planted=planted, shift=shift, actual_global_head_counts=counts,
                        nonempty_timestamps=sum(bool(b) for b in baskets))


def direct_ground_truth(baskets, params):
    """Vectorized complete Cartesian enumeration, without Apriori/stride pruning.

    Independently evaluate containment at every timestamp, existential witnesses
    at every allowed lag, then every original window (including truncated tails).
    Prefix sums only batch the direct window sums, not the mining search.
    """
    items = sorted(set().union(*map(set, baskets)))
    subsets = [tuple(s) for n in range(1, len(items)+1) for s in combinations(items, n)]
    if not subsets or not baskets:
        return []
    data = list(map(set, baskets))
    present = np.array([[set(s) <= b for b in data] for s in subsets], dtype=bool)
    later = np.zeros_like(present)
    T = len(data)
    for g in range(params.min_lag, min(params.max_lag, T-1)+1):
        later[:, :T-g] |= present[:, g:]
    matches = present[:, None, :] & later[None, :, :]
    prefix = np.pad(np.cumsum(matches, axis=2, dtype=np.int32), ((0, 0), (0, 0), (1, 0)))
    starts = np.arange(T)
    support = prefix[:, :, np.minimum(starts+params.window_span+1, T)] - prefix[:, :, starts]
    rows = []
    for i, left in enumerate(subsets):
        for j, right in enumerate(subsets):
            selected = np.flatnonzero(support[i, j] >= params.threshold).tolist()
            if selected:
                rows.append(make_record(left, right, params, selected))
    return sort_records(rows)


def pattern_set(rows):
    return {(tuple(sorted(r['left'])), tuple(sorted(r['right']))) for r in rows}


def encode(patterns):
    return [dict(left=list(x), right=list(y)) for x, y in sorted(patterns)]


def score(predicted, expected):
    tp, fp, fn = len(predicted & expected), len(predicted-expected), len(expected-predicted)
    f = Fraction(2*tp, 2*tp+fp+fn) if tp+fp+fn else Fraction(1)
    return dict(tp=tp, fp=fp, fn=fn, f1=float(f), f1_exact=str(f),
                precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,
                predicted_count=len(predicted), ground_truth_count=len(expected))


def parse_native(method, text, bounds):
    result = set()
    for line in text.splitlines():
        if not line or line.startswith('@') or line.startswith('Rule|'):
            continue
        if method in ('POERMH', 'POERM'):
            match = re.fullmatch(r'\s*([\d ]+)\s*==>\s*([\d ]+)\s+#SUP:.*', line)
            if not match:
                raise ValueError(f'Unrecognized {method} record: {line}')
            result.add(tuple(tuple(sorted(map(int, s.split()))) for s in match.groups()))
        elif method == 'EMMA':
            body, _ = line.split('#SUP:', 1)
            groups = [tuple(sorted(map(int, s.split()))) for s in body.split('-1') if s.strip()]
            if len(groups) == 2:
                result.add(tuple(groups))
        elif method == 'MIPER':
            rule, spans, _, _ = line.split('|')
            left, right = rule.split('->')
            gaps = json.loads(spans)
            # Long serial rules are not decomposed into simultaneous itemsets.
            if left.isdigit() and right.isdigit() and len(gaps) == 1 and bounds[0] <= gaps[0] <= bounds[1]:
                result.add(((int(left),), (int(right),)))
        else:
            raise ValueError(method)
    return result


def project_tags(rows, bounds):
    result = set()
    for row in rows:
        groups = {}
        for tag in row['items']:
            groups.setdefault(tag['offset'], []).append(tag['item'])
        offsets = sorted(groups)
        if len(offsets) == 2 and offsets[0] == 0 and bounds[0] <= offsets[1] <= bounds[1]:
            result.add((tuple(sorted(groups[0])), tuple(sorted(groups[offsets[1]]))))
    return result


def cp_select(rows, min_ps, min_rec):
    return [r for r in rows if sum(p['support'] >= min_ps for p in r['periodic_intervals']) >= min_rec]


def store_gzip(path, value):
    with gzip.open(path, 'wt', encoding='utf8') as f:
        json.dump(value, f, ensure_ascii=False, separators=(',', ':'))


def prepare_java(folder):
    original = PREPARED / 'prepared'
    for name in ('spmf-classes', 'miper-classes'):
        shutil.copytree(original / name, folder / name)
    shutil.copy2(PREPARED / 'miper-src/lib/commons-lang-2.4.jar', folder / 'commons-lang-2.4.jar')
    classes = folder / 'grid-classes'
    classes.mkdir()
    source = ROOT / 'experiments/iccde/java/NativeGrid.java'
    subprocess.run([JAVA.with_name('javac'), '-d', classes, source], check=True)
    return ':'.join(str(folder / x) for x in ('grid-classes', 'spmf-classes', 'miper-classes', 'commons-lang-2.4.jar'))


def native_grid(case, method, cfg, bounds, classpath):
    folder = case / method
    folder.mkdir()
    grid = [dict(min_support=m, min_confidence=c) for m in cfg['support_grid']
            for c in ([1.0] if method == 'EMMA' else cfg['confidence_grid'])]
    lines = []
    for i, setting in enumerate(grid):
        out = folder / f'{i:03}.txt'
        if method == 'MIPER':
            args = [case/'miper.txt', setting['min_support'], 1, setting['min_confidence'],
                    bounds[1], 1, cfg['T'], out]
        else:
            args = [method, case/'spmf.txt', out, setting['min_support'], setting['min_confidence'], bounds[1]]
        lines.append('\t'.join(map(str, [i, *args])))
    (folder/'jobs.tsv').write_text('\n'.join(lines)+'\n')
    command = [str(JAVA), '-Xmx4g', '-XX:ActiveProcessorCount=1', '-cp', classpath, 'NativeGrid',
               'run.RunPRU' if method == 'MIPER' else 'SpmfNative', str(folder/'jobs.tsv'), str(folder/'completed.txt')]
    write_json(folder/'invocation.json', dict(command=command, grid=grid, timeout=cfg['java_timeout_seconds']))
    with (folder/'stdout.txt').open('w') as stdout, (folder/'stderr.txt').open('w') as stderr:
        try:
            p = subprocess.run(command, stdout=stdout, stderr=stderr, timeout=cfg['java_timeout_seconds'])
            state = 'ok' if p.returncode == 0 else 'error'
        except subprocess.TimeoutExpired:
            state = 'timeout'
    completed = set((folder/'completed.txt').read_text().splitlines()) if (folder/'completed.txt').exists() else set()
    for i, setting in enumerate(grid):
        out = folder/f'{i:03}.txt'
        if str(i) in completed and out.exists():
            try:
                predicted = parse_native(method, out.read_text(), bounds)
                yield i, setting, 'ok', predicted, str(out.relative_to(case)), digest(out)
            except (ValueError, TypeError) as error:
                write_json(folder/f'{i:03}.parse-error.json', dict(error=str(error)))
                yield i, setting, 'invalid_output', None, str(out.relative_to(case)), digest(out)
        else:
            yield i, setting, state if state != 'ok' else 'missing_output', None, None, None


def reference_grid(case, method, cfg, bounds, baskets):
    folder = case/method
    folder.mkdir()
    i = 0
    if method == 'CP-growth-definition-reference':
        for per in cfg['per_grid']:
            rows = cp_mine(baskets, bounds[1]+1, per, 1, 1)
            raw = folder/f'per-{per}.json.gz'
            store_gzip(raw, rows)
            sha = digest(raw)
            for m, rec in product(cfg['support_grid'], cfg['min_rec_grid']):
                yield i, dict(per=per, min_ps=m, min_rec=rec), 'ok', project_tags(cp_select(rows, m, rec), bounds), str(raw.relative_to(case)), sha
                i += 1
    else:
        denominator = sum(bool(b) for b in baskets)
        rows = fiti_mine(baskets, bounds[1]+1, Fraction(1, denominator)) if denominator else []
        raw = folder/'all-frequent-count-1.json.gz'
        store_gzip(raw, rows)
        sha = digest(raw)
        for m in cfg['support_grid']:
            if m > denominator:
                continue
            selected = [r for r in rows if r['support_count'] >= m]
            yield i, dict(min_support=str(Fraction(m, denominator)), min_support_count=m,
                          support_denominator=denominator), 'ok', project_tags(selected, bounds), str(raw.relative_to(case)), sha
            i += 1


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    folder, manifest = freeze(run_id, cfg, config_path.resolve())
    # Freeze third-party binaries, provenance, and our two Java entry points.
    classpath = prepare_java(folder)
    for name in ('SpmfNative.java', 'NativeGrid.java'):
        shutil.copy2(ROOT/'experiments/iccde/java'/name, folder/name)
    shutil.copy2(ROOT/'paper/ICCDE2027/research/ex1_baseline_sources.json', folder/'baseline_sources.json')
    manifest['java_artifacts'] = {str(p.relative_to(folder)): digest(p)
        for p in folder.rglob('*') if p.suffix in ('.class', '.jar', '.java')}
    manifest['grid_policy'] = 'Maximum F1 per case/method, ties retain declared first grid order; no held-out inference.'
    manifest['reference_optimization'] = 'CP: per-specific minPS=1/minRec=1 output, exact interval support/recurrence filtering. FITI: count>=1 output, exact support filtering. No local density filtering.'
    manifest['cases'] = []
    write_json(folder/'manifest.json', manifest)
    summaries = []
    for profile, bounds, seed in product(cfg['profiles'], cfg['lag_ranges'], cfg['seeds']):
        name = f'{profile}-lag{bounds[0]}-{bounds[1]}-s{seed}'
        case = folder/name
        case.mkdir()
        baskets, details = generate_case(cfg, profile, seed, bounds)
        params = RangeParameters(cfg['W'], cfg['theta'], *bounds)
        write_json(case/'input.json', dict(baskets=baskets, params=asdict(params), **details))
        (case/'spmf.txt').write_text(''.join(' '.join(map(str,b))+f'|{t+1}\n' for t,b in enumerate(baskets) if b))
        (case/'miper.txt').write_text(''.join(' '.join(map(str,b))+'\n' for b in baskets))
        expected = direct_ground_truth(baskets, params)
        write_json(case/'ground-truth.json', expected)
        proc = subprocess.run([folder/'worker', '--check'], input=json.dumps(dict(baskets=baskets,
            params=asdict(params), skip_comparators=True))+'\n', capture_output=True, text=True, check=True, timeout=120)
        checked = json.loads(proc.stdout)
        write_json(case/'proposed-output.json', checked)
        assert all(r == expected for r in checked['variants'].values()), f'exact output mismatch: {name}'
        gt = pattern_set(expected)
        base = dict(case=name, profile=profile, lag_range=bounds, seed=seed, ground_truth_count=len(gt))
        summaries.append(base | dict(method='Lagged Apriori-Window', status='complete', **score(gt, gt),
                                     complete_output_equal=True, checked_variants=list(checked['variants'])))
        print(f'{name}: GT={len(gt)}; all proposed outputs equal', flush=True)
        records = []
        for method in METHODS:
            rows = (native_grid(case, method, cfg, bounds, classpath) if method in METHODS[:4]
                    else reference_grid(case, method, cfg, bounds, baskets))
            method_records = []
            with (case/f'{method}.grid.jsonl').open('w') as log:
                for idx, parameters, status, predicted, raw_path, raw_sha in rows:
                    row = dict(method=method, grid_index=idx, parameters=parameters, status=status,
                               raw_path=raw_path, raw_sha256=raw_sha)
                    if status == 'ok':
                        row.update(score(predicted, gt), predicted=encode(predicted))
                    log.write(json.dumps(row, ensure_ascii=False)+'\n')
                    log.flush()
                    method_records.append(row)
            ok = [r for r in method_records if r['status'] == 'ok']
            best = max(ok, key=lambda r: Fraction(r['f1_exact'])) if ok else None
            complete = len(ok) == len(method_records) and bool(ok)
            summary = base | dict(method=method, status='complete' if complete else 'incomplete',
                grid_trials=len(method_records), successful_trials=len(ok),
                f1=best['f1'] if best else None, f1_exact=best['f1_exact'] if best else None,
                best_grid_index=best['grid_index'] if best else None,
                best_parameters=best['parameters'] if best else None,
                tie_indices=[r['grid_index'] for r in ok if r['f1_exact'] == best['f1_exact']] if best else [])
            if best:
                summary.update({k:best[k] for k in ('tp','fp','fn','predicted_count','precision','recall')})
                write_json(case/f'{method}.best.json', best)
            summaries.append(summary)
            print(f'  {method}: {summary["status"]}, best F1={summary["f1"]}, {len(ok)}/{len(method_records)} settings', flush=True)
            records.extend(method_records)
        with (folder/'records.jsonl').open('a') as out:
            for row in summaries[-(len(METHODS)+1):]:
                out.write(json.dumps(row, ensure_ascii=False)+'\n')
        manifest['cases'].append(dict(name=name, profile=profile, seed=seed, lag_range=bounds,
            input_sha256=digest(case/'input.json'), gt_sha256=digest(case/'ground-truth.json'),
            proposed_sha256=digest(case/'proposed-output.json'),
            grids={m:digest(case/f'{m}.grid.jsonl') for m in METHODS}))
        write_json(folder/'manifest.json', manifest)
    manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
    manifest['records_sha256'] = digest(folder/'records.jsonl')
    write_json(folder/'manifest.json', manifest)
    write_json(folder/'report.json', dict(run_id=run_id, cases=len(manifest['cases']), results=summaries,
               all_grids_complete=all(r['status']=='complete' for r in summaries)))
    print(f'EX-1 complete: {folder}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT/'experiments/configs/iccde2027_review_ex1.json')
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    run(args.config, args.run_id)
