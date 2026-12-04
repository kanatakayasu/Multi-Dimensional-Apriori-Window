"""G-LSP F1 on a common atomic alphabet, with a labelled count-floor diagnostic.

Encode each entire basket as one symbol for BOTH methods. Keep every timestamp.
Compare native G-LSP and G-LSP plus a minimum native occurrence count per period.
The latter is an adaptation, not an undocumented change to the original method.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
from fractions import Fraction
import gzip
from itertools import product
import json
from pathlib import Path
import resource
import shutil
import statistics
import subprocess
import sys
from time import perf_counter, process_time

from apriori_window_pair.python.common import RangeParameters, make_record, sort_records
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.iccde.f1_grid import encode, pattern_set, score, store_gzip
from experiments.iccde.local_f1 import aggregate
from experiments.iccde.local_paper_methods import (
    glsp_procedure_evidence, select_frontiers, threshold_frontiers,
)
from experiments.thesis.runtime import digest, write_json


def atomic_encode(baskets):
    """Lossless renaming, with no subset expansion and no removal of empty times."""
    alphabet = sorted({tuple(sorted(set(b))) for b in baskets if b})
    codes = {basket: i + 1 for i, basket in enumerate(alphabet)}
    encoded = [[codes[tuple(sorted(set(b)))]] if b else [] for b in baskets]
    return encoded, {str(code): list(basket) for basket, code in codes.items()}


def direct_atomic_ground_truth(baskets, params):
    """All possible pairs, all allowed lags, and all original window starts.

    Two distinct symbols cannot occur simultaneously in an atomic basket, so
    only singleton sides have nonzero support. No other candidate is omitted.
    """
    params.validate()
    if any(len(b) > 1 for b in baskets):
        raise ValueError('The common input must contain at most one symbol per timestamp')
    symbols = [b[0] if b else None for b in baskets]
    alphabet = sorted(set(symbols) - {None})
    rows = []
    for x, y in product(alphabet, repeat=2):
        heads = [t for t, symbol in enumerate(symbols) if symbol == x and any(
            symbols[u] == y for u in range(t + params.min_lag,
                                          min(len(symbols), t + params.max_lag + 1)))]
        starts = [s for s in range(len(symbols))
                  if sum(s <= t <= s + params.window_span for t in heads) >= params.threshold]
        if starts:
            rows.append(make_record([x], [y], params, starts))
    return sort_records(rows)


def count_floor(evidence, minimum):
    """Require one candidate period to contain >= minimum native occurrences.

    This does not apply the proposed window test or use its ground truth.
    In particular, separated sparse occurrences may still pass this condition.
    """
    if type(minimum) is not int or minimum < 1:
        raise ValueError('minimum native occurrence count must be a positive integer')
    return [dict(left=r['left'], right=r['right'], windows=windows) for r in evidence
            if (windows := [w for w in r['windows'] if w['count'] >= minimum])]


def decode_evidence(evidence, codebook):
    return [dict(row, left=codebook[str(row['left'][0])],
                 right=codebook[str(row['right'][0])]) for row in evidence]


def evidence_worker(input_path, output_path, mode):
    data = json.loads(input_path.read_text())
    wall, cpu = perf_counter(), process_time()
    evidence = glsp_procedure_evidence(data['baskets'], data['params']['max_lag'], count_mode=mode)
    mining_wall, mining_cpu = perf_counter() - wall, process_time() - cpu
    store_gzip(output_path, evidence)
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps(dict(mining_wall_seconds=mining_wall, mining_cpu_seconds=mining_cpu,
        worker_peak_rss_bytes=usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024),
        retained_evidence_patterns=len(evidence),
        retained_evidence_windows=sum(len(r['windows']) for r in evidence),
        scope='Single isolated Python reconstruction process; includes interpreter RSS. Not an original-algorithm runtime comparison.')))


def verify_integer_selection(evidence, minimum, support, confidence):
    """Independent raw-count selection, without the frontier query index."""
    support, confidence = Fraction(support), Fraction(confidence)
    found = set()
    for row in evidence:
        for w in row['windows']:
            native_support = min(Fraction(w['candidate_count'], w['end'] - w['candidate_start'] + 1),
                                 Fraction(w['count'], w['end'] - w['start'] + 1))
            native_confidence = Fraction(w['count'], w['antecedent_count'])
            if w['count'] >= minimum and native_support >= support and native_confidence >= confidence:
                found.add((tuple(row['left']), tuple(row['right'])))
    return found


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    source = ROOT / 'runs' / cfg['source_input_run']
    previous = json.loads((source / 'manifest.json').read_text())
    assert previous.get('finished_at')
    for key in ['W', 'theta', 'profiles', 'seeds', 'lag_ranges', 'local_support_grid', 'confidence_grid', 'glsp_modes']:
        assert cfg[key] == previous['config'][key], key
    assert cfg['minimum_native_counts'] == [1, cfg['theta']]
    folder, manifest = freeze(run_id, cfg, config_path.resolve())
    manifest['environment']['cache_policy'] = 'Serial F1 diagnostic; no runtime ranking. Isolated evidence processes; query timings exclude evidence construction.'
    manifest['additional_sources'] = {}
    for path in [ROOT / cfg['protocol'], source / 'manifest.json',
                 ROOT / 'experiments/iccde/tests/test_glsp_common_f1.py',
                 ROOT / 'runs/iccde-related-resurvey-20261204/glsp2003.pdf']:
        rel = str(path.relative_to(ROOT))
        dest = folder / 'source' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        manifest['additional_sources'][rel] = digest(path)
    manifest.update(cases=[], author_code_verified=False, lp_tree_reproduced=False)
    write_json(folder / 'manifest.json', manifest)
    results = []
    for old in previous['cases']:
        name = old['name']
        case = folder / name
        case.mkdir()
        original_path = source / name / 'input.json'
        assert digest(original_path) == old['files']['input.json']
        original = json.loads(original_path.read_text())
        baskets, codebook = atomic_encode(original['baskets'])
        params = RangeParameters(**original['params'])
        data = dict(baskets=baskets, params=asdict(params), codebook=codebook,
                    source_input_sha256=digest(original_path))
        write_json(case / 'input.json', data)
        gt_wall = perf_counter()
        expected = direct_atomic_ground_truth(baskets, params)
        gt_wall = perf_counter() - gt_wall
        write_json(case / 'ground-truth.json', expected)
        start = perf_counter()
        proc = subprocess.run([folder / 'worker', '--check'], input=json.dumps(dict(
            baskets=baskets, params=asdict(params), skip_comparators=True)) + '\n',
            capture_output=True, text=True, check=True, timeout=120)
        check_wall = perf_counter() - start
        checked = json.loads(proc.stdout)
        write_json(case / 'proposed-output.json', checked)
        assert checked['variants'] and all(r == expected for r in checked['variants'].values()), name
        gt = pattern_set(expected)
        profile = name.split('-lag')[0]
        base = dict(case=name, profile=profile, lag_range=[params.min_lag, params.max_lag],
                    seed=int(name.rsplit('-s', 1)[1]))
        current = [base | dict(method='Lagged Apriori-Window/common-symbols', status='complete',
                    **score(gt, gt), checked_variants=list(checked['variants']),
                    ground_truth_wall_seconds=gt_wall, all_variants_check_wall_seconds=check_wall)]
        print(f'{name}: common alphabet={len(codebook)}, GT={len(gt)}, all proposed outputs equal', flush=True)
        for mode in cfg['glsp_modes']:
            raw = case / f'G-LSP-{mode}.evidence.json.gz'
            start = perf_counter()
            proc = subprocess.run([sys.executable, '-m', 'experiments.iccde.glsp_common_f1',
                '--evidence-worker', str(case / 'input.json'), str(raw), mode],
                capture_output=True, text=True, check=True, cwd=ROOT, timeout=120)
            costs = json.loads(proc.stdout)
            costs['subprocess_wall_seconds'] = perf_counter() - start
            write_json(case / f'G-LSP-{mode}.costs.json', costs)
            with gzip.open(raw, 'rt') as f:
                evidence = json.load(f)
            raw_sha = digest(raw)
            original_raw = source / name / f'G-LSP-{mode}.evidence.json.gz'
            assert digest(original_raw) == old['files'][original_raw.name]
            with gzip.open(original_raw, 'rt') as f:
                # The G-LSP input semantics are unchanged: only symbol IDs differ.
                assert decode_evidence(evidence, codebook) == json.load(f)
            for minimum in cfg['minimum_native_counts']:
                method = f'G-LSP/common-symbols/mincount{minimum}/{mode}'
                slug = method.replace('/', '-')
                start = perf_counter()
                frontiers = threshold_frontiers(count_floor(evidence, minimum))
                prepare_wall = perf_counter() - start
                trials = []
                with gzip.open(case / f'{slug}.grid.jsonl.gz', 'wt') as out:
                    for idx, (support, confidence) in enumerate(product(
                            cfg['local_support_grid'], cfg['confidence_grid'])):
                        wall, cpu = perf_counter(), process_time()
                        predicted = select_frontiers(frontiers, support, confidence)
                        query_wall, query_cpu = perf_counter() - wall, process_time() - cpu
                        row = dict(grid_index=idx, parameters=dict(local_support=support,
                            confidence=confidence, min_native_count=minimum, count_mode=mode,
                            original_max_duration=params.max_lag + 1), predicted=encode(predicted),
                            raw_path=raw.name, raw_sha256=raw_sha,
                            query_wall_seconds=query_wall, query_cpu_seconds=query_cpu, **score(predicted, gt))
                        out.write(json.dumps(row) + '\n')
                        trials.append(row)
                best = max(trials, key=lambda r: Fraction(r['f1_exact']))
                write_json(case / f'{slug}.best.json', best)
                result = base | dict(method=method, status='complete', grid_trials=len(trials),
                    best_grid_index=best['grid_index'], best_parameters=best['parameters'],
                    tie_indices=[r['grid_index'] for r in trials if r['f1_exact'] == best['f1_exact']],
                    costs_file=f'G-LSP-{mode}.costs.json', frontier_preparation_wall_seconds=prepare_wall)
                result.update({k: best[k] for k in score(set(), set())})
                current.append(result)
                print(f'  {method}: best F1={best["f1"]:.6f} (TP={best["tp"]}, FP={best["fp"]}, FN={best["fn"]})', flush=True)
        results.extend(current)
        with (folder / 'records.jsonl').open('a') as out:
            out.writelines(json.dumps(row) + '\n' for row in current)
        manifest['cases'].append(dict(name=name, files={p.name: digest(p) for p in case.iterdir()}))
        write_json(folder / 'manifest.json', manifest)
    manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
    manifest['records_sha256'] = digest(folder / 'records.jsonl')
    write_json(folder / 'manifest.json', manifest)
    report = dict(run_id=run_id, cases=len(manifest['cases']),
        grid_trials=sum(r.get('grid_trials', 0) for r in results), all_grids_complete=True,
        scope=cfg['scope'], results=results, aggregates=aggregate(results),
        means=[dict(method=method, mean_f1=statistics.mean(r['f1'] for r in results if r['method'] == method))
               for method in dict.fromkeys(r['method'] for r in results)])
    write_json(folder / 'report.json', report)
    publish_metadata(folder, ['manifest.json', 'report.json', 'records.jsonl'])
    print(f'Completed {folder}', flush=True)


def audit_run(run_id):
    if Path(run_id).name != run_id or not run_id.startswith('iccde-'):
        raise ValueError('Invalid run ID')
    folder = ROOT / 'runs' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text())
    report = json.loads((folder / 'report.json').read_text())
    cfg = manifest['config']
    source = ROOT / 'runs' / cfg['source_input_run']
    assert manifest['finished_at'] and report['all_grids_complete']
    for rel, sha in (manifest['sources'] | manifest['additional_sources']).items():
        assert digest(folder / 'source' / rel) == sha, rel
    assert digest(folder / 'worker') == manifest['binary_sha256']
    assert digest(folder / 'records.jsonl') == manifest['records_sha256']
    with (folder / 'records.jsonl').open() as f:
        assert [json.loads(line) for line in f] == report['results']
    n_grids = n_checks = 0
    alphabet_sizes = []
    for case_info in manifest['cases']:
        case = folder / case_info['name']
        for name, sha in case_info['files'].items():
            assert digest(case / name) == sha, name
        data = json.loads((case / 'input.json').read_text())
        original = source / case_info['name'] / 'input.json'
        assert digest(original) == data['source_input_sha256']
        baskets, book = atomic_encode(json.loads(original.read_text())['baskets'])
        assert baskets == data['baskets'] and book == data['codebook']
        alphabet_sizes.append(len(book))
        expected = json.loads((case / 'ground-truth.json').read_text())
        assert expected == direct_atomic_ground_truth(baskets, RangeParameters(**data['params']))
        checked = json.loads((case / 'proposed-output.json').read_text())['variants']
        assert checked and all(rows == expected for rows in checked.values())
        n_checks += len(checked)
        gt = pattern_set(expected)
        results = [r for r in report['results'] if r['case'] == case_info['name']]
        assert len(results) == 1 + len(cfg['glsp_modes']) * len(cfg['minimum_native_counts'])
        for result in results:
            if result['method'].startswith('Lagged'):
                assert all(result[k] == v for k, v in score(gt, gt).items())
                continue
            slug = result['method'].replace('/', '-')
            with gzip.open(case / f'{slug}.grid.jsonl.gz', 'rt') as f:
                trials = [json.loads(line) for line in f]
            assert len(trials) == result['grid_trials'] == len(cfg['local_support_grid']) * len(cfg['confidence_grid'])
            with gzip.open(case / trials[0]['raw_path'], 'rt') as f:
                evidence = json.load(f)
            with gzip.open(source / case_info['name'] / trials[0]['raw_path'], 'rt') as f:
                assert decode_evidence(evidence, book) == json.load(f)
            for idx, row in enumerate(trials):
                p = row['parameters']
                assert row['grid_index'] == idx
                assert row['raw_sha256'] == case_info['files'][row['raw_path']]
                predicted = verify_integer_selection(evidence, p['min_native_count'],
                                                     p['local_support'], p['confidence'])
                assert predicted == pattern_set(row['predicted'])
                assert all(row[k] == v for k, v in score(predicted, gt).items())
                assert row['query_wall_seconds'] >= 0 and row['query_cpu_seconds'] >= 0
            best = max(trials, key=lambda r: Fraction(r['f1_exact']))
            assert best == json.loads((case / f'{slug}.best.json').read_text())
            assert result['best_grid_index'] == best['grid_index']
            assert result['best_parameters'] == best['parameters']
            assert result['tie_indices'] == [r['grid_index'] for r in trials if r['f1_exact'] == best['f1_exact']]
            assert all(result[k] == best[k] for k in score(set(), set()))
            costs = json.loads((case / result['costs_file']).read_text())
            assert costs['worker_peak_rss_bytes'] > 0
            assert costs['mining_wall_seconds'] >= 0 and costs['mining_cpu_seconds'] >= 0
            n_grids += len(trials)
        print(f'Audited {case_info["name"]}', flush=True)
    n_cases = len(cfg['profiles']) * len(cfg['lag_ranges']) * len(cfg['seeds'])
    assert len(manifest['cases']) == report['cases'] == n_cases
    assert n_grids == report['grid_trials'] == n_cases * len(cfg['glsp_modes']) * len(cfg['minimum_native_counts']) * len(cfg['local_support_grid']) * len(cfg['confidence_grid'])
    # JSON stores the aggregate's tuple-valued lag ranges as arrays.
    assert report['aggregates'] == json.loads(json.dumps(aggregate(report['results'])))
    audit = dict(checked_at=datetime.now(timezone.utc).isoformat(), cases=n_cases, grid_trials=n_grids,
                 proposed_complete_output_comparisons=n_checks, exact_mismatches=0,
                 all_hashes_verified=True, atomic_encoding_verified=True,
                 all_native_glsp_evidence_equal_previous_after_decoding=True,
                 all_predictions_f1_maxima_and_ties_verified=True,
                 cost_records_verified=True, alphabet_size_range=[min(alphabet_sizes), max(alphabet_sizes)],
                 audit_source_sha256=digest(Path(__file__)))
    shutil.copy2(__file__, folder / 'audit-source.py')
    write_json(folder / 'audit.json', audit)
    target = publish_metadata(folder, ['audit.json'])
    lines = ['# G-LSP common-symbol diagnostic', '',
             f'- {n_cases} common inputs, {n_grids:,} grid settings, {n_checks} complete proposed-output checks.',
             '- Both methods receive the same atomic encoding; the ground truth is independently regenerated.',
             '- mincount1 uses the reconstructed native G-LSP criteria. mincount6 adds a native occurrence-count constraint.',
             '- The added constraint is an adaptation, not a claim about the original algorithm.',
             '- Best F1 is selected per input from the unchanged support/confidence grid, then averaged.', '',
             '| Condition / counting | Mean F1 | Mean precision | Mean recall |', '|---|---:|---:|---:|']
    for mean in report['means']:
        rows = [r for r in report['results'] if r['method'] == mean['method']]
        assert mean['mean_f1'] == statistics.mean(r['f1'] for r in rows)
        precision = [r['precision'] for r in rows if r['precision'] is not None]
        recall = [r['recall'] for r in rows if r['recall'] is not None]
        lines.append(f'| {mean["method"]} | {mean["mean_f1"]:.6f} | {statistics.mean(precision):.6f} | {statistics.mean(recall):.6f} |')
    lines += ['', 'Precision/recall means omit undefined denominators; all cases remain in the F1 mean.',
              'The old itemset-task F1 values are preserved separately; the score changes here reflect a different common task.',
              'The two native counting interpretations remain separate. No proposed-density or GT-based output filter is applied.',
              'Per-process wall/CPU time and peak RSS, plus per-query timings, are in the raw run directory.',
              'These single-trial reconstruction measurements do not establish original-algorithm runtime rankings.', '']
    (target / 'summary.md').write_text('\n'.join(lines))
    registry = ROOT / 'experiments/registry/experiments.csv'
    with registry.open(newline='') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = [r for r in reader if r['run_id'] != run_id]
    rows.append(dict(run_id=run_id, stage='EX-1-GLSP-common', status='completed', expected_conditions=n_cases,
        completed_conditions=n_cases, failed_conditions=0, pending_conditions=0, successful_records=len(report['results']),
        timeout_records=0, memory_limit_records=0, unavailable_records=0, error_records=0, invalid_output_records=0,
        report_path=str((target / 'report.json').relative_to(ROOT)), records_sha256=manifest['records_sha256'],
        updated_at_utc=audit['checked_at'], source_run_dir=f'runs/{run_id}'))
    with registry.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(audit, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-worker', nargs=3, metavar=('INPUT', 'OUTPUT', 'MODE'))
    parser.add_argument('--config', type=Path,
                        default=ROOT / 'experiments/configs/iccde2027_glsp_common.json')
    parser.add_argument('--run-id')
    parser.add_argument('--audit', action='store_true')
    args = parser.parse_args()
    if args.evidence_worker:
        inp, out, mode = args.evidence_worker
        evidence_worker(Path(inp), Path(out), mode)
    elif args.run_id and args.audit:
        audit_run(args.run_id)
    elif args.run_id:
        run(args.config, args.run_id)
    else:
        parser.error('--run-id is required unless --evidence-worker is used')
