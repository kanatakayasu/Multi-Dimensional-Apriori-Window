"""Render compact bilingual CASAS figures from audited, frozen inputs."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

# gen_figs.py is also invoked directly from tools/scripts.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from experiments.iccde.casas_report import (
    components, directed_curve, ordinary_curve, presence,
)

LABELS = {
    'jpn': dict(forward='順方向 X → Y', reverse='逆方向 Y → X',
                cooccurrence='同時共起 X ∪ Y', support='支持度',
                time='窓開始時刻（基準時刻からの時間差 / h）'),
    'eng': dict(forward='Forward X → Y', reverse='Reverse Y → X',
                cooccurrence='Co-occurrence X ∪ Y', support='Support',
                time='Window start time relative to reference (h)'),
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def case_curves(report, manifest, case):
    """Reconstruct only the selected curves and verify the published counts."""
    meta = manifest['data'][case['house']]
    source = ROOT / 'runs' / report['run_id'] / 'inputs' / case['house'] / 'all.npy'
    if digest(source) != meta['all_masks_sha256']:
        raise ValueError(f'Frozen input hash mismatch: {source}')
    segment = meta['segments']['evaluation']
    masks = np.load(source, mmap_mode='r')[segment['offset_minutes']:]
    if len(masks) != segment['T']:
        raise ValueError('Evaluation segment length mismatch')
    left, right = presence(masks, case['left']), presence(masks, case['right'])
    p = manifest['config']['base']
    args = (p['window_span'], p['min_lag'], p['max_lag'])
    curves = dict(forward=directed_curve(left, right, *args),
                  reverse=directed_curve(right, left, *args),
                  cooccurrence=ordinary_curve(left & right, p['window_span']))
    theta = p['threshold']
    peak = case['peak_start']
    if int(np.argmax(curves['forward'])) != peak:
        raise ValueError('Selected peak changed')
    if components(curves['forward'], theta) != case['dense_start_ranges']:
        raise ValueError('Forward dense intervals differ from the frozen report')
    for name, curve in curves.items():
        if (int(curve[peak]) != case['support_at_peak'][name] or
                int(np.count_nonzero(curve >= theta)) != case['dense_start_counts'][name]):
            raise ValueError(f'Support mismatch: {case["house"]}/{name}')
    unmatched = int(np.count_nonzero(
        (curves['forward'] >= theta) & (curves['cooccurrence'] < theta)))
    if unmatched != case['dense_forward_without_cooccurrence']:
        raise ValueError('Whole-sequence co-occurrence comparison changed')
    return curves


def plot(output, case, curves, params, language='jpn'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    peak, width = case['peak_start'], params['window_span']
    # Preserve the original excerpt and its reference time.
    lo = max(0, peak - width)
    hi = min(len(curves['forward']), peak + 2 * width + params['max_lag'] + 1)
    x = (np.arange(lo, hi) - peak) / 60
    blue, cyan = '#245780', '#4c9ec4'
    labels = LABELS[language]
    with plt.rc_context({'font.family': 'sans-serif',
                         'font.sans-serif': ['YuGothic', 'DejaVu Sans'] if language == 'jpn' else ['DejaVu Sans'],
                         'font.size': 10, 'axes.grid': False, 'pdf.fonttype': 3}):
        fig, ax = plt.subplots(figsize=(5.0, 2.7), layout='constrained')
        for a, b in case['dense_start_ranges']:
            if a < hi and b >= lo:
                ax.axvspan((max(a, lo) - peak) / 60,
                           (min(b + 1, hi) - peak) / 60,
                           color=blue, alpha=.09, linewidth=0)
        for name, color, style in [
                ('forward', blue, '-'),
                ('reverse', cyan, '--'),
                ('cooccurrence', '#555555', '-.')]:
            ax.plot(x, curves[name][lo:hi], label=labels[name],
                    color=color, ls=style, lw=1.25)
        ax.axhline(params['threshold'], color='black', ls=':', lw=.8)
        ax.axvline(0, color='black', ls='--', lw=.65)
        ax.set_title(case['house'] + ': ' + ', '.join(case['left_names'])
                     + ' → {' + ', '.join(case['right_names']) + '}', fontsize=9)
        ax.set_ylabel(labels['support'])
        ax.set_xlabel(labels['time'])
        ax.set_xlim((lo - peak) / 60, (hi - 1 - peak) / 60)
        ax.set_ylim(0, max(v[lo:hi].max() for v in curves.values()) * 1.4)
        ax.legend(loc='upper left', ncol=2, fontsize=8, frameon=False)
        ax.grid(False)
        ax.spines[:].set_visible(True)
        for ext in ('pdf', 'png'):
            fig.savefig(output / f'ex4_{case["house"]}.{ext}', dpi=200,
                        bbox_inches='tight', pad_inches=.04,
                        metadata={'CreationDate': None, 'ModDate': None} if ext == 'pdf' else None)
        plt.close(fig)
    return [lo, hi]


def export(report_path, output, language='jpn'):
    if language not in LABELS:
        raise ValueError(f'Unsupported figure language: {language}')
    report_path, output = Path(report_path), Path(output)
    report = json.loads(report_path.read_text())
    if (report['support_semantics'] != 'antecedent-window-v2' or
            report['execution_status'] != 'completed' or report['audit']['status'] != 'passed'):
        raise ValueError('A completed, audited current-definition report is required')
    manifest = json.loads((report_path.parent / 'manifest.json').read_text())
    if manifest['config']['segment'] != 'evaluation':
        raise ValueError('Pilot data cannot be exported as the real-data evaluation')
    if digest(report_path.parent / 'records.jsonl') != report['records_sha256']:
        raise ValueError('Measurement record hash mismatch')
    output.mkdir(parents=True, exist_ok=True)
    files, verified_cases = {}, []
    for case in report['cases']:
        if not case['plotted']:
            continue
        curves = case_curves(report, manifest, case)
        excerpt = plot(output, case, curves, manifest['config']['base'], language)
        verified_cases.append(dict(house=case['house'],
            excerpt_start_stop=excerpt, peak_supports_verified=True,
            forward_dense_intervals_verified=True,
            dense_start_counts_verified=True,
            forward_without_cooccurrence_verified=True))
        for ext in ('pdf', 'png'):
            name = f'ex4_{case["house"]}.{ext}'
            files[name] = digest(output / name)
    source = dict(run_id=report['run_id'], language=language,
                  support_semantics=report['support_semantics'],
                  report=str(report_path), report_sha256=digest(report_path),
                  manifest_sha256=digest(report_path.parent/'manifest.json'),
                  records_sha256=report['records_sha256'],
                  generator_sha256=digest(__file__),
                  curve_source_sha256=digest(ROOT / 'experiments/iccde/casas_report.py'),
                  display='Three support curves; shaded forward-dense start ranges; original cases and excerpts.',
                  curve_checks=verified_cases,
                  case_selection=report['case_selection'], artifacts_sha256=files,
                  plotted_cases=[{k:c[k] for k in ('house','left','right','group','rank',
                      'peak_start','peak_timestamp','support_at_peak')} for c in report['cases'] if c['plotted']])
    (output / 'ex4_measurement_source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
    print(f'Exported {len(files)} {language} EX-4 assets from {report["run_id"]}')
