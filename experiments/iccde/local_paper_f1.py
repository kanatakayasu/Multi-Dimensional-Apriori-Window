"""EX-1 paper-procedure reconstructions with explicit assumptions; F1 only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import gzip
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess

from apriori_window_pair.python.common import RangeParameters
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.iccde.f1_grid import direct_ground_truth, encode, pattern_set, score, store_gzip
from experiments.iccde.local_f1 import aggregate
from experiments.iccde.local_paper_methods import (
    glsp_procedure_evidence, select_frontiers, ssp_procedure_evidence, threshold_frontiers,
)
from experiments.thesis.runtime import digest, write_json


def grid(case, cfg, baskets, bounds, family, mode):
    """Construct native candidate periods without access to proposed GT/W/theta."""
    if family == 'SSPMTW':
        settings = product(cfg['minwin_grid'], cfg['local_support_grid'])
    elif family == 'G-LSP':
        settings = [(None, None)]
    else:
        raise ValueError(family)
    for minwin, construction_support in settings:
        if family == 'SSPMTW':
            evidence = ssp_procedure_evidence(
                baskets, minwin, construction_support, count_mode=mode)
            slug = f'{family}-{mode}-minwin{minwin}-sup{construction_support.replace("/", "_")}'
            supports = [construction_support]
        else:
            evidence = glsp_procedure_evidence(baskets, bounds[1], count_mode=mode)
            slug = f'{family}-{mode}'
            supports = cfg['local_support_grid']
        raw = case / f'{slug}.evidence.json.gz'
        store_gzip(raw, evidence)
        raw_sha = digest(raw)
        frontiers = threshold_frontiers(evidence)
        for support, confidence in product(supports, cfg['confidence_grid']):
            parameters = dict(local_support=support, confidence=confidence, count_mode=mode)
            if family == 'SSPMTW':
                parameters.update(minwin=minwin, min_time_coverage=0)
            else:
                parameters.update(original_max_duration=bounds[1]+1)
            yield parameters, select_frontiers(frontiers, support, confidence), raw.name, raw_sha


def copy_case(source, case, source_hashes):
    """Reuse the frozen input bytes and ground truth, rejecting any corruption."""
    for name in ['input.json', 'ground-truth.json']:
        path = source / name
        if digest(path) != source_hashes[name]:
            raise ValueError(f'Source checksum mismatch: {path}')
        shutil.copy2(path, case / name)
    data = json.loads((case / 'input.json').read_text())
    expected = json.loads((case / 'ground-truth.json').read_text())
    params = RangeParameters(**data['params'])
    if direct_ground_truth(data['baskets'], params) != expected:
        raise ValueError(f'Independent ground truth mismatch: {source}')
    return data, expected


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    source = ROOT / 'runs' / cfg['source_input_run']
    previous = json.loads((source / 'manifest.json').read_text())
    if not previous.get('finished_at'):
        raise ValueError('Source input run must be complete')
    for key in ['T', 'N', 'W', 'theta', 'background_probability', 'profiles', 'lag_ranges', 'seeds']:
        if cfg[key] != previous['config'][key]:
            raise ValueError(f'Configuration differs from frozen input run: {key}')
    indexed = {case['name']: case['files'] for case in previous['cases']}
    folder, manifest = freeze(run_id, cfg, config_path.resolve())
    extra = [ROOT / cfg['protocol'], source / 'manifest.json',
             ROOT / 'experiments/iccde/tests/test_local_paper_methods.py',
             ROOT / 'experiments/iccde/tests/test_local_paper_f1.py',
             ROOT / 'runs/iccde-related-resurvey-20261204/sspm-xml.html',
             ROOT / 'runs/iccde-related-resurvey-20261204/glsp2003.pdf',
             ROOT / 'runs/iccde-related-resurvey-20261204/glsp2003.txt']
    manifest['additional_sources'] = {}
    for path in extra:
        rel = str(path.relative_to(ROOT))
        target = folder / 'source' / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        manifest['additional_sources'][rel] = digest(path)
    manifest.update(comparison_status=cfg['status'], author_code_verified=False,
                    lp_tree_reproduced=False, cases=[])
    write_json(folder / 'manifest.json', manifest)
    results = []
    methods = [('SSPMTW', m) for m in cfg['ssp_modes']] + [('G-LSP', m) for m in cfg['glsp_modes']]
    for profile, bounds, seed in product(cfg['profiles'], cfg['lag_ranges'], cfg['seeds']):
        name = f'{profile}-lag{bounds[0]}-{bounds[1]}-s{seed}'
        case = folder / name
        case.mkdir()
        data, expected = copy_case(source / name, case, indexed[name])
        proc = subprocess.run([folder / 'worker', '--check'], input=json.dumps(dict(
            baskets=data['baskets'], params=data['params'], skip_comparators=True))+'\n',
            capture_output=True, text=True, check=True, timeout=120)
        checked = json.loads(proc.stdout)
        write_json(case / 'proposed-output.json', checked)
        if not checked['variants'] or any(r != expected for r in checked['variants'].values()):
            raise ValueError(f'Proposed output mismatch: {name}')
        gt = pattern_set(expected)
        base = dict(case=name, profile=profile, lag_range=bounds, seed=seed)
        current = [base | dict(method='Lagged Apriori-Window', **score(gt, gt), status='complete',
                              complete_output_equal=True, source_input_equal=True,
                              checked_variants=list(checked['variants']))]
        print(f'{name}: frozen input verified; proposed outputs equal; GT={len(gt)}', flush=True)
        for family, mode in methods:
            method = f'{family}-paper-procedure/{mode}'
            slug = method.replace('/', '-')
            trials = []
            with gzip.open(case / f'{slug}.grid.jsonl.gz', 'wt', encoding='utf8') as out:
                for idx, (parameters, predicted, raw, sha) in enumerate(
                        grid(case, cfg, data['baskets'], bounds, family, mode)):
                    row = dict(grid_index=idx, parameters=parameters, status='ok',
                               predicted=encode(predicted), raw_path=raw, raw_sha256=sha,
                               **score(predicted, gt))
                    out.write(json.dumps(row, ensure_ascii=False)+'\n')
                    trials.append(row)
            best = max(trials, key=lambda r: Fraction(r['f1_exact']))
            write_json(case / f'{slug}.best.json', best)
            row = base | dict(method=method, status='complete', grid_trials=len(trials),
                              best_grid_index=best['grid_index'], best_parameters=best['parameters'],
                              tie_indices=[r['grid_index'] for r in trials
                                           if r['f1_exact'] == best['f1_exact']])
            row.update({k: best[k] for k in score(set(), set())})
            current.append(row)
            print(f'  {method}: {len(trials)} settings, best F1={row["f1"]:.6f}', flush=True)
        results.extend(current)
        with (folder / 'records.jsonl').open('a') as out:
            out.writelines(json.dumps(r, ensure_ascii=False)+'\n' for r in current)
        manifest['cases'].append(dict(name=name, files={p.name: digest(p) for p in case.iterdir()}))
        write_json(folder / 'manifest.json', manifest)
    manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
    manifest['records_sha256'] = digest(folder / 'records.jsonl')
    write_json(folder / 'manifest.json', manifest)
    write_json(folder / 'report.json', dict(run_id=run_id, cases=len(manifest['cases']),
        status=cfg['status'], author_code_verified=False, lp_tree_reproduced=False,
        all_procedure_grids_complete=True, grid_trials=sum(r.get('grid_trials', 0) for r in results),
        results=results, aggregates=aggregate(results)))
    publish_metadata(folder, ['manifest.json', 'report.json', 'records.jsonl'])
    print(f'Paper-procedure run complete: {folder}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path,
                        default=ROOT / 'experiments/configs/iccde2027_ex1_reimplementation.json')
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()
    run(args.config, args.run_id)
