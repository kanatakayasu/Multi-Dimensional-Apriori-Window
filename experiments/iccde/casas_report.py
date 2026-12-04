"""Audit current-definition CASAS EX-4 and its prespecified case studies.

Legacy both-endpoint runs must use their frozen reporter, not this module.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import csv
import gzip
import hashlib
import json
from pathlib import Path
import random
import statistics

import numpy as np

from experiments.iccde.common import ROOT, publish_metadata
from experiments.iccde.casas import settings
from experiments.taimma.runner import key
from experiments.thesis.runtime import digest, write_json


def components(values, threshold):
    edges = np.diff(np.r_[False, values >= threshold, False].astype(np.int8))
    return np.column_stack((np.flatnonzero(edges == 1), np.flatnonzero(edges == -1) - 1)).tolist()


def presence(masks, items):
    mask = np.uint64(sum(1 << (i - 1) for i in set(items)))
    return (masks & mask) == mask


def ordinary_curve(occurs, width):
    prefix = np.r_[0, np.cumsum(occurs, dtype=np.int64)]
    starts = np.arange(len(occurs))
    return prefix[np.minimum(starts + width + 1, len(occurs))] - prefix[starts]


def directed_curve(left, right, width, lower, upper):
    """Count qualifying antecedents in each window; witnesses may be outside it."""
    xs, ys = np.flatnonzero(left), np.flatnonzero(right)
    indices = np.searchsorted(ys, xs + lower)
    xs, indices = xs[indices < len(ys)], indices[indices < len(ys)]
    ends = ys[indices]
    xs = xs[ends <= xs + upper]
    delta = np.zeros(len(left) + 1, dtype=np.int64)
    np.add.at(delta, np.maximum(0, xs - width), 1)
    np.add.at(delta, xs + 1, -1)
    return np.cumsum(delta)[:-1]


def literal_support(left, right, start, width, lower, upper):
    """Independent direct enumeration in one original window."""
    stop = min(len(left), start + width + 1)
    return sum(bool(right[t + lower:min(len(right), t + upper + 1)].any())
               for t in range(start, stop) if left[t])


def peak_witnesses(left, right, start, width, lower, upper):
    """Literal antecedent/witness pairs, including witnesses outside the window."""
    matches = []
    for t in range(start, min(len(left), start + width + 1)):
        if not left[t]:
            continue
        offsets = np.flatnonzero(right[t + lower:min(len(right), t + upper + 1)])
        if len(offsets):
            matches.append([t, t + lower + int(offsets[0])])
    return matches


def verify_curve(left, right, params, expected, seed=20261203):
    W, theta, lo, hi = (params[k] for k in ('window_span', 'threshold', 'min_lag', 'max_lag'))
    curve = directed_curve(left, right, W, lo, hi)
    assert components(curve, theta) == expected
    peak = int(np.argmax(curve))
    checks = set([0, len(left) - 1, peak] + random.Random(seed).sample(range(len(left)), min(40, len(left))))
    for a, b in expected[:10]:
        checks.update([max(0, a - 1), a, b, min(len(left) - 1, b + 1)])
    for s in checks:
        assert int(curve[s]) == literal_support(left, right, s, W, lo, hi)
    return curve, len(checks)


def read_output(folder, record):
    data = gzip.open(folder / 'outputs' / (record['output_sha256'] + '.jsonl.gz'), 'rb').read()
    assert hashlib.sha256(data).hexdigest() == record['output_sha256']
    rows = [json.loads(line) for line in data.splitlines()]
    assert len(rows) == record['patterns']
    pairs = [(r['left'], r['right']) for r in rows]
    assert pairs == sorted(pairs)
    assert len({(tuple(a), tuple(b)) for a, b in pairs}) == len(pairs)
    return rows


def report(folder, make_cases=True):
    manifest = json.loads((folder / 'manifest.json').read_text())
    cfg = manifest['config']
    if manifest.get('support_semantics') != 'antecedent-window-v2':
        raise ValueError('Legacy both-endpoint reports require their frozen reporter')
    assert manifest['execution_status'] == 'completed'
    assert digest(folder / 'worker') == manifest['binary_sha256']
    all_records = [json.loads(x) for x in (folder / 'records.jsonl').read_text().splitlines()]
    records = [r for r in all_records if r['measurement_valid']]
    assert len(records) == len(manifest['execution_order'])
    assert Counter(key(r['job']) for r in records) == Counter(key(j) for j in manifest['execution_order'])
    groups, outputs, conditions = defaultdict(set), {}, []
    for r in records:
        if r['status'] != 'ok':
            continue
        source = manifest['data'][r['job']['house']]['segments'][cfg['segment']]
        p = r['job']['params']
        group = key(dict(input=source['sha256'], params=p))
        assert group == r['equality_group'] and not r['metrics_enabled'] and r['exact_output_equal']
        groups[group].add(r['output_sha256'])
        if group not in outputs:
            rows = read_output(folder, r)
            for row in rows:
                assert row['left'] == sorted(set(row['left'])) and row['left']
                assert row['right'] == sorted(set(row['right'])) and row['right']
                assert [row['min_lag'], row['max_lag']] == [p['min_lag'], p['max_lag']]
                ranges = row['dense_start_ranges']
                assert ranges and all(0 <= a <= b < source['T'] for a, b in ranges)
                assert all(b + 1 < c for (_, b), (c, _) in zip(ranges, ranges[1:]))
                assert row['intervals'] == [[a, b + p['window_span']] for a, b in ranges]
            outputs[group] = rows
    assert all(len(v) == 1 for v in groups.values())
    for h in cfg['houses']:
        source = manifest['data'][h]['segments'][cfg['segment']]
        assert digest(source['path']) == source['sha256']
        for p in settings(cfg):
            trials = [r for r in records if r['job']['house'] == h and r['job']['params'] == p | {'max_length': None}]
            successful = [r for r in trials if r['status'] == 'ok']
            timing = {}
            for k in ['mining_seconds', 'worker_wall_seconds', 'wall_seconds', 'peak_rss_bytes', 'patterns', 'components']:
                v = [r[k] for r in successful]
                timing[k] = dict(mean=statistics.mean(v), sd=statistics.stdev(v) if len(v) > 1 else 0) if v else None
            conditions.append(dict(house=h, T=source['T'], params=p, statuses=dict(Counter(r['status'] for r in trials)),
                timing=timing, max_peak_rss_bytes=max((r['peak_rss_bytes'] for r in successful), default=0)))
    target = publish_metadata(folder, ['manifest.json', 'records.jsonl'])
    result = dict(run_id=folder.name, support_semantics='antecedent-window-v2',
        conditions=conditions, selected_records=len(records),
        executed_records=len(all_records), statuses=dict(Counter(r['status'] for r in records)),
        audit=dict(status='passed', equality_groups=len(groups), inputs_checked=len(cfg['houses'])),
        records_sha256=digest(folder / 'records.jsonl'), reporter_sha256=digest(Path(__file__)),
        case_selection=cfg['case_selection'])
    cases, condition_checks = [], []
    if make_cases and cfg['segment'] == 'evaluation':
        for house in cfg['houses']:
            meta = manifest['data'][house]
            source = meta['segments'][cfg['segment']]
            prepared = folder / 'inputs' / house / 'all.npy'
            assert digest(prepared) == meta['all_masks_sha256']
            masks = np.load(prepared, mmap_mode='r')[source['offset_minutes']:]
            for params in settings(cfg):
                group = key(dict(input=source['sha256'], params=params | {'max_length': None}))
                candidates = outputs.get(group, [])
                if not candidates:
                    condition_checks.append(dict(house=house, params=params, checked_patterns=0))
                    continue
                sample = min(candidates, key=lambda r: (
                    -sum(b - a + 1 for a, b in r['dense_start_ranges']), r['left'], r['right']))
                l, r = presence(masks, sample['left']), presence(masks, sample['right'])
                curve, checks = verify_curve(l, r, params, sample['dense_start_ranges'])
                peak = int(np.argmax(curve))
                witnesses = peak_witnesses(l, r, peak, params['window_span'], params['min_lag'], params['max_lag'])
                assert len(witnesses) == int(curve[peak])
                condition_checks.append(dict(house=house, params=params, checked_patterns=1,
                    left=sample['left'], right=sample['right'], all_dense_intervals_equal=True,
                    literal_windows_checked=checks, peak_start=peak, peak_support=int(curve[peak]),
                    outside_window_witnesses_at_peak=sum(u > peak + params['window_span'] for _, u in witnesses)))
                del curve
            p = cfg['base']
            group = key(dict(input=source['sha256'], params=p | {'max_length': None}))
            rows = outputs[group]
            indexed = {(tuple(r['left']), tuple(r['right'])): r for r in rows}
            selected = []
            for multiple in [False, True]:
                eligible = [r for r in rows if not (set(r['left']) & set(r['right']))
                            and (len(r['left']) + len(r['right']) > 2) == multiple]
                eligible.sort(key=lambda r: (-sum(b - a + 1 for a, b in r['dense_start_ranges']), r['left'], r['right']))
                selected.extend((multiple, rank + 1, r) for rank, r in enumerate(eligible[:3]))
            plot_case = next(((m, rank) for m, rank, _ in selected if m), (False, 1))
            names = {i: n for n, i in meta['dictionary'].items()}
            for multiple, rank, row in selected:
                left, right = presence(masks, row['left']), presence(masks, row['right'])
                W, theta, lo, hi = (p[k] for k in ['window_span', 'threshold', 'min_lag', 'max_lag'])
                reverse = indexed.get((tuple(row['right']), tuple(row['left'])))
                forward_curve, f_checks = verify_curve(left, right, p, row['dense_start_ranges'])
                reverse_curve, r_checks = verify_curve(right, left, p, reverse['dense_start_ranges'] if reverse else [])
                curves = dict(left=ordinary_curve(left, W), right=ordinary_curve(right, W),
                    cooccurrence=ordinary_curve(left & right, W), forward=forward_curve, reverse=reverse_curve)
                peak = int(np.argmax(curves['forward']))
                witnesses = peak_witnesses(left, right, peak, W, lo, hi)
                assert len(witnesses) == int(curves['forward'][peak])
                # Directly count ordinary occurrences at the displayed window too.
                for name, occurs in [('left', left), ('right', right), ('cooccurrence', left & right)]:
                    assert int(curves[name][peak]) == int(occurs[peak:peak+W+1].sum())
                case = dict(house=house, group='multi-item' if multiple else 'singleton', rank=rank,
                    left=row['left'], right=row['right'], left_names=[names[i] for i in row['left']],
                    right_names=[names[i] for i in row['right']],
                    dense_start_counts={k:int(np.count_nonzero(v >= theta)) for k,v in curves.items()},
                    forward_components=len(row['dense_start_ranges']),
                    dense_forward_without_cooccurrence=int(np.count_nonzero((curves['forward'] >= theta) & (curves['cooccurrence'] < theta))),
                    dense_forward_without_reverse=int(np.count_nonzero((curves['forward'] >= theta) & (curves['reverse'] < theta))),
                    dense_reverse_without_forward=int(np.count_nonzero((curves['reverse'] >= theta) & (curves['forward'] < theta))),
                    peak_start=peak, peak_timestamp=(datetime.fromisoformat(source['origin']) + timedelta(minutes=peak)).isoformat(),
                    support_at_peak={k:int(v[peak]) for k,v in curves.items()},
                    checked_windows=dict(forward=f_checks, reverse=r_checks),
                    peak_witness_pairs=witnesses,
                    outside_window_witnesses_at_peak=sum(u > peak + W for _, u in witnesses),
                    plotted=(multiple, rank) == plot_case,
                    dense_start_ranges=row['dense_start_ranges'], intervals=row['intervals'])
                cases.append(case)
                if (multiple, rank) == plot_case:
                    plot(target, house, masks, case, curves, meta, p)
    result['cases'] = cases
    result['condition_checks'] = condition_checks
    result['execution_status'] = 'completed' if all(r['status'] == 'ok' for r in records) else 'has_failures'
    result['audit']['case_curves_checked'] = len(cases) * 2
    result['audit']['condition_curves_checked'] = sum(c['checked_patterns'] for c in condition_checks)
    write_json(target / 'report.json', result)
    lines = [f'# {folder.name}', '', f'{len(records)} selected trials; {result["statuses"]}; {len(groups)} exact-output groups.',
             '', 'Mean ± sample SD across fresh processes on the same fixed input (not across datasets).', '',
             '| House | W | θ | G | Mining seconds | Max RSS MiB | Patterns |', '|---|---:|---:|---|---:|---:|---:|']
    for c in conditions:
        p, t = c['params'], c['timing']
        lines.append(f'| {c["house"]} | {p["window_span"]} | {p["threshold"]} | [{p["min_lag"]},{p["max_lag"]}] | '
                     f'{t["mining_seconds"]["mean"]:.4f} ± {t["mining_seconds"]["sd"]:.4f} | '
                     f'{c["max_peak_rss_bytes"]/2**20:.1f} | {t["patterns"]["mean"]:,.0f} |')
    lines += ['', '## Prespecified cases', '', '| House | Group/rank | X → Y | Dense starts | Forward dense, union not dense | At peak: X / Y / union / forward / reverse |', '|---|---|---|---:|---:|---|']
    for c in cases:
        lines.append(f'| {c["house"]} | {c["group"]}/{c["rank"]} | {", ".join(c["left_names"])} → {", ".join(c["right_names"])} | '
            f'{c["dense_start_counts"]["forward"]:,} | {c["dense_forward_without_cooccurrence"]:,} | '
            + ' / '.join(str(c['support_at_peak'][k]) for k in ['left','right','cooccurrence','forward','reverse']) + ' |')
    (target / 'summary.md').write_text('\n'.join(lines) + '\n')
    if cfg['segment'] == 'evaluation':
        register(folder, target, manifest, result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['conditions','cases']}, indent=2))


def register(folder, target, manifest, result):
    path = ROOT / 'experiments/registry/experiments.csv'
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    rows = [r for r in rows if (r['run_id'], r['stage']) != (folder.name, 'EX-4')]
    status = result['statuses']
    completed = sum(c['statuses'] == {'ok': manifest['config']['repetitions']} for c in result['conditions'])
    rows.append(dict(run_id=folder.name, stage='EX-4', status=result['execution_status'],
        expected_conditions=len(result['conditions']), completed_conditions=completed,
        failed_conditions=len(result['conditions'])-completed, pending_conditions=0,
        successful_records=status.get('ok',0), timeout_records=status.get('timeout',0),
        memory_limit_records=status.get('memory_limit',0), unavailable_records=status.get('unavailable',0),
        error_records=status.get('error',0), invalid_output_records=status.get('invalid_output',0),
        report_path=str((target/'report.json').relative_to(ROOT)), records_sha256=result['records_sha256'],
        updated_at_utc=datetime.now(timezone.utc).isoformat(), source_run_dir=str(folder.relative_to(ROOT))))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def plot(target, house, masks, case, curves, meta, params):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    peak, width = case['peak_start'], params['window_span']
    lo, hi = max(0, peak - width), min(len(masks), peak + 2 * width + params['max_lag'] + 1)
    x = (np.arange(lo, hi) - peak) / 60
    blue, cyan = '#245780', '#4c9ec4'
    names = {i:n for n,i in meta['dictionary'].items()}
    with plt.rc_context({'font.family':'sans-serif', 'font.sans-serif':['YuGothic','DejaVu Sans'],
                         'font.size':9, 'axes.grid':False, 'pdf.fonttype':3}):
        fig, axes = plt.subplots(3, 1, figsize=(5.0, 4.0), sharex=True,
            gridspec_kw={'height_ratios':[1,1.35,.65]}, layout='constrained')
        labels = case['left'] + case['right']
        for y, item in enumerate(labels):
            ts = np.flatnonzero(presence(masks[lo:hi], [item])) + lo
            axes[0].vlines((ts-peak)/60, y-.28, y+.28,
                          color=blue if item in case['left'] else cyan, lw=.65)
        axes[0].set_yticks(range(len(labels)), [names[i] for i in labels], fontsize=8)
        axes[0].axvspan(0, width/60, color=blue, alpha=.08)
        axes[0].set_ylabel('イベント')
        axes[0].set_title(house + ': {' + ', '.join(case['left_names']) + '} → {' + ', '.join(case['right_names']) + '}', fontsize=9)
        for name, label, color, style in [
                ('left','前件 X','#888888',':'),
                ('cooccurrence','同時共起 X ∪ Y','#555555','-.'),
                ('forward','X → Y',blue,'-'),('reverse','Y → X',cyan,'--')]:
            axes[1].plot(x,curves[name][lo:hi],label=label,color=color,ls=style,lw=1.1)
        axes[1].axhline(params['threshold'],color='black',ls=':',lw=.8)
        axes[1].set_ylabel('窓内出現数')
        axes[1].legend(loc='upper left',ncol=2,fontsize=7,frameon=False)
        axes[1].set_ylim(0, max(curves['left'][lo:hi].max(), params['threshold'])*1.35)
        for y, field, color in [(1,'dense_start_ranges',blue),(0,'intervals',cyan)]:
            segments=[((max(a,lo)-peak)/60,(min(b,hi-1)-max(a,lo)+1)/60)
                      for a,b in case[field] if a<hi and b>=lo]
            axes[2].broken_barh(segments,(y-.17,.34),facecolors=color,edgecolors='none')
        axes[2].set_yticks([0,1],['被覆区間','密集区間'],fontsize=8)
        axes[2].set_ylim(-.5,1.5)
        axes[2].set_xlabel('基準時刻からの経過時間 (h)')
        for ax in axes:
            ax.axvline(0,color='black',ls='--',lw=.65)
            ax.set_xlim((lo-peak)/60,(hi-1-peak)/60)
            ax.grid(False)
            ax.spines[:].set_visible(True)
        for ext in ('pdf','png'):
            fig.savefig(target/f'ex4_{house}.{ext}',dpi=200,bbox_inches='tight',pad_inches=.04)
        plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    args = parser.parse_args()
    report(ROOT / 'runs' / args.run_id)
