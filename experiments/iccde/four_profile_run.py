"""Run the four small EX-1 arrangements, with no cost experiment."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import product
import json
from pathlib import Path
import shutil
import statistics

from apriori_window_pair.python.common import RangeParameters
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.iccde.f1_grid import store_gzip
from experiments.iccde.four_profile_inputs import generate_case
from experiments.iccde.glsp_common_f1 import atomic_encode, direct_atomic_ground_truth
from experiments.iccde.local_interval_run import PRIMARY, all_results, evaluate_cases
from experiments.iccde.local_paper_methods import glsp_procedure_evidence
from experiments.thesis.runtime import digest, write_json


def now():
    return datetime.now(timezone.utc).isoformat()


def prepare_inputs(folder, cfg):
    source = folder / 'inputs'
    source.mkdir(exist_ok=True)
    path = source / 'manifest.json'
    manifest = json.loads(path.read_text()) if path.exists() else dict(cases=[])
    complete = {case['name']: case for case in manifest['cases']}
    for profile, bounds, seed in product(cfg['profiles'], cfg['lag_ranges'], cfg['seeds']):
        name = f'{profile}-lag{bounds[0]}-{bounds[1]}-s{seed}'
        case = source / name
        if name in complete:
            for rel, sha in complete[name]['files'].items():
                assert digest(case / rel) == sha
            continue
        print(f'Preparing {name}', flush=True)
        case.mkdir(exist_ok=True)
        raw, generation = generate_case(cfg, profile, seed, bounds)
        params = asdict(RangeParameters(window_span=cfg['W'], threshold=cfg['theta'],
                                       min_lag=bounds[0], max_lag=bounds[1]))
        write_json(case / 'original-input.json', dict(baskets=raw, params=params))
        write_json(case / 'generation.json', generation)
        baskets, book = atomic_encode(raw)
        data = dict(baskets=baskets, params=params, codebook=book,
                    source_input_sha256=digest(case / 'original-input.json'))
        write_json(case / 'input.json', data)
        gt = direct_atomic_ground_truth(baskets, RangeParameters(**params))
        write_json(case / 'ground-truth.json', gt)
        for mode in cfg['glsp_modes']:
            evidence = glsp_procedure_evidence(baskets, bounds[1], count_mode=mode)
            store_gzip(case / f'G-LSP-{mode}.evidence.json.gz', evidence)
        manifest['cases'].append(dict(name=name, alphabet_size=len(book), ground_truth_patterns=len(gt),
                                     files={p.name: digest(p) for p in case.iterdir() if p.is_file()}))
        write_json(path, manifest)
        print(f'Prepared {name}: {len(book)} symbols, {len(gt)} GT patterns', flush=True)
    manifest['finished_at'] = now()
    write_json(path, manifest)
    return source


def summarize_accuracy(folder, manifest):
    rows = all_results(folder, manifest)
    cfg = manifest['config']
    methods = list(dict.fromkeys(row['method'] for row in rows))

    def average(values):
        values = [v for v in values if v is not None]
        return statistics.mean(values) if values else None

    def sd(values):
        values = [v for v in values if v is not None]
        return statistics.stdev(values) if len(values) > 1 else (0.0 if values else None)

    cells = []
    for method, profile, lag in product(methods, cfg['profiles'], cfg['lag_ranges']):
        group = [r for r in rows if r['method'] == method and r['profile'] == profile and r['lag_range'] == lag]
        assert len(group) == len(cfg['seeds'])
        cells.append(dict(method=method, profile=profile, lag_range=lag, n=len(group),
                          f1=average(r['f1'] for r in group), jaccard=average(r['jaccard'] for r in group),
                          f1_std=sd(r['f1'] for r in group), jaccard_std=sd(r['jaccard'] for r in group),
                          jaccard_n=sum(r['jaccard'] is not None for r in group)))
    full = [r for r in rows if r['method'] == 'Full']
    expected = len(cfg['profiles']) * len(cfg['lag_ranges']) * len(cfg['seeds'])
    assert len(full) == len(manifest['cases']) == expected
    return dict(run_id=folder.name, status='complete', cases=expected,
                grid_trials=sum(r['grid_trials'] for r in rows),
                native_output_checks=manifest['native_output_checks'],
                cost_comparison=False, timing_trials=0, author_code_verified=False, lp_tree_reproduced=False,
                scope=cfg['scope'], primary_methods=PRIMARY, profiles=cfg['profiles'], lag_ranges=cfg['lag_ranges'],
                profile_labels=cfg['profile_labels'],
                results=rows, cells=cells,
                empty_ground_truth_cases=[r['case'] for r in full if not r['ground_truth_count']],
                alphabet_size_range=[min(r['alphabet_size'] for r in full), max(r['alphabet_size'] for r in full)],
                means=[dict(method=m, f1=average(r['f1'] for r in rows if r['method'] == m),
                            jaccard=average(r['jaccard'] for r in rows if r['method'] == m),
                            jaccard_optimal=average(r.get('jaccard_optimal', r)['jaccard'] for r in rows if r['method'] == m))
                       for m in methods])


def register(folder, manifest, report):
    path = ROOT / 'experiments/registry/experiments.csv'
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    if any(row['run_id'] == folder.name for row in rows):
        return
    count = len(report['results'])
    row = dict(run_id=folder.name, stage='EX-1-four-profiles', status='completed',
               expected_conditions=count, completed_conditions=count, failed_conditions=0, pending_conditions=0,
               successful_records=count, timeout_records=0, memory_limit_records=0, unavailable_records=0,
               error_records=0, invalid_output_records=0,
               report_path=f'experiments/reports/{folder.name}/report.json',
               records_sha256=digest(folder / 'records.jsonl'), updated_at_utc=manifest['finished_at'],
               source_run_dir=f'runs/{folder.name}')
    with path.open('a', newline='') as stream:
        csv.DictWriter(stream, fields, lineterminator='\n').writerow(row)


def run(config_path, run_id, resume=False):
    cfg = json.loads(config_path.read_text())
    assert cfg['measure_costs'] is False
    folder = ROOT / 'runs' / run_id
    if resume:
        manifest = json.loads((folder / 'manifest.json').read_text())
        assert manifest['config'] == cfg
        assert digest(folder / 'worker') == manifest['binary_sha256']
        for rel, sha in manifest['sources'].items():
            assert digest(ROOT / rel) == sha, rel
    else:
        folder, manifest = freeze(run_id, cfg, config_path.resolve())
        manifest.update(cases=[], native_output_checks=0, additional_sources={})
        manifest['environment']['cache_policy'] = 'Accuracy evaluation only; no repeated timing or cost ranking.'
        for path in [ROOT / cfg['protocol'], ROOT / 'experiments/iccde/tests/test_four_profiles.py']:
            rel = str(path.relative_to(ROOT))
            dest = folder / 'source' / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
            manifest['additional_sources'][rel] = digest(path)
        write_json(folder / 'manifest.json', manifest)
    try:
        if not manifest.get('evaluation_finished_at'):
            source = prepare_inputs(folder, cfg)
            manifest['prepared_manifest_sha256'] = digest(source / 'manifest.json')
            write_json(folder / 'manifest.json', manifest)
            evaluate_cases(folder, manifest, source=source)
        report = summarize_accuracy(folder, manifest)
        write_json(folder / 'report.json', report)
        with (folder / 'records.jsonl').open('w') as out:
            for row in report['results']:
                out.write(json.dumps(row) + '\n')
        manifest.update(finished_at=now(), report_sha256=digest(folder / 'report.json'),
                        records_sha256=digest(folder / 'records.jsonl'))
        write_json(folder / 'manifest.json', manifest)
        publish_metadata(folder, ['manifest.json', 'report.json', 'records.jsonl'])
        register(folder, manifest, report)
        print(json.dumps(dict(means=report['means'], empty_ground_truth_cases=report['empty_ground_truth_cases']), indent=2), flush=True)
    except Exception as error:
        write_json(folder / 'failure.json', dict(at=now(), error=repr(error)))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'experiments/configs/iccde2027_ex1_four_profiles.json')
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    run(args.config, args.run_id, args.resume)
