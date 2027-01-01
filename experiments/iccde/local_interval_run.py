"""EX-1 common input: full native periods, F1/Jaccard and isolated Rust costs."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from fractions import Fraction
import gzip
from itertools import product
import json
import math
from pathlib import Path
import random
import shutil
import statistics
import subprocess

from apriori_window.python.lagged.common import RangeParameters
from experiments.iccde.common import ROOT, freeze, publish_metadata
from experiments.iccde.f1_grid import store_gzip
from experiments.iccde.glsp_common_f1 import direct_atomic_ground_truth
from experiments.iccde.local_interval_eval import (
    coverage, encode_coverage, integer_evidence, metrics, prepare, select_coverage,
    select_periods, selection_key, ssp_atomic_evidence,
)
from experiments.common import digest, write_json
from experiments.thesis.runtime import execute

PRIMARY = ['Full', 'G-LSP/pairs-strict/min1', 'SSPMTW/nonoverlap']


class Worker:
    def __init__(self, binary, log):
        self.log = open(log, 'w')
        self.proc = subprocess.Popen([str(binary), '--check'], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=self.log, text=True)

    def call(self, query):
        self.proc.stdin.write(json.dumps(query)+'\n')
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError(f'Worker terminated: {self.proc.poll()}; see {self.log.name}')
        return json.loads(line)

    def close(self):
        self.proc.stdin.close()
        code = self.proc.wait(timeout=30)
        self.log.close()
        if code:
            raise RuntimeError(f'Worker exit {code}')


def native_query(data, method, mode='', support='0', confidence='0', minwin=1, minimum=1):
    return dict(baskets=data['baskets'], params=data['params'], method=method,
                count_mode=mode, support=support, confidence=confidence,
                minwin=minwin, minimum_count=minimum, repetitions=1)


def assert_native(worker, query, expected):
    output = worker.call(query)
    if query['method'] == 'full':
        assert output['patterns'] == expected, 'Full output differs from independent enumeration'
    else:
        assert output['patterns'] == integer_evidence(expected), f'Rust/Python mismatch: {query}'
    return output


def grid_rows(evidence, length, truth, supports, confidences, base_parameters, start=0):
    prepared = prepare(evidence, length)
    for offset, (support, confidence) in enumerate(product(supports, confidences)):
        params = base_parameters | dict(support=support, confidence=confidence)
        predicted = select_coverage(prepared, support, confidence, params['minimum_count'])
        yield dict(grid_index=start+offset, parameters=params,
                   predicted=encode_coverage(predicted), **metrics(predicted, truth))


def chosen_record(case, label, base, trials, raw_lookup, data, truth, worker):
    best = max(trials, key=selection_key)
    p = best['parameters']
    evidence = raw_lookup(p)
    selected = select_periods(evidence, p['support'], p['confidence'], p['minimum_count'])
    masks = coverage(selected, len(data['baskets']))
    assert metrics(masks, truth) == {k: best[k] for k in metrics({}, {})}
    query = native_query(data, p['method'], p['count_mode'], p['support'], p['confidence'],
                         p.get('minwin', 1), p['minimum_count'])
    assert_native(worker, query, selected)
    slug = label.replace('/', '-')
    store_gzip(case / f'{slug}.selected.json.gz', selected)
    write_json(case / f'{slug}.query.json', query)
    best_j = max(trials, key=lambda r: (Fraction(r['jaccard_exact'] or '0'),
                                       Fraction(r['f1_exact']), -r['grid_index']))
    f1_ties = [r['grid_index'] for r in trials if r['f1_exact'] == best['f1_exact']]
    both_ties = [r['grid_index'] for r in trials if r['f1_exact'] == best['f1_exact']
                 and r['jaccard_exact'] == best['jaccard_exact']]
    diagnostics = {}
    if p['method'] == 'glsp':
        no_conf = select_coverage(prepare(evidence, len(data['baskets'])), p['support'], '0', p['minimum_count'])
        diagnostics['confidence_disabled'] = dict(parameters=p | dict(confidence='0'),
            predicted=encode_coverage(no_conf), **metrics(no_conf, truth))
        diagnostics['confidence_removed_patterns'] = len(set(no_conf)-set(masks))
        diagnostics['confidence_removed_times'] = sum((v & ~masks.get(k, 0)).bit_count() for k,v in no_conf.items())
    else:
        diagnostics['minwin_fixed_thresholds'] = []
        for mw in [1,2,4,8,16,32,64]:
            native = raw_lookup(p | dict(minwin=mw))
            pred = select_coverage(prepare(native, len(data['baskets'])),p['support'],p['confidence'])
            diagnostics['minwin_fixed_thresholds'].append(dict(minwin=mw,**metrics(pred,truth)))
        distinct_truth = {k:v for k,v in truth.items() if k[0] != k[1]}
        distinct_masks = {k:v for k,v in masks.items() if k[0] != k[1]}
        diagnostics['excluding_self_transitions'] = metrics(distinct_masks, distinct_truth)
    write_json(case / f'{slug}.diagnostics.json', diagnostics)
    result = base | dict(method=label, grid_trials=len(trials), best=best,
        f1_tie_indices=f1_ties, joint_tie_indices=both_ties, jaccard_optimal=best_j,
        diagnostics=diagnostics, selected_output=f'{slug}.selected.json.gz', query=f'{slug}.query.json')
    result.update({k: best[k] for k in metrics({}, {})})
    write_json(case / f'{slug}.best.json', result)
    print(f'  {label}: F1={result["f1"]:.3f}, J={result["jaccard"]}', flush=True)
    return result


def evaluate_cases(folder, manifest, source=None):
    cfg = manifest['config']
    source = Path(source) if source is not None else ROOT / 'runs' / cfg['source_common_run']
    previous = json.loads((source / 'manifest.json').read_text())
    assert previous.get('finished_at')
    worker = Worker(folder / 'worker', folder / 'evaluation-worker.stderr')
    done = {r['name']:r for r in manifest.get('cases', [])}
    checks = 0
    try:
        for old in previous['cases']:
            name = old['name']
            if name in done:
                for rel, sha in done[name]['files'].items():
                    assert digest(folder/name/rel) == sha
                continue
            case = folder/name
            case.mkdir(exist_ok=True)
            for fname in ('input.json','ground-truth.json'):
                original = source/name/fname
                assert digest(original) == old['files'][fname]
                shutil.copy2(original, case/fname)
            data = json.loads((case/'input.json').read_text())
            gt = json.loads((case/'ground-truth.json').read_text())
            assert direct_atomic_ground_truth(data['baskets'], RangeParameters(**data['params'])) == gt
            truth = coverage(gt, len(data['baskets']), proposed=True)
            query = native_query(data,'full')
            assert_native(worker,query,gt); checks += 1
            write_json(case/'Full.query.json',query)
            store_gzip(case/'Full.selected.json.gz',gt)
            base = dict(case=name,profile=name.split('-lag')[0],seed=int(name.rsplit('-s',1)[1]),
                        lag_range=[data['params']['min_lag'],data['params']['max_lag']],
                        alphabet_size=len(data['codebook']))
            current = [base | dict(method='Full',grid_trials=0,query='Full.query.json',
                        selected_output='Full.selected.json.gz',complete_output_equal=True,**metrics(truth,truth))]
            print(f'{name}: GT={len(gt)}, exact Full confirmed',flush=True)
            for mode in cfg['glsp_modes']:
                fname=f'G-LSP-{mode}.evidence.json.gz'
                assert digest(source/name/fname) == old['files'][fname]
                shutil.copy2(source/name/fname,case/fname)
                with gzip.open(case/fname,'rt') as f:
                    evidence=json.load(f)
                assert_native(worker,native_query(data,'glsp',mode),evidence); checks += 1
                for minimum in cfg['minimum_native_counts']:
                    label=f'G-LSP/{mode}/min{minimum}'
                    params=dict(method='glsp',count_mode=mode,minimum_count=minimum)
                    trials=list(grid_rows(evidence,len(data['baskets']),truth,cfg['support_grid'],cfg['confidence_grid'],params))
                    for row in trials:
                        row['evidence']=fname
                    store_gzip(case/f'{label.replace("/","-")}.grid.json.gz',trials)
                    current.append(chosen_record(case,label,base,trials,lambda _:evidence,data,truth,worker))
                    checks += 1
            for mode in cfg['ssp_modes']:
                label=f'SSPMTW/{mode}'
                all_evidence={}; trials=[]
                for mw,support in product(cfg['minwin_grid'],cfg['support_grid']):
                    evidence=ssp_atomic_evidence(data['baskets'],mw,support,mode)
                    query=native_query(data,'sspm',mode,support,minwin=mw)
                    assert_native(worker,query,evidence); checks += 1
                    all_evidence[(mw,support)]=evidence
                    fname=f'SSPMTW-{mode}-w{mw}-s{support.replace("/","_")}.evidence.json.gz'
                    store_gzip(case/fname,evidence)
                    params=dict(method='sspm',count_mode=mode,minimum_count=1,minwin=mw)
                    rows=list(grid_rows(evidence,len(data['baskets']),truth,[support],cfg['confidence_grid'],params,len(trials)))
                    for row in rows:
                        row['evidence']=fname
                    trials.extend(rows)
                store_gzip(case/f'{label.replace("/","-")}.grid.json.gz',trials)
                current.append(chosen_record(case,label,base,trials,
                    lambda p:all_evidence[(p['minwin'],p['support'])],data,truth,worker))
                checks += 1
            write_json(case/'results.json',current)
            manifest.setdefault('cases',[]).append(dict(name=name,files={p.name:digest(p) for p in case.iterdir() if p.is_file()}))
            manifest['native_output_checks']=manifest.get('native_output_checks',0)+checks
            checks=0
            write_json(folder/'manifest.json',manifest)
    finally:
        worker.close()
    manifest['evaluation_finished_at']=datetime.now(timezone.utc).isoformat()
    write_json(folder/'manifest.json',manifest)


def all_results(folder, manifest):
    return [r for c in manifest['cases'] for r in json.loads((folder/c['name']/'results.json').read_text())]


def expected_output(folder,row):
    with gzip.open(folder/row['case']/row['selected_output'],'rt') as f:
        raw=json.load(f)
    return raw if row['method']=='Full' else integer_evidence(raw)


def time_selected(folder, manifest):
    cfg=manifest['config']; rows=all_results(folder,manifest)
    selected={(r['case'],r['method']):r for r in rows if r['method'] in PRIMARY}
    if 'batch_repetitions' not in manifest:
        # Calibration only chooses a common duration, never parameters or winners.
        pilots=[]
        for method in PRIMARY:
            row=next(r for r in rows if r['method']==method and r['ground_truth_count']>0)
            trial=folder/'calibration'/method.replace('/','-'); trial.mkdir(parents=True,exist_ok=True)
            q=json.loads((folder/row['case']/row['query']).read_text()); q['repetitions']=10
            write_json(trial/'query.json',q)
            m=execute([folder/'worker',trial/'query.json',trial/'output.json'],trial,600,cfg['memory_limit_bytes'])
            assert m['status']=='ok'
            assert json.loads((trial/'output.json').read_text())==expected_output(folder,row)
            pilots.append(dict(method=method,case=row['case'],measurement=m))
        fastest=min(p['measurement']['mining_seconds'] for p in pilots)
        k=min(10000,max(1,math.ceil(cfg['calibration_target_seconds']/fastest)))
        manifest['batch_repetitions']=k; manifest['calibration']=pilots
        jobs=[dict(case=c,method=m,repeat=r) for c,m in selected for r in range(cfg['repetitions'])]
        random.Random(cfg['order_seed']).shuffle(jobs)
        manifest['execution_order']=jobs
        write_json(folder/'manifest.json',manifest)
        print(f'Calibration fixed common K={k}; {len(jobs)} fresh-process timing trials',flush=True)
    records=[]
    path=folder/'timings.jsonl'
    if path.exists():
        records=[json.loads(s) for s in path.read_text().splitlines()]
    done={(r['case'],r['method'],r['repeat']) for r in records if r['status']=='ok'}
    for i,job in enumerate(manifest['execution_order']):
        key=(job['case'],job['method'],job['repeat'])
        if key in done:
            continue
        row=selected[(job['case'],job['method'])]
        trial=folder/'timings'/f'{i:04d}'
        trial.mkdir(parents=True,exist_ok=True)
        q=json.loads((folder/row['case']/row['query']).read_text())
        q['repetitions']=manifest['batch_repetitions']
        write_json(trial/'query.json',q)
        m=execute([folder/'worker',trial/'query.json',trial/'output.json'],trial,
                  cfg['timeout_seconds'],cfg['memory_limit_bytes'])
        record=job | m | dict(trial=str(trial.relative_to(folder)))
        if m['status']=='ok':
            record['complete_output_equal']=json.loads((trial/'output.json').read_text())==expected_output(folder,row)
            assert record['complete_output_equal'],job
            record['output_sha256']=digest(trial/'output.json')
        with path.open('a') as f:
            f.write(json.dumps(record)+'\n')
        records.append(record)
        if (i+1)%30==0:
            print(f'Timing: {i+1}/{len(manifest["execution_order"])}',flush=True)
    assert len(records)==len(manifest['execution_order']) and all(r['status']=='ok' for r in records)
    assert all(r['complete_output_equal'] for r in records)
    counter=Worker(folder/'counter-worker',folder/'counter-worker.stderr')
    counters=[]
    try:
        for row in selected.values():
            q=json.loads((folder/row['case']/row['query']).read_text())
            out=counter.call(q)
            assert out['patterns']==expected_output(folder,row)
            counters.append(dict(case=row['case'],method=row['method'],**out['measurement']))
    finally:
        counter.close()
    write_json(folder/'counters.json',counters)
    manifest['timing_finished_at']=datetime.now(timezone.utc).isoformat()
    manifest['timings_sha256']=digest(path)
    write_json(folder/'manifest.json',manifest)


def mean(values):
    values=[v for v in values if v is not None]
    return statistics.mean(values) if values else None


def summarize(folder,manifest):
    rows=all_results(folder,manifest)
    timings=[json.loads(s) for s in (folder/'timings.jsonl').read_text().splitlines()]
    cells=[]; costs=[]; condition_costs=[]
    methods=list(dict.fromkeys(r['method'] for r in rows))
    cfg=manifest['config']
    for method,profile,lag in product(methods,cfg['profiles'],cfg['lag_ranges']):
        group=[r for r in rows if r['method']==method and r['profile']==profile and r['lag_range']==lag]
        assert len(group)==5
        cells.append(dict(method=method,profile=profile,lag_range=lag,n=len(group),
            f1=mean(r['f1'] for r in group),jaccard=mean(r['jaccard'] for r in group),
            f1_std=statistics.stdev(r['f1'] for r in group),
            jaccard_std=statistics.stdev(r['jaccard'] for r in group if r['jaccard'] is not None),
            jaccard_n=sum(r['jaccard'] is not None for r in group)))
    input_costs=[]
    for row in rows:
        if row['method'] not in PRIMARY:
            continue
        group=[r for r in timings if r['case']==row['case'] and r['method']==row['method']]
        assert len(group)==cfg['repetitions']
        c={k:row[k] for k in ('case','method','profile','lag_range','seed')}
        for key in ['mining_seconds','mining_cpu_seconds','prepass_seconds','peak_rss_bytes','worker_wall_seconds','patterns','intervals']:
            c[key]=mean(r[key] for r in group)
        input_costs.append(c)
    for method in PRIMARY:
        group=[r for r in input_costs if r['method']==method]
        costs.append(dict(method=method,inputs=len(group),**{
            key:mean(r[key] for r in group) for key in ['mining_seconds','mining_cpu_seconds','prepass_seconds','peak_rss_bytes','patterns','intervals']}))
        for profile,lag in product(cfg['profiles'],cfg['lag_ranges']):
            subset=[r for r in group if r['profile']==profile and r['lag_range']==lag]
            condition_costs.append(dict(method=method,profile=profile,lag_range=lag,
                mining_seconds=mean(r['mining_seconds'] for r in subset),
                mining_std=statistics.stdev(r['mining_seconds'] for r in subset),
                peak_rss_bytes=mean(r['peak_rss_bytes'] for r in subset)))
    report=dict(run_id=folder.name,status='complete',cases=len(manifest['cases']),
        grid_trials=sum(r['grid_trials'] for r in rows),native_output_checks=manifest['native_output_checks'],
        timing_trials=len(timings),batch_repetitions=manifest['batch_repetitions'],
        author_code_verified=False,lp_tree_reproduced=False,
        runtime_scope='Same Rust worker; atomic-specialized reconstructions with position indexing; not author implementations.',
        primary_methods=PRIMARY,results=rows,cells=cells,costs=costs,input_costs=input_costs,condition_costs=condition_costs,
        means=[dict(method=m,f1=mean(r['f1'] for r in rows if r['method']==m),
                    jaccard=mean(r['jaccard'] for r in rows if r['method']==m),
                    jaccard_optimal=mean(r.get('jaccard_optimal',r)['jaccard'] for r in rows if r['method']==m)) for m in methods])
    write_json(folder/'report.json',report)
    manifest['finished_at']=datetime.now(timezone.utc).isoformat()
    manifest['report_sha256']=digest(folder/'report.json')
    write_json(folder/'manifest.json',manifest)
    publish_metadata(folder,['manifest.json','report.json','timings.jsonl','counters.json'])
    registry=ROOT/'experiments/registry/experiments.csv'
    with registry.open(newline='') as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; old=list(reader)
    if not any(r['run_id']==folder.name for r in old):
        values=dict(run_id=folder.name,stage='EX-1-interval-cost',status='completed',
            expected_conditions=120,completed_conditions=120,failed_conditions=0,pending_conditions=0,
            successful_records=len(timings),timeout_records=0,memory_limit_records=0,unavailable_records=0,
            error_records=0,invalid_output_records=0,report_path=f'experiments/reports/{folder.name}/report.json',
            records_sha256=digest(folder/'timings.jsonl'),updated_at_utc=manifest['finished_at'],source_run_dir=f'runs/{folder.name}')
        with registry.open('a',newline='') as f:
            csv.DictWriter(f,fields,lineterminator='\n').writerow(values)
    print(json.dumps(dict(means=report['means'],costs=costs),indent=2),flush=True)


def run(config_path,run_id,resume):
    cfg=json.loads(config_path.read_text()); folder=ROOT/'runs'/run_id
    if resume:
        manifest=json.loads((folder/'manifest.json').read_text())
        assert manifest['config']==cfg
        assert digest(folder/'worker')==manifest['binary_sha256']
        for rel,sha in manifest['sources'].items():
            assert digest(ROOT/rel)==sha,rel
    else:
        folder,manifest=freeze(run_id,cfg,config_path.resolve())
        shutil.copy2(ROOT/cfg['counter_binary'],folder/'counter-worker')
        manifest['counter_sha256']=digest(folder/'counter-worker')
        manifest.update(cases=[],native_output_checks=0,author_code_verified=False,lp_tree_reproduced=False)
        manifest['additional_sources']={}
        for path in [ROOT/cfg['protocol'],ROOT/'paper/3_ICCDE2027/doc/ex1_native_cost_implementation.md',
                     ROOT/'experiments/iccde/tests/test_local_interval_eval.py',
                     ROOT/'runs'/cfg['source_common_run']/'manifest.json']:
            rel=str(path.relative_to(ROOT)); dest=folder/'source'/rel
            dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(path,dest)
            manifest['additional_sources'][rel]=digest(path)
        write_json(folder/'manifest.json',manifest)
    if not manifest.get('evaluation_finished_at'):
        evaluate_cases(folder,manifest)
    if not manifest.get('timing_finished_at'):
        time_selected(folder,manifest)
    summarize(folder,manifest)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'experiments/configs/iccde2027_ex1_interval_cost.json')
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    run(args.config,args.run_id,args.resume)
