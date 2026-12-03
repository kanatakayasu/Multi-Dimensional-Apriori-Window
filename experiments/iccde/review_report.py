"""Standalone review results for ICCDE EX-1/2/3; never update manuscript assets."""
import argparse
import base64
from collections import defaultdict
import csv
from datetime import datetime, timezone
from fractions import Fraction
import json
import html
from pathlib import Path
import shutil
import statistics

from experiments.iccde.f1_grid import ROOT, METHODS, pattern_set, score
from experiments.iccde.v2_report import report as report_ex23
from experiments.thesis.runtime import digest, write_json

PROFILES = {'single_burst':'一つの集中期間', 'two_bursts':'複数の集中期間',
            'mixed':'集中・分散の混在', 'shared_consequent':'後件の共有'}
LABELS = {'Lagged Apriori-Window':'提案手法', 'CP-growth-definition-reference':'CP-growth定義参照',
          'FITI-definition-reference':'FITI定義参照'}
ORDER = ['Lagged Apriori-Window', *METHODS]


def describe(values):
    values=list(values)
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values) if len(values)>1 else 0,
                min=min(values), max=max(values), n=len(values)) if values else None


def csv_write(path, rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields, lineterminator='\n');writer.writeheader();writer.writerows(rows)


def audit_f1(folder, manifest, results):
    for rel,sha in manifest['sources'].items():
        assert digest(folder/'source'/rel)==sha,rel
    assert digest(folder/'worker')==manifest['binary_sha256']
    for rel,sha in manifest['java_artifacts'].items():
        assert digest(folder/rel)==sha,rel
    assert digest(folder/'records.jsonl')==manifest['records_sha256']
    indexed={(r['case'],r['method']):r for r in results}
    grid_trials=0; raw_files={}; empty=0; comparisons=0
    for case in manifest['cases']:
        parent=folder/case['name']
        for field,filename in [('input_sha256','input.json'),('gt_sha256','ground-truth.json'),
                               ('proposed_sha256','proposed-output.json')]:
            assert digest(parent/filename)==case[field]
        expected=json.loads((parent/'ground-truth.json').read_text())
        gt=pattern_set(expected)
        empty+=not gt
        actual=json.loads((parent/'proposed-output.json').read_text())
        assert all(r==expected for r in actual['variants'].values())
        comparisons+=len(actual['variants'])
        for method,sha in case['grids'].items():
            path=parent/f'{method}.grid.jsonl';assert digest(path)==sha
            rows=[json.loads(s) for s in path.read_text().splitlines()]
            grid_trials+=len(rows)
            assert len({r['grid_index'] for r in rows})==len(rows)
            good=[r for r in rows if r['status']=='ok']
            for row in good:
                pred=pattern_set(row['predicted'])
                assert len(pred)==len(row['predicted'])
                assert all(row[k]==v for k,v in score(pred,gt).items())
                raw=parent/row['raw_path']
                assert raw_files.setdefault(raw,row['raw_sha256'])==row['raw_sha256']
            best=max(good,key=lambda r:Fraction(r['f1_exact'])) if good else None
            summary=indexed[case['name'],method]
            assert summary['successful_trials']==len(good)
            assert summary['grid_trials']==len(rows)
            if best:
                assert summary['best_grid_index']==best['grid_index']
                assert summary['f1_exact']==best['f1_exact']
                assert summary['best_parameters']==best['parameters']
                assert summary['tie_indices']==[r['grid_index'] for r in good if r['f1_exact']==best['f1_exact']]
    for path,sha in raw_files.items():
        assert digest(path)==sha,path
    isolated=json.loads((folder/'batch-equivalence/report.json').read_text())
    assert all(r['predicted_set_equal'] for r in isolated['checks'])
    return dict(cases=len(manifest['cases']), empty_ground_truth_cases=empty,
                grid_trials=grid_trials, baseline_raw_files_verified=len(raw_files),
                proposed_complete_output_comparisons=comparisons, exact_mismatches=0,
                native_batch_vs_isolated_checks=len(isolated['checks']),
                score_and_best_selection_verified=True, frozen_sources_and_binaries_verified=True)


def register_f1(run_id, folder, results):
    path=ROOT/'experiments/registry/experiments.csv'
    with path.open(newline='') as f:
        reader=csv.DictReader(f);fields=reader.fieldnames
        rows=[r for r in reader if r['run_id']!=run_id]
    done=sum(r['status']=='complete' for r in results)
    rows.append(dict(run_id=run_id,stage='EX-1',status='completed' if done==len(results) else 'has_failures',
        expected_conditions=len(results),completed_conditions=done,failed_conditions=len(results)-done,
        pending_conditions=0,successful_records=done,timeout_records=0,memory_limit_records=0,
        unavailable_records=0,error_records=len(results)-done,invalid_output_records=0,
        report_path=str((folder/'report.json').relative_to(ROOT)),records_sha256=digest(folder/'records.jsonl'),
        updated_at_utc=datetime.now(timezone.utc).isoformat(),source_run_dir=f'runs/{run_id}'))
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields, lineterminator='\n');writer.writeheader();writer.writerows(rows)


def ex1_report(run_id):
    source=ROOT/'runs'/run_id
    manifest=json.loads((source/'manifest.json').read_text())
    report=json.loads((source/'report.json').read_text())
    audit=audit_f1(source,manifest,report['results'])
    folder=ROOT/'experiments/reports'/run_id;folder.mkdir(exist_ok=True,parents=True)
    for name in ('manifest.json','records.jsonl','report.json','baseline_sources.json'):
        shutil.copy2(source/name,folder/name)
    write_json(folder/'audit.json',audit)
    grouped=[]
    cfg=manifest['config']
    for profile in cfg['profiles']:
        for bounds in cfg['lag_ranges']:
            for method in ORDER:
                rows=[r for r in report['results'] if r['profile']==profile and r['lag_range']==bounds and r['method']==method]
                completed=[r for r in rows if r['status']=='complete']
                grouped.append(dict(profile=profile,lag_range=bounds,method=method,
                    f1=describe(r['f1'] for r in completed),complete_seeds=len(completed),expected_seeds=len(rows),
                    gt_counts=[r['ground_truth_count'] for r in rows]))
    write_json(folder/'aggregate.json',grouped)
    csv_write(folder/'f1_by_condition.csv',[dict(profile=r['profile'],lag_range=str(r['lag_range']),method=r['method'],
        **(r['f1'] or {}),complete_seeds=r['complete_seeds'],expected_seeds=r['expected_seeds']) for r in grouped])
    csv_write(folder/'best_parameters.csv',[{k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v
        for k,v in r.items()} for r in report['results']])
    lines=['# EX-1：パターン集合のF1による予備実験','',
        f'run: `{run_id}`。40入力（4配置×2ラグ×5 seed）。全手法で同じ正解集合を使う。',
        '各入力・手法でグリッド内の最大F1を選び、その後5 seedの平均±標本標準偏差を求めた。',
        'グリッド外の最適性や未知入力での汎化性能を示すものではない。密集区間の一致度はF1の対象外。',
        'CP-growth・FITIは論文定義の参照実装。著者の最適化アルゴリズムを実行した結果とは区別する。',
        'FITIは頻出トランザクション間集合の定義を比較し、確信度に基づく規則生成は含めない。',
        'MIPERは単項の各辺のみ対応付ける。正解には複数アイテム・自己遷移も含む。',
        'ラグ別出力は指定範囲内で同じ(X,Y)へまとめる。支持度の加算や局所密集性による追加選別は行わない。','',
        '| 配置 | ラグ | '+' | '.join(LABELS.get(m,m) for m in ORDER)+' |',
        '|---|---|'+'---:|'*len(ORDER)]
    for profile in cfg['profiles']:
        for bounds in cfg['lag_ranges']:
            cells=[]
            for method in ORDER:
                r=next(r for r in grouped if (r['profile'],r['lag_range'],r['method'])==(profile,bounds,method))
                s=r['f1'];cells.append(f'{s["mean"]:.3f} ± {s["sd"]:.3f}' if s else 'N/A')
            lines.append(f'| {PROFILES[profile]} | {bounds} | '+' | '.join(cells)+' |')
    lines+=['','![F1](f1.png)','',
        f'全{audit["grid_trials"]:,}設定を保存。正解が空の入力は{audit["empty_ground_truth_cases"]}件。',
        f'提案法は各入力9構成、計{audit["proposed_complete_output_comparisons"]}比較で全パターン・全密集区間が独立参照と一致。',
        '固定ラグで後件の共有を指定した条件では、一つの後件に対応する前件時刻は一つになる。範囲ラグ条件と区別する。',
        '混在条件は植込み件数をそろえた設計であり、背景による偶発的な出現を含む全体出現数は入力JSONに記録した。','',
        '既存手法にもF1=1の条件がある。この測定から既存手法全般の再現不可能性は主張しない。',
        'F1が下がる原因には局所性の定義、計数規約、表せるパターン範囲が含まれる。',
        '比較手法が本来の課題を誤って解くことを示す評価ではない。','',
        '- [全入力の採用設定・TP/FP/FN](best_parameters.csv)、[条件別平均](f1_by_condition.csv)、[監査](audit.json)。',
        f'- 原入力、全グリッド、原出力、参照実装出力、凍結ソース・バイナリは `runs/{run_id}/`。',
        '- `python3 -m experiments.iccde.f1_grid --config experiments/configs/iccde2027_review_ex1.json --run-id iccde-NEW`で再実行。','']
    (folder/'summary.md').write_text('\n'.join(lines))
    plot_f1(folder,grouped,cfg)
    register_f1(run_id,folder,report['results'])
    return folder,grouped,audit


def plot_f1(folder,rows,cfg):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    labels=[];values=[]
    for p in cfg['profiles']:
        for g in cfg['lag_ranges']:
            labels.append(f'{p.replace("_"," ")}  {g}')
            values.append([next(r['f1']['mean'] for r in rows
                if (r['profile'],r['lag_range'],r['method'])==(p,g,m)) for m in ORDER])
    fig,ax=plt.subplots(figsize=(10,5.5),layout='constrained')
    im=ax.imshow(values,vmin=0,vmax=1,cmap='Blues',aspect='auto')
    for i,row in enumerate(values):
        for j,v in enumerate(row):
            ax.text(j,i,f'{v:.3f}',ha='center',va='center',color='white' if v>.65 else 'black',fontsize=10)
    ax.set_xticks(range(len(ORDER)),['Proposed','POERMH','POERM','EMMA','MIPER','CP-growth*','FITI*'],rotation=25,ha='right')
    ax.set_yticks(range(len(labels)),labels)
    ax.set_title('EX-1: mean best-within-grid pattern F1 (5 seeds)')
    fig.colorbar(im,ax=ax,label='F1')
    fig.supxlabel('* Published-definition references; no author implementation',fontsize=9)
    for ext in ('png','pdf'):fig.savefig(folder/f'f1.{ext}',dpi=180)
    plt.close(fig)


def plot_ex3(folder, rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    axes=['T','N','W','theta','lag_width']
    labels=['Stream length T','Item types N','Window span W','Threshold θ','Allowed integer lags']
    for metric,ylabel,scale,name in [('mining_seconds','Mining time (s)',1,'time'),
            ('peak_rss_bytes','Peak RSS (MiB)',2**-20,'memory'),('patterns','Output patterns',1,'patterns'),
            ('components','Dense-start components',1,'components')]:
        fig,axs=plt.subplots(1,5,figsize=(16,3.6),layout='constrained')
        for ax,axis,label in zip(axs,axes,labels):
            for profile,color in [('localized','#0072B2'),('fragmented','#D55E00')]:
                points=[]
                for r in rows:
                    if r['stage']!='EX-3' or r['variant']!='full' or r['source']['profile']!=profile:continue
                    for a in r['axes']:
                        if a['axis']==axis and r['timing'].get(metric):
                            x=a['value'][1]-a['value'][0]+1 if axis=='lag_width' else a['value']
                            s=r['timing'][metric];points.append((x,s['mean']*scale,s['sd']*scale))
                if points:
                    points.sort();x,y,err=zip(*points)
                    ax.errorbar(x,y,yerr=err,marker='o',markersize=4,capsize=3,label=profile,color=color)
            ax.set_xlabel(label);ax.set_ylabel(ylabel);ax.grid(alpha=.2)
            if axis in ('T','N','W','lag_width'):
                ax.set_xscale('log')
            if axis in ('N','W','lag_width'):
                from matplotlib.ticker import NullLocator
                ticks=sorted({(a['value'][1]-a['value'][0]+1 if axis=='lag_width' else a['value'])
                    for r in rows if r['stage']=='EX-3' for a in r['axes'] if a['axis']==axis})
                ax.set_xticks(ticks,[str(x) for x in ticks])
                ax.xaxis.set_minor_locator(NullLocator())
            if metric=='mining_seconds' and axis in ('T','theta','lag_width'):ax.set_yscale('log')
            else:ax.set_ylim(bottom=0)
            ax.spines[['top','right']].set_visible(False)
        axs[0].legend(fontsize=8)
        fig.suptitle('EX-3: Full, one parameter changed at a time (5 seeds × 3 timing repetitions)')
        for ext in ('png','pdf'):fig.savefig(folder/f'ex3_{name}.{ext}',dpi=180)
        plt.close(fig)


def plot_ex2(folder, rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    profiles=['localized','misaligned','fragmented','dense','shuffled']
    variants=['no-interval-no-skip','start-scan','no-interval','full']
    fig,axs=plt.subplots(1,5,figsize=(13,3.8),sharey=True,layout='constrained')
    for ax,profile in zip(axs,profiles):
        group={r['variant']:r for r in rows if r['stage']=='EX-2' and r['source']['profile']==profile}
        for x,(v,color) in enumerate(zip(variants,['#777777','#D55E00','#009E73','#0072B2'])):
            s=group[v]['timing']['mining_seconds']
            if s:ax.bar(x,s['mean']*1000,yerr=s['sd']*1000,color=color,capsize=3)
        ax.set_xticks(range(4),['Neither','Pruning','Skipping','Full'],rotation=45,ha='right')
        ax.set_title(profile);ax.set_yscale('log');ax.grid(axis='y',alpha=.2)
        ax.spines[['top','right']].set_visible(False)
    axs[0].set_ylabel('Mining time including prepass (ms)')
    fig.suptitle('EX-2: Lagged Apriori-Window ablation (mean ± seed SD)')
    for ext in ('png','pdf'):fig.savefig(folder/f'ex2_ablation.{ext}',dpi=180)
    plt.close(fig)


def html_overview(folder, markdown, f1, perf):
    """Portable review artifact: embed plots, keep all numeric tables visible."""
    chunks=[];in_table=False
    for line in markdown.splitlines():
        if line.startswith('|'):
            if not in_table:chunks.append('<table>');in_table=True
            if set(line.replace('|','').strip()) <= set('-: '):continue
            cells=line.strip('|').split('|')
            chunks.append('<tr>'+''.join('<td>'+html.escape(c.strip())+'</td>' for c in cells)+'</tr>')
            continue
        if in_table:chunks.append('</table>');in_table=False
        if line.startswith('!['):
            target=line.split('](',1)[1].rstrip(')')
            p=(folder/target).resolve()
            encoded=base64.b64encode(p.read_bytes()).decode()
            chunks.append(f'<img src="data:image/png;base64,{encoded}" alt="{html.escape(p.stem)}">')
        elif line.startswith('# '):chunks.append('<h1>'+html.escape(line[2:])+'</h1>')
        elif line.startswith('## '):chunks.append('<h2>'+html.escape(line[3:])+'</h2>')
        elif line.startswith('- ['):
            label,target=line[3:].split('](',1);target,tail=target.split(')',1)
            chunks.append(f'<p><a href="{html.escape(target)}">{html.escape(label)}</a>{html.escape(tail)}</p>')
        elif line:chunks.append('<p>'+html.escape(line.replace('**',''))+'</p>')
    if in_table:chunks.append('</table>')
    css='body{font:16px/1.7 system-ui,sans-serif;max-width:1400px;margin:32px auto;padding:0 24px;color:#243044}h1{font-size:28px}h2{margin-top:40px}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td{padding:8px 12px;border-bottom:1px solid #ddd}tr:first-child{background:#edf3f9;font-weight:600}img{width:100%;height:auto;margin:16px 0}a{color:#0068a8}'
    (folder/'index.html').write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ICCDE EX-1–3 実験結果</title><style>'+css+'</style><body>'+''.join(chunks)+'</body></html>')


def overview(ex1_id, ex23_id):
    f1,grouped,audit=ex1_report(ex1_id)
    report_ex23(ex23_id,verify=True,make_plots=False)
    perf=ROOT/'experiments/reports'/ex23_id
    rpt=json.loads((perf/'report.json').read_text());rows=rpt['conditions']
    plot_ex2(perf,rows)
    plot_ex3(perf,rows)
    folder=ROOT/'experiments/reports/iccde-20261203-review';folder.mkdir(exist_ok=True)
    lines=['# ICCDE：EX-1〜3の確認用結果','',
        '**論文への反映判断前の結果。TeX・Wordは更新していない。**','',
        f'- [EX-1の全結果](../{ex1_id}/summary.md)：40入力、{audit["grid_trials"]:,}設定。',
        f'- [EX-2・3の全結果](../{ex23_id}/summary.md)：49条件、{rpt["audit"]["completed_records"]}/{rpt["audit"]["expected_records"]}試行。','',
        '## EX-1：全40入力における最大F1の平均','',
        '| 手法 | 平均F1 | F1=1の入力 |','|---|---:|---:|']
    results=json.loads((f1/'report.json').read_text())['results']
    for method in ORDER:
        values=[r for r in results if r['method']==method and r['status']=='complete']
        avg=statistics.mean(r['f1'] for r in values)
        perfect=sum(Fraction(r['f1_exact'])==1 for r in values)
        lines.append(f'| {LABELS.get(method,method)} | {avg:.4f} | {perfect}/{len(values)} |')
    lines+=['',f'![EX-1](../{ex1_id}/f1.png)','',
        '平均は各入力で最良設定を選んだ後に計算した。CP-growth・FITIは定義参照版。',
        '既存手法も多くの入力で一致しており、全面的な再現不可能性を主張する結果ではない。','',
        '## EX-2：前処理を含む総採掘時間','',
        '| 配置 | 両方なし ms | 枝刈りのみ ms | スキップのみ ms | Full ms | 両方なし / Full |',
        '|---|---:|---:|---:|---:|---:|']
    for profile in ['localized','misaligned','fragmented','dense','shuffled']:
        group={r['variant']:r for r in rows if r['stage']=='EX-2' and r['source']['profile']==profile}
        vals=[group[v]['timing']['mining_seconds']['mean'] for v in ['no-interval-no-skip','start-scan','no-interval','full']]
        lines.append(f'| {profile} | '+' | '.join(f'{v*1000:.2f}' for v in vals)+f' | {vals[0]/vals[-1]:.2f}× |')
    lines+=['',f'![EX-2](../{ex23_id}/ex2_ablation.png)','',
        'Fullは両方なしに対して高速化した。一方、shuffledではスキップのみがFullより速く、全配置でFullが最速とは言えない。','',
        '## EX-3：5軸のスケール・感度','',
        'T・Nはlocalizedとfragmented、W・θ・ラグ幅はlocalizedで測定。',
        '基準T=100,000、N=24、W=120、θ=10、G=[1,12]。各軸を独立に変更。',
        '時間は通常前処理を含む。メモリは採掘以外の入力保持・出力保持も含むプロセスRSS。','',
        '以下はlocalizedにおける各軸の最小値→最大値での変化（平均）。','',
        '| 軸 | 設定範囲 | 総時間 s | 出力パターン数 |', '|---|---|---:|---:|']
    for axis in ['T','N','W','theta','lag_width']:
        points=[]
        for r in rows:
            if r['stage']!='EX-3' or r['source']['profile']!='localized':continue
            for a in r['axes']:
                if a['axis']==axis:
                    points.append((a['value'][1]-a['value'][0]+1 if axis=='lag_width' else a['value'],r))
        points.sort(key=lambda p:p[0]);(lo,a),(hi,b)=points[0],points[-1]
        times=f'{a["timing"]["mining_seconds"]["mean"]:.3f} → {b["timing"]["mining_seconds"]["mean"]:.3f}'
        outputs=f'{a["timing"]["patterns"]["mean"]:,.1f} → {b["timing"]["patterns"]["mean"]:,.1f}'
        lines.append(f'| {axis} | {lo:,} → {hi:,} | {times} | {outputs} |')
    lines+=['']
    for name in ['time','memory','patterns','components']:
        lines += [f'![EX-3 {name}](../{ex23_id}/ex3_{name}.png)','']
    lines += ['ラグ幅・窓幅・閾値は候補数と出力量も変えるため、単純な入力サイズの増加とは区別する。',
        'Nを増やす際は背景の期待集合サイズを固定しているため、各アイテムの頻度低下も影響する。',
        '全反復・seed・未完了や失敗の有無は各実験の監査ファイルとCSVで確認できる。','']
    markdown='\n'.join(lines)
    (folder/'summary.md').write_text(markdown)
    html_overview(folder,markdown,f1,perf)
    write_json(folder/'provenance.json',dict(ex1=ex1_id,ex23=ex23_id,
        reporter_sha256=digest(__file__),paper_updated=False,
        generated_at=datetime.now(timezone.utc).isoformat()))
    print(folder/'summary.md')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ex1',required=True)
    parser.add_argument('--ex23')
    args=parser.parse_args()
    if args.ex23:overview(args.ex1,args.ex23)
    else:print(ex1_report(args.ex1)[0])
