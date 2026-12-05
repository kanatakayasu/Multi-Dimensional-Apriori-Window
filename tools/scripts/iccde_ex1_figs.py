"""Generate EX-1 assets exclusively from an audited completed run."""
import hashlib
import json
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
import numpy as np

from iccde_profile_labels import PROFILE_LABELS


METHODS=['Full','G-LSP/pairs-strict/min1','SSPMTW/nonoverlap']
PROFILES=['single_burst','two_bursts','mixed','shared_consequent']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def generate(report_path, output, *, lag_range=None, profiles=None, language='jpn'):
    profile_labels=PROFILE_LABELS[language]
    report_path=Path(report_path); output=Path(output)
    report=json.loads(report_path.read_text())
    audit_path=report_path.with_name('audit.json'); audit=json.loads(audit_path.read_text())
    if report['status']!='complete' or audit['status']!='passed' or audit['report_sha256']!=sha(report_path):
        raise ValueError('A complete report with a matching audit is required')
    include_costs=report.get('cost_comparison',True)
    available_lags=[tuple(g) for g in report.get('lag_ranges',[(1,1),(1,3)])]
    lag_ranges=available_lags
    if lag_range is not None:
        lag_range=tuple(lag_range)
        if lag_range not in available_lags:
            raise ValueError(f'Lag range {lag_range} is not in the audited report')
        if include_costs:
            raise ValueError('Lag filtering is supported only for accuracy-only reports')
        lag_ranges=[lag_range]
    available_profiles=report.get('profiles',PROFILES)
    if profiles is None:
        profiles=available_profiles
    else:
        profiles=list(profiles)
        if not profiles or len(set(profiles))!=len(profiles) or set(profiles)-set(available_profiles):
            raise ValueError('Select distinct profiles present in the audited report')
        if include_costs:
            raise ValueError('Profile filtering is supported only for accuracy-only reports')
    output.mkdir(parents=True,exist_ok=True)
    font_settings=({'font.family':'sans-serif','font.sans-serif':['YuGothic','DejaVu Sans']}
                   if language=='jpn' else {'font.family':'serif','font.serif':['DejaVu Serif']})
    plt.rcParams.update({**font_settings,
        'mathtext.fontset':'stix','font.size':8,'pdf.fonttype':3 if language=='jpn' else 42,'axes.linewidth':0.65})
    columns=[(p,g) for p in profiles for g in lag_ranges]
    index={(r['method'],r['profile'],tuple(r['lag_range'])):r for r in report['cells']}
    horizontal=len(lag_ranges)==1
    fig,axes=plt.subplots(1 if horizontal else 2,2 if horizontal else 1,
                          figsize=(6.4,1.65) if horizontal else (6.4,3.05),
                          sharey=horizontal,layout='constrained')
    labels=dict(single_burst='Single burst',two_bursts='Two bursts',mixed='Mixed',shared_consequent='Shared B',
                **profile_labels)
    tick_labels={p:label.replace(' ','\n') for p,label in labels.items()}
    if language=='jpn':
        tick_labels['misaligned']='集中期間の\n不一致'
    cmap=plt.colormaps['Blues'].copy(); cmap.set_bad('#d0d0d0')
    for ax,metric,title in zip(axes,['f1','jaccard'],['(a) Pattern F1','(b) Temporal coverage Jaccard']):
        data=np.array([[index[(m,p,g)][metric] for p,g in columns] for m in METHODS],dtype=float)
        im=ax.imshow(data,aspect='auto',cmap=cmap,vmin=0,vmax=1)
        for i in range(len(METHODS)):
            for j in range(len(columns)):
                value=data[i,j]
                ax.text(j,i,'N/A' if np.isnan(value) else f'{value:.3f}',ha='center',va='center',
                    fontsize=8,color='white' if value>=.6 else '#202020')
        ax.set_yticks(range(3),['Proposed','G-LSP*','SSPMTW*'])
        ax.set_xticks(range(len(columns)),
                      [tick_labels[p] if horizontal else f'{labels[p]}\n[{g[0]},{g[1]}]'
                       for p,g in columns])
        ax.tick_params(length=0,pad=3,labelsize=7)
        ax.set_title(title,loc='left',fontsize=9,pad=5)
        ax.grid(False)
        for spine in ax.spines.values():
            spine.set_visible(True)
    colorbar=fig.colorbar(im,ax=axes,shrink=.87,pad=.02,fraction=.025,ticks=[0,.5,1])
    colorbar.ax.tick_params(labelsize=7)
    for ext in ['pdf','png']:
        fig.savefig(output/f'ex1_heatmap.{ext}',dpi=240,bbox_inches='tight',pad_inches=.03)
    plt.close(fig)
    files=[output/'ex1_heatmap.pdf',output/'ex1_heatmap.png']
    if include_costs:
        table_dir=output.parent/'table'; table_dir.mkdir(exist_ok=True)
        rows={r['method']:r for r in report['costs']}
        names={'Full':'提案手法（Full）' if language=='jpn' else 'Proposed (Full)',
               'G-LSP/pairs-strict/min1':'G-LSP','SSPMTW/nonoverlap':'SSPMTW'}
        header=(r'手法 & 時間 (ms) & ピークRSS (MiB) & 出力区間数 \\' if language=='jpn'
                else r'Method & Time (ms) & Peak RSS (MiB) & Output intervals \\')
        lines=[r'\begin{tabular}{lrrr}',r'\toprule',
               header,r'\midrule']
        for method in METHODS:
            r=rows[method]
            lines.append(f"{names[method]} & {r['mining_seconds']*1000:.4f} & {r['peak_rss_bytes']/2**20:.2f} & {r['intervals']:.2f} " + r'\\')
        lines.extend([r'\bottomrule',r'\end{tabular}'])
        (table_dir/'ex1_cost.tex').write_text('\n'.join(lines)+'\n')
        files.append(table_dir/'ex1_cost.tex')
    selected_results=[r for r in report['results']
                      if r['profile'] in profiles and tuple(r['lag_range']) in lag_ranges]
    ground_truth=[r for r in selected_results if r['method']=='Full']
    selected_means=[]
    for method in METHODS:
        rows=[r for r in selected_results if r['method']==method]
        selected_means.append(dict(method=method,n=len(rows),f1=mean(r['f1'] for r in rows),
                                   jaccard=mean(r['jaccard'] for r in rows if r['jaccard'] is not None)))
    provenance=dict(run_id=report['run_id'],report_path=str(report_path),report_sha256=sha(report_path),
        language=language,profile_labels={p:labels[p] for p in profiles},
        audit_sha256=sha(audit_path),methods=METHODS,columns=columns,
        selected_profiles=profiles,selected_lag_ranges=lag_ranges,
        layout='horizontal' if horizontal else 'vertical',
        selected_input_count=len(ground_truth),selected_means=selected_means,
        metrics='Pattern F1 and GT-pattern macro temporal-coverage Jaccard at F1-optimal settings; tie broken by Jaccard.',
        color_limits=[0,1],jaccard_empty_ground_truth='Excluded with N/A',
        jaccard_valid_inputs=sum(r['jaccard'] is not None for r in ground_truth),
        cost_comparison=include_costs,
        files={p.name:sha(p) for p in files})
    if include_costs:
        provenance['timing']='Mandatory preprocessing included; five process means per input; mean over 40 inputs'
    (output/'ex1_measurement_source.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print(f'Generated audited EX-1 heatmap{" and cost table" if include_costs else ""} from {report["run_id"]}')
