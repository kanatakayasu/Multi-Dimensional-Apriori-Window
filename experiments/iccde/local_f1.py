"""Exploratory EX-1: SSPMTW/G-LSP definition reconstructions, not author code."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from fractions import Fraction
import gzip
from itertools import product
import json
from pathlib import Path
import shutil
import statistics
import subprocess

from apriori_window_pair.python.common import RangeParameters
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.iccde.f1_grid import direct_ground_truth, encode, generate_case, pattern_set, score, store_gzip
from experiments.iccde.local_references import glsp_frontiers, select, ssp_frontiers
from experiments.thesis.runtime import digest, write_json


def grid(case, cfg, baskets, bounds, family, mode):
    for minwin in (cfg['minwin_grid'] if family == 'SSPMTW' else [None]):
        rows = (ssp_frontiers(baskets, minwin, mode) if family == 'SSPMTW'
                else glsp_frontiers(baskets, bounds[1], mode))
        raw = case/f'{family}-{mode}-minwin{minwin}.frontiers.json.gz'
        store_gzip(raw, rows)
        sha = digest(raw)
        for support, confidence in product(cfg['local_support_grid'], cfg['confidence_grid']):
            parameters = dict(local_support=support, confidence=confidence, count_mode=mode)
            if family == 'SSPMTW':
                parameters.update(minwin=minwin, min_time_coverage=0)
            else:
                parameters.update(original_max_duration=bounds[1]+1)
            yield parameters, select(rows, support, confidence), raw.name, sha


def aggregate(results):
    groups = {}
    for r in results:
        key = (r['method'], r['profile'], tuple(r['lag_range']))
        groups.setdefault(key, []).append(r['f1'])
    return [dict(method=m, profile=p, lag_range=g, inputs=len(values),
                 mean_f1=statistics.mean(values), sd_f1=statistics.stdev(values),
                 min_f1=min(values), max_f1=max(values))
            for (m,p,g),values in groups.items()]


def run(config_path, run_id):
    cfg = json.loads(config_path.read_text())
    folder, manifest = freeze(run_id, cfg, config_path.resolve())
    extra = [ROOT/cfg['protocol'], ROOT/'experiments/iccde/tests/test_local_references.py',
             ROOT/'runs/iccde-related-resurvey-20261204/sspm-xml.html',
             ROOT/'runs/iccde-related-resurvey-20261204/glsp2003.pdf',
             ROOT/'runs/iccde-related-resurvey-20261204/glsp2003.txt']
    manifest['additional_sources'] = {}
    for p in extra:
        rel = str(p.relative_to(ROOT))
        target = folder/'source'/rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p,target)
        manifest['additional_sources'][rel] = digest(p)
    manifest['comparison_status'] = cfg['status']
    manifest['original_algorithms_reproduced'] = False
    manifest['cases'] = []
    write_json(folder/'manifest.json',manifest)
    results=[]
    methods=[('SSPMTW',m) for m in cfg['ssp_modes']]+[('G-LSP',m) for m in cfg['glsp_modes']]
    for profile,bounds,seed in product(cfg['profiles'],cfg['lag_ranges'],cfg['seeds']):
        name=f'{profile}-lag{bounds[0]}-{bounds[1]}-s{seed}'
        case=folder/name
        case.mkdir()
        baskets,details=generate_case(cfg,profile,seed,bounds)
        previous=ROOT/'runs/iccde-20261203-review-ex1-v1'/name/'input.json'
        if not previous.exists():
            raise FileNotFoundError(f'Previous input required for audit: {previous}')
        assert baskets==json.loads(previous.read_text())['baskets'], name
        params=RangeParameters(cfg['W'],cfg['theta'],*bounds)
        write_json(case/'input.json',dict(baskets=baskets,params=asdict(params),**details))
        expected=direct_ground_truth(baskets,params)
        write_json(case/'ground-truth.json',expected)
        proc=subprocess.run([folder/'worker','--check'],input=json.dumps(dict(
            baskets=baskets,params=asdict(params),skip_comparators=True))+'\n',
            capture_output=True,text=True,check=True,timeout=120)
        checked=json.loads(proc.stdout)
        write_json(case/'proposed-output.json',checked)
        assert checked['variants'] and all(r==expected for r in checked['variants'].values()), name
        gt=pattern_set(expected)
        base=dict(case=name,profile=profile,lag_range=bounds,seed=seed)
        current=[base|dict(method='Lagged Apriori-Window',**score(gt,gt),
                 status='complete',complete_output_equal=True,previous_input_equal=True,
                 checked_variants=list(checked['variants']))]
        print(f'{name}: same previous input; all proposed outputs equal; GT={len(gt)}',flush=True)
        for family,mode in methods:
            method=f'{family}-'+('aligned-reference' if family=='SSPMTW' else 'definition-reference')+'/'+mode
            slug=method.replace('/','-')
            trials=[]
            with gzip.open(case/f'{slug}.grid.jsonl.gz','wt',encoding='utf8') as out:
                for idx,(parameters,predicted,raw,sha) in enumerate(grid(case,cfg,baskets,bounds,family,mode)):
                    row=dict(grid_index=idx,parameters=parameters,status='ok',
                             predicted=encode(predicted),raw_path=raw,raw_sha256=sha,**score(predicted,gt))
                    out.write(json.dumps(row,ensure_ascii=False)+'\n')
                    trials.append(row)
            best=max(trials,key=lambda r:Fraction(r['f1_exact']))
            write_json(case/f'{slug}.best.json',best)
            row=base|dict(method=method,status='complete',grid_trials=len(trials),
                          best_grid_index=best['grid_index'],best_parameters=best['parameters'],
                          tie_indices=[r['grid_index'] for r in trials if r['f1_exact']==best['f1_exact']])
            row.update({k:best[k] for k in ('f1','f1_exact','tp','fp','fn','precision','recall',
                                          'predicted_count','ground_truth_count')})
            current.append(row)
            print(f'  {method}: {len(trials)} settings, best F1={row["f1"]:.6f}',flush=True)
        results.extend(current)
        with (folder/'records.jsonl').open('a') as out:
            out.writelines(json.dumps(r,ensure_ascii=False)+'\n' for r in current)
        manifest['cases'].append(dict(name=name,files={p.name:digest(p) for p in case.iterdir()}))
        write_json(folder/'manifest.json',manifest)
    manifest['finished_at']=datetime.now(timezone.utc).isoformat()
    manifest['records_sha256']=digest(folder/'records.jsonl')
    write_json(folder/'manifest.json',manifest)
    write_json(folder/'report.json',dict(run_id=run_id,cases=len(manifest['cases']),
        status=cfg['status'],original_algorithms_reproduced=False,
        all_reference_grids_complete=True,grid_trials=sum(r.get('grid_trials',0) for r in results),
        results=results,aggregates=aggregate(results)))
    publish_metadata(folder,['manifest.json','report.json','records.jsonl'])
    print(f'Exploratory run complete: {folder}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'experiments/configs/iccde2027_ex1_local.json')
    parser.add_argument('--run-id',required=True)
    args=parser.parse_args()
    run(args.config,args.run_id)
