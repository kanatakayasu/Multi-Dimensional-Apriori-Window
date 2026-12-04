"""Audit EX-1 grids from saved native integer counts, then all timed outputs."""
import argparse
from fractions import Fraction
import gzip
import json

from experiments.iccde.common import ROOT, publish_metadata
from experiments.iccde.local_interval_eval import (
    coverage, encode_coverage, integer_evidence, metrics, period_mask, selection_key,
)
from experiments.iccde.local_interval_run import PRIMARY, expected_output
from experiments.thesis.runtime import digest, write_json


def load_gzip(path):
    with gzip.open(path,'rt') as f:
        return json.load(f)


def compile_counts(raw,length):
    result=[]
    for r in raw:
        windows=[]
        for w in r['windows']:
            n=w['count']; a=w['antecedent_count']; d=w['end']-w['start']+1
            assert d==w['denominator'] and n>0 and a>0
            s=Fraction(n,d)
            if 'candidate_count' in w:
                s=min(s,Fraction(w['candidate_count'],w['end']-w['candidate_start']+1))
            else:
                s=min(s,Fraction(a,d),Fraction(w['consequent_count'],d))
            windows.append((s,Fraction(n,a),n,period_mask(w['start'],w['end'],length)))
        result.append(((tuple(r['left']),tuple(r['right'])),windows))
    return result


def predict(compiled,p):
    s=Fraction(p['support']); c=Fraction(p['confidence']); minimum=p['minimum_count']
    result={}
    for key,windows in compiled:
        accepted=[mask for sup,conf,n,mask in windows if n>=minimum and sup>=s and conf>=c]
        if accepted:
            bits=0
            for mask in accepted:
                bits|=mask
            result[key]=bits
    return result


def explicit_jaccard(selected,truth,length):
    periods={}
    for r in selected:
        key=(tuple(r['left']),tuple(r['right']))
        periods[key]=set().union(*(set(range(max(0,w['start']),min(length-1,w['end'])+1)) for w in r['windows']))
    values=[]
    for key,bits in truth.items():
        gt={t for t in range(length) if bits & (1<<t)}
        pred=periods.get(key,set())
        values.append(Fraction(len(gt&pred),len(gt|pred)))
    return str(sum(values,Fraction())/len(values)) if values else None


def audit(run_id):
    folder=ROOT/'runs'/run_id
    manifest=json.loads((folder/'manifest.json').read_text())
    assert manifest.get('finished_at')
    accuracy_only=manifest['config'].get('measure_costs') is False
    assert digest(folder/'worker')==manifest['binary_sha256']
    if not accuracy_only:
        assert digest(folder/'counter-worker')==manifest['counter_sha256']
    for key in ['sources','additional_sources']:
        for rel,sha in manifest[key].items():
            assert digest(folder/'source'/rel)==sha,rel
    assert digest(folder/'report.json')==manifest['report_sha256']
    report=json.loads((folder/'report.json').read_text())
    if accuracy_only:
        from apriori_window_pair.python.common import RangeParameters
        from experiments.iccde.four_profile_inputs import generate_case
        from experiments.iccde.four_profile_run import summarize_accuracy
        from experiments.iccde.glsp_common_f1 import atomic_encode, direct_atomic_ground_truth
        assert report['cost_comparison'] is False and report['timing_trials']==0
        assert not (folder/'timings.jsonl').exists()
        assert digest(folder/'inputs/manifest.json')==manifest['prepared_manifest_sha256']
        inputs=json.loads((folder/'inputs/manifest.json').read_text())
        assert len(inputs['cases'])==len(manifest['cases'])
        for case in inputs['cases']:
            path=folder/'inputs'/case['name']
            for rel,sha in case['files'].items():
                assert digest(path/rel)==sha,(case['name'],rel)
            data=json.loads((path/'input.json').read_text())
            original=json.loads((path/'original-input.json').read_text())
            assert digest(path/'original-input.json')==data['source_input_sha256']
            profile=case['name'].split('-lag')[0];seed=int(case['name'].rsplit('-s',1)[1])
            bounds=[data['params']['min_lag'],data['params']['max_lag']]
            baskets,generation=generate_case(manifest['config'],profile,seed,bounds)
            assert original['baskets']==baskets and original['params']==data['params']
            assert json.loads((path/'generation.json').read_text())==generation
            encoded,book=atomic_encode(baskets)
            assert encoded==data['baskets'] and book==data['codebook']
            assert json.loads((path/'ground-truth.json').read_text())==direct_atomic_ground_truth(encoded,RangeParameters(**data['params']))
            assert json.loads((folder/case['name']/'input.json').read_text())==data
    all_rows=[]; checked=0
    for case in manifest['cases']:
        path=folder/case['name']
        for rel,sha in case['files'].items():
            assert digest(path/rel)==sha,(case['name'],rel)
        data=json.loads((path/'input.json').read_text()); length=len(data['baskets'])
        gt=json.loads((path/'ground-truth.json').read_text())
        truth=coverage(gt,length,proposed=True)
        rows=json.loads((path/'results.json').read_text()); cache={}
        for row in rows:
            if row['method']=='Full':
                assert load_gzip(path/row['selected_output'])==gt
                assert row['f1']==1 and row['jaccard']==(1 if gt else None)
                continue
            slug=row['method'].replace('/','-')
            trials=load_gzip(path/f'{slug}.grid.json.gz')
            for trial in trials:
                raw_path=trial['evidence']
                if raw_path not in cache:
                    cache[raw_path]=compile_counts(load_gzip(path/raw_path),length)
                masks=predict(cache[raw_path],trial['parameters'])
                assert encode_coverage(masks)==trial['predicted']
                assert all(trial[k]==v for k,v in metrics(masks,truth).items())
                checked+=1
            best=max(trials,key=selection_key)
            assert best==row['best']
            assert row['jaccard_optimal']==max(trials,key=lambda r:(Fraction(r['jaccard_exact'] or '0'),Fraction(r['f1_exact']),-r['grid_index']))
            assert row['f1_tie_indices']==[r['grid_index'] for r in trials if r['f1_exact']==best['f1_exact']]
            assert row['joint_tie_indices']==[r['grid_index'] for r in trials
                if r['f1_exact']==best['f1_exact'] and r['jaccard_exact']==best['jaccard_exact']]
            selected=load_gzip(path/row['selected_output'])
            assert explicit_jaccard(selected,truth,length)==row['jaccard_exact']
            q=json.loads((path/row['query']).read_text()); p=best['parameters']
            assert q['baskets']==data['baskets'] and q['params']==data['params']
            assert all(q[k]==p[k] for k in ['method','count_mode','support','confidence','minimum_count'])
            if 'minwin' in p:
                assert q['minwin']==p['minwin']
        all_rows.extend(rows)
        print(f'Audited {case["name"]}',flush=True)
    assert all_rows==report['results']
    assert checked==report['grid_trials']
    selected={(r['case'],r['method']):r for r in all_rows if r['method'] in PRIMARY}
    if accuracy_only:
        assert report==summarize_accuracy(folder,manifest)
        assert digest(folder/'records.jsonl')==manifest['records_sha256']
        assert [json.loads(s) for s in (folder/'records.jsonl').read_text().splitlines()]==all_rows
        timings=[]
    else:
        timings=[json.loads(s) for s in (folder/'timings.jsonl').read_text().splitlines()]
        assert digest(folder/'timings.jsonl')==manifest['timings_sha256']
        assert len(timings)==600
    for row in timings:
        assert row['status']=='ok' and row['complete_output_equal'] and not row['metrics_enabled']
        trial=folder/row['trial']; expected=selected[(row['case'],row['method'])]
        assert digest(trial/'output.json')==row['output_sha256']
        assert json.loads((trial/'output.json').read_text())==expected_output(folder,expected)
        q=json.loads((trial/'query.json').read_text())
        original=json.loads((folder/expected['case']/expected['query']).read_text())
        assert q==original | dict(repetitions=manifest['batch_repetitions'])
        assert row['mining_seconds']>0 and row['peak_rss_bytes']>0
    result=dict(status='passed',cases=len(manifest['cases']),grid_settings=checked,
        native_output_checks=manifest['native_output_checks'],timing_outputs_checked=len(timings),
        report_sha256=digest(folder/'report.json'),timings_sha256=None if accuracy_only else digest(folder/'timings.jsonl'),
        cost_comparison=not accuracy_only,
        note='Native Rust/Python full-period equality checked during mining; rechecks frozen integer-count selection, exact scores, F1/Jaccard optima, ties, explicit-set Jaccard. Accuracy-only runs also regenerate inputs, encoding, ground truth and aggregates; cost runs verify all timed outputs.')
    write_json(folder/'audit.json',result)
    publish_metadata(folder,['audit.json'])
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run-id',required=True)
    audit(p.parse_args().run_id)
