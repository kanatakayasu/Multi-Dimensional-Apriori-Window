"""Audit EX-5, select cases by the frozen rule, and plot original event times."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta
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
    """One contribution per left time; endpoints must lie in the same window."""
    xs, ys = np.flatnonzero(left), np.flatnonzero(right)
    indices = np.searchsorted(ys, xs + lower)
    xs, indices = xs[indices < len(ys)], indices[indices < len(ys)]
    ends = ys[indices]
    valid = ends <= xs + min(width, upper)
    xs, ends = xs[valid], ends[valid]
    delta = np.zeros(len(left) + 1, dtype=np.int64)
    np.add.at(delta, np.maximum(0, ends - width), 1)
    np.add.at(delta, xs + 1, -1)
    return np.cumsum(delta)[:-1]


def literal_support(left, right, start, width, lower, upper):
    """Independent direct enumeration in one original window."""
    stop = min(len(left), start + width + 1)
    return sum(bool(right[max(start, t + lower):min(stop, t + upper + 1)].any())
               for t in range(start, stop) if left[t])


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
    result = dict(run_id=folder.name, conditions=conditions, selected_records=len(records),
        executed_records=len(all_records), statuses=dict(Counter(r['status'] for r in records)),
        audit=dict(status='passed', equality_groups=len(groups), inputs_checked=len(cfg['houses'])),
        records_sha256=digest(folder / 'records.jsonl'), reporter_sha256=digest(Path(__file__)),
        case_selection=cfg['case_selection'])
    cases = []
    if make_cases and cfg['segment'] == 'evaluation':
        for house in cfg['houses']:
            meta = manifest['data'][house]
            source = meta['segments'][cfg['segment']]
            prepared = ROOT / cfg['prepared_data'] / house / 'all.npy'
            assert digest(prepared) == meta['all_masks_sha256']
            masks = np.load(prepared, mmap_mode='r')[source['offset_minutes']:]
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
                curves = dict(left=ordinary_curve(left, W), right=ordinary_curve(right, W),
                    cooccurrence=ordinary_curve(left & right, W),
                    forward=directed_curve(left, right, W, lo, hi),
                    reverse=directed_curve(right, left, W, lo, hi))
                assert components(curves['forward'], theta) == row['dense_start_ranges']
                reverse = indexed.get((tuple(row['right']), tuple(row['left'])))
                assert components(curves['reverse'], theta) == (reverse['dense_start_ranges'] if reverse else [])
                peak = int(np.argmax(curves['forward']))
                checks = set([0, len(masks) - 1, peak] + random.Random(20261130).sample(range(len(masks)), 40))
                for a, b in row['dense_start_ranges'][:10]:
                    checks.update([max(0, a - 1), a, b, min(len(masks) - 1, b + 1)])
                for s in checks:
                    assert curves['forward'][s] == literal_support(left, right, s, W, lo, hi)
                    assert curves['reverse'][s] == literal_support(right, left, s, W, lo, hi)
                case = dict(house=house, group='multi-item' if multiple else 'singleton', rank=rank,
                    left=row['left'], right=row['right'], left_names=[names[i] for i in row['left']],
                    right_names=[names[i] for i in row['right']],
                    dense_start_counts={k:int(np.count_nonzero(v >= theta)) for k,v in curves.items()},
                    forward_components=len(row['dense_start_ranges']),
                    dense_forward_without_cooccurrence=int(np.count_nonzero((curves['forward'] >= theta) & (curves['cooccurrence'] < theta))),
                    peak_start=peak, peak_timestamp=(datetime.fromisoformat(source['origin']) + timedelta(minutes=peak)).isoformat(),
                    support_at_peak={k:int(v[peak]) for k,v in curves.items()}, checked_windows=len(checks),
                    dense_start_ranges=row['dense_start_ranges'], intervals=row['intervals'])
                cases.append(case)
                if (multiple, rank) == plot_case:
                    plot(target, house, masks, case, curves, meta, p)
    result['cases'] = cases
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
    print(json.dumps({k:v for k,v in result.items() if k not in ['conditions','cases']}, indent=2))


def plot(target, house, masks, case, curves, meta, params):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    peak, width = case['peak_start'], params['window_span']
    lo, hi = max(0, peak - width), min(len(masks), peak + 2 * width + 1)
    x = (np.arange(lo, hi) - peak) / 60
    fig, axes = plt.subplots(3, 1, figsize=(8.2, 6.6), sharex=True, gridspec_kw={'height_ratios':[1,1.2,1.2]})
    labels = case['left'] + case['right']
    names = {i:n for n,i in meta['dictionary'].items()}
    for y, item in enumerate(labels):
        ts = np.flatnonzero(presence(masks[lo:hi], [item])) + lo
        axes[0].vlines((ts - peak) / 60, y - .3, y + .3, color='#0072B2' if item in case['left'] else '#D55E00', lw=.7)
    axes[0].set_yticks(range(len(labels)), [names[i] for i in labels])
    axes[0].axvspan(0, width / 60, color='gray', alpha=.12, label='Window at marked start')
    axes[0].set_title(house + ': {' + ', '.join(case['left_names']) + '} → {' + ', '.join(case['right_names']) + '}')
    for k, label, color in [('left','Ordinary X','#0072B2'),('right','Ordinary Y','#009E73'),('cooccurrence','Ordinary X ∪ Y','#999999')]:
        axes[1].plot(x, curves[k][lo:hi], label=label, color=color, lw=1.4)
    for k, label, color in [('forward','X → Y','#D55E00'),('reverse','Y → X','#CC79A7')]:
        axes[2].plot(x, curves[k][lo:hi], label=label, color=color, lw=1.4)
    for ax in axes[1:]:
        ax.axhline(params['threshold'], color='black', ls=':', lw=1, label='Threshold')
        ax.set_ylabel('Distinct start events')
    for ax in axes:
        ax.axvline(0, color='black', ls='--', lw=.8)
        ax.grid(alpha=.15)
        ax.legend(loc='upper right', fontsize=7, ncol=2)
    axes[2].set_xlabel('Hours from ' + case['peak_timestamp'].replace('T', ' ') + '\n(top: event time; lower panels: window start time)')
    fig.tight_layout()
    fig.savefig(target / f'ex5_{house}.pdf', bbox_inches='tight')
    fig.savefig(target / f'ex5_{house}.png', dpi=160, bbox_inches='tight')
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id')
    args = parser.parse_args()
    report(ROOT / 'runs' / args.run_id)
