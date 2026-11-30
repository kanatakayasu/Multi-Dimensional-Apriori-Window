"""Seed-level aggregation and standalone figures from completed trial records."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import statistics

from experiments.thesis.runtime import digest, write_json

ROOT = Path(__file__).resolve().parents[2]
LABELS = {'full': 'Full', 'parent-only': 'Parent-only', 'left-only': 'Left-only',
          'no-interval': 'No-interval', 'start-scan': 'Start-scan',
          'naive': 'Naive', 'stride-only': 'Stride-only', 'pruning-only': 'Pruning-only'}


def describe(values):
    values = list(values)
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values) if len(values) > 1 else 0,
                min=min(values), max=max(values), n=len(values)) if values else None


def aggregate(manifest, records):
    by_condition = defaultdict(list)
    for record in records:
        by_condition[record['job']['condition']].append(record)
    result = []
    seeds = [manifest['config']['pilot_seed']] if manifest['pilot'] else manifest['config']['seeds']
    reps = 1 if manifest['pilot'] else manifest['config']['repetitions']
    numeric = ['mining_seconds', 'prepass_seconds', 'worker_wall_seconds', 'wall_seconds',
               'peak_rss_bytes', 'patterns', 'components', 'output_bytes']
    for condition in manifest['conditions']:
        trials = by_condition[condition['id']]
        timing = [r for r in trials if r['job']['mode'] == 'timing']
        metrics = [r for r in trials if r['job']['mode'] == 'metrics' and r['status'] == 'ok']
        per_seed = []
        for seed in seeds:
            rows = [r for r in timing if r['job']['seed'] == seed and r['status'] == 'ok']
            if len(rows) != reps:
                continue
            values = {k: statistics.mean(r[k] for r in rows) for k in numeric
                      if all(r.get(k) is not None for r in rows)}
            values['max_peak_rss_bytes'] = max(r.get('peak_rss_bytes') or 0 for r in rows)
            per_seed.append(dict(seed=seed, values=values))
        summary = {k: describe(s['values'][k] for s in per_seed if k in s['values']) for k in numeric}
        counts = sorted({k for r in metrics for k in r['metrics']['counters']})
        counters = {k: describe(r['metrics']['counters'].get(k, 0) for r in metrics) for k in counts}
        ordinary_evaluations = describe(r['ordinary_window_evaluations'] for r in metrics)
        result.append(condition | dict(timing_statuses=dict(Counter(r['status'] for r in timing)),
            metric_statuses=dict(Counter(r['status'] for r in trials if r['job']['mode'] == 'metrics')),
            complete_seeds=len(per_seed), expected_seeds=len(seeds), per_seed=per_seed,
            timing=summary, counters=counters, ordinary_window_evaluations=ordinary_evaluations,
            max_peak_rss_bytes=max((r.get('peak_rss_bytes') or 0 for r in timing if r['status'] == 'ok'), default=0)))
    return result


def mean(row, metric, counter=False):
    value = row['counters' if counter else 'timing'].get(metric)
    return value['mean'] if value else None


def fmt(row, metric, scale=1):
    value = row['timing'].get(metric)
    return f'{value["mean"]*scale:.3f} ± {value["sd"]*scale:.3f}' if value else 'unavailable'


def csv_file(path, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def plots(folder, rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullLocator
    import numpy as np
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    main = [r for r in rows if r['stage'] == 'EX-3' and r['ordinary_variant'] == 'full']
    variants = ['no-interval', 'left-only', 'parent-only', 'full', 'start-scan']
    colors = ['#888888', '#e69f00', '#009e73', '#0072b2', '#cc79a7']
    fig, axs = plt.subplots(1, 5, figsize=(16, 3.6), layout='constrained')
    for ax, profile in zip(axs, ['localized', 'misaligned', 'fragmented', 'dense', 'shuffled']):
        for x, (variant, color) in enumerate(zip(variants, colors)):
            row = next(r for r in main if r['source']['profile'] == profile and r['variant'] == variant)
            value = row['timing']['mining_seconds']
            if value:
                ax.bar(x, value['mean'], yerr=value['sd'], color=color, capsize=3)
        ax.set_title(profile.capitalize())
        ax.set_xticks(range(5), [LABELS[v] for v in variants], rotation=65, ha='right')
        ax.set_ylabel('Mining time (s)')
        ax.set_ylim(bottom=0)
    fig.savefig(folder / 'ex3_ablation.png', dpi=180)
    fig.savefig(folder / 'ex3_ablation.pdf')
    plt.close(fig)
    for metric, ylabel, filename in [('mining_seconds', 'Mining time (s)', 'ex4_time'),
                                      ('peak_rss_bytes', 'Peak RSS (MiB)', 'ex4_memory'),
                                      ('patterns', 'Output patterns', 'ex4_output')]:
        fig, axs = plt.subplots(2, 3, figsize=(11, 6.4), layout='constrained')
        for ax, axis in zip(axs.flat, ['T', 'N', 'W', 'theta', 'max_lag', 'min_lag']):
            for variant, color in [('full', '#0072b2'), ('parent-only', '#009e73')]:
                data = [(a['value'], r['timing'][metric]) for r in rows
                        if r['stage'] == 'EX-4' and r['variant'] == variant
                        for a in r['axes'] if a['axis'] == axis and r['timing'][metric]]
                data.sort(key=lambda v: v[0])
                if not data:
                    continue
                scale = 1 / 2**20 if metric == 'peak_rss_bytes' else 1
                ax.errorbar([x for x, y in data], [y['mean']*scale for x, y in data],
                            yerr=[y['sd']*scale for x, y in data], label=LABELS[variant],
                            color=color, marker='o', capsize=3)
            if axis in ('T', 'N'):
                ax.set_xscale('log')
            if axis == 'N':
                ticks = sorted({a['value'] for r in rows if r['stage'] == 'EX-4'
                                for a in r['axes'] if a['axis'] == axis})
                ax.set_xticks(ticks, [str(x) for x in ticks])
                ax.xaxis.set_minor_locator(NullLocator())
            ax.set_xlabel({'theta': 'Threshold θ', 'max_lag': 'Upper lag (lower = 1)',
                           'min_lag': 'Lower lag (upper = 24)'}.get(axis, axis))
            ax.set_ylabel(ylabel)
            ax.set_ylim(bottom=0)
            ax.grid(alpha=.2)
        axs.flat[0].legend()
        fig.savefig(folder / f'{filename}.png', dpi=180)
        fig.savefig(folder / f'{filename}.pdf')
        plt.close(fig)


def report(run_folder):
    manifest = json.loads((run_folder / 'manifest.json').read_text())
    record_path = run_folder / 'analysis_records.jsonl'
    if not record_path.exists():
        record_path = run_folder / 'records.jsonl'
    records = [json.loads(line) for line in record_path.read_text().splitlines()]
    remeasurements = manifest.get('remeasurements')
    rows = aggregate(manifest, records)
    folder = ROOT / 'experiments/reports' / manifest['run_id']
    folder.mkdir(parents=True, exist_ok=True)
    summaries = dict(run_id=manifest['run_id'], pilot=manifest['pilot'],
        reporter_sha256=digest(Path(__file__)),
        statuses=dict(Counter(r['status'] for r in records)), expected_records=len(manifest['execution_order']),
        completed_records=len(records), records_sha256=digest(record_path), conditions=rows,
        remeasurements=remeasurements,
        exact_comparisons=dict(directed=sum(r.get('exact_output_equal', False) for r in records),
                              ordinary=sum(r.get('ordinary_equal', False) for r in records)),
        failures=[dict(job=r['job'], status=r['status'], error=r.get('error_tail'))
                  for r in records if r['status'] != 'ok'])
    write_json(folder / 'report.json', summaries)
    shutil.copy2(run_folder / 'manifest.json', folder / 'manifest.json')
    shutil.copy2(record_path, folder / 'records.jsonl')
    if remeasurements:
        shutil.copy2(run_folder / 'records.jsonl', folder / 'original_records.jsonl')
        for name in ('replacement_records.jsonl', 'remeasurements.json', 'compile_overlap.json'):
            shutil.copy2(run_folder / name, folder / name)
    trials = []
    counts = []
    for record in records:
        row = dict(**record['job'], stage=record['stage'], status=record['status'],
                   remeasured=record.get('remeasured', False),
                   input_sha256=record['input_sha256'], output_sha256=record.get('output_sha256'))
        for field in ['mining_seconds', 'prepass_seconds', 'worker_wall_seconds', 'wall_seconds',
                      'peak_rss_bytes', 'sampled_peak_tree_rss_bytes', 'patterns', 'components',
                      'output_bytes', 'exact_output_equal', 'ordinary_equal', 'ordinary_sha256']:
            row[field] = record.get(field)
        trials.append(row)
        if record.get('metrics'):
            counts.append(dict(**record['job'], stage=record['stage'],
                ordinary_window_evaluations=record['ordinary_window_evaluations'],
                **record['metrics']['counters'],
                generated_by_size=json.dumps(record['metrics']['generated_by_size']),
                evaluated_by_size=json.dumps(record['metrics']['evaluated_by_size'])))
    csv_file(folder / 'trials.csv', trials)
    csv_file(folder / 'metrics.csv', counts)
    plots(folder, rows)
    lines = [f'# TAIMMA EX-3 / EX-4: {manifest["run_id"]}', '',
        f'**{"Pilot; not main results" if manifest["pilot"] else "Main measurement"}.** '
        f'{len(records)}/{len(manifest["execution_order"])} planned trials selected for analysis. Statuses: `{summaries["statuses"]}`. '
        f'{len(remeasurements["replacement_jobs"]) if remeasurements else 0} additional timing trials were run as replacements; '
        'all original records are retained.', '',
        'Each successful condition is averaged within each input seed first, then summarized as mean ± sample SD between seeds. '
        'A seed contributes to runtime summaries only when all its timing repetitions complete. '
        'Instrumented runs are separate and are never included in runtime summaries.', '',
        'The closed window is [s,s+W]. Support counts distinct antecedent times with at least one simultaneous '
        'consequent in the inclusive lag range, with both endpoints in the window. Shared items and self-transitions are allowed. '
        'No pattern-size cap is applied. All successful runs are checked against the complete sorted output, including both start components and coverage.', '',
        'Mining time includes the ordinary Apriori-Window prepass, postings/cache construction, directed search, result collection and sorting. '
        'Input parsing and result serialization are excluded and recorded separately in worker wall time. '
        'Harness wall time additionally includes process startup and monitoring. '
        'Peak RSS includes input and retained output. Worker processes run serially with one Rayon thread; no cache flush or hidden warmup.', '',
        f'Environment: {manifest["environment"]["cpu"]}; {manifest["environment"]["platform"]}; '
        f'RAM {int(manifest["environment"].get("memory") or 0)/2**30:.1f} GiB. Release build, Rust '
        f'`{manifest["environment"]["rustc"].splitlines()[0]}`.', '',
        'EX-4 compares Full with Parent-only, an internal ablation. External/EX-2 methods have not been measured in this run. '
        'Ordinary Apriori-Window is a component of the proposed framework.', '',
        '## EX-3: directed mechanisms', '',
        f'All profiles use T={manifest["config"]["ex3"].get("T", manifest["config"]["base"]["T"])}; '
        'N=24, W=120, θ=10, G=[1,12]. The shuffled control preserves exact item counts and the basket-size histogram.', '',
        'Shuffling also changes directed witnesses and output size, so this is a marginal-frequency control, '
        'not an isolation of locality alone. Misaligned changes the background of reserved items. '
        'Mechanism comparisons therefore use the same input within each profile.', '',
        '| Profile | Variant | Total s | Prepass s | Max RSS MiB | Patterns (mean) | Complete seeds |',
        '|---|---|---:|---:|---:|---:|---:|']
    for row in rows:
        if row['stage'] == 'EX-3' and row['ordinary_variant'] == 'full':
            lines.append(f'| {row["source"]["profile"]} | {LABELS[row["variant"]]} | {fmt(row,"mining_seconds")} | '
                         f'{fmt(row,"prepass_seconds")} | {row["max_peak_rss_bytes"]/2**20:.1f} | '
                         f'{mean(row,"patterns")} | {row["complete_seeds"]}/{row["expected_seeds"]} |')
    lines += ['', '![EX-3 runtimes](ex3_ablation.png)', '', '### Mechanism counters', '',
        'Counters are means over one instrumented process per input seed. Candidate totals refer to each configuration’s own '
        'candidate population; generated counts precede parent/range checks, while rejected left extensions count attempts before deduplication. '
        'Smaller candidate-start totals do not imply fewer posting entries read. The current matcher scans full posting lists of surviving candidates.', '',
        '| Profile | Variant | Generated | Evaluated | Candidate starts | Components r | Clipped pieces h | Endpoints |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        if row['stage'] == 'EX-3' and row['ordinary_variant'] == 'full':
            values = [mean(row, k, True) or 0 for k in ['generated','evaluated','candidate_starts',
                                                     'candidate_components','clipped_pieces','distinct_endpoints']]
            lines.append(f'| {row["source"]["profile"]} | {LABELS[row["variant"]]} | ' +
                         ' | '.join(f'{v:,.1f}' for v in values) + ' |')
    lines += ['', '### Ordinary prepass ablation', '',
        'Directed search is Full in every row. The complete ordinary output is also checked across variants. '
        'These are fresh TAIMMA measurements, not transferred AROB results.', '',
        '| Profile | Ordinary variant | Prepass s | Total s | Ordinary window evaluations |',
        '|---|---|---:|---:|---:|']
    for row in rows:
        if row['stage'] == 'EX-3' and row['variant'] == 'full' and row['source']['profile'] != 'shuffled':
            evaluations = row['ordinary_window_evaluations']
            lines.append(f'| {row["source"]["profile"]} | {LABELS[row["ordinary_variant"]]} | '
                         f'{fmt(row,"prepass_seconds")} | {fmt(row,"mining_seconds")} | '
                         f'{evaluations["mean"] if evaluations else "unavailable"} |')
    lines += ['', '## EX-4: one-factor sensitivity', '',
        'Base: T=100000, N=24, W=120, θ=10, G=[1,12]. For the lower-lag sweep the upper lag is fixed at 24. '
        'Duplicate parameter settings share one measured condition, with all axis labels retained. '
        'Increasing the lag range can change the number of output patterns; these full-mining plots do not isolate dependence on lag width.', '',
        '| Axis settings | Variant | Total s | Max RSS MiB | Patterns (mean) | Complete seeds |',
        '|---|---|---:|---:|---:|---:|']
    for row in rows:
        if row['stage'] == 'EX-4':
            axes = ', '.join(f'{a["axis"]}={a["value"]}' for a in row['axes'])
            lines.append(f'| {axes} | {LABELS[row["variant"]]} | {fmt(row,"mining_seconds")} | '
                         f'{row["max_peak_rss_bytes"]/2**20:.1f} | {mean(row,"patterns")} | '
                         f'{row["complete_seeds"]}/{row["expected_seeds"]} |')
    lines += ['', '![EX-4 runtimes](ex4_time.png)', '', '![EX-4 RSS](ex4_memory.png)', '',
        '![EX-4 output size](ex4_output.png)', '', '## Artifacts and reproduction', '',
        '- [All trials](trials.csv), [mechanism counts](metrics.csv), [structured summaries](report.json).',
        '- [Frozen manifest](manifest.json): settings, input statistics/hashes, execution order, source and binary hashes, environment.',
        '- [Raw records](records.jsonl): timing/counter processes, statuses, resource limits and equality checks.',
        f'- Full compressed outputs, input files, per-process logs, binaries and source snapshots: `runs/{manifest["run_id"]}/` (local, gitignored).',
        '- `python3 experiments/run/taimma_experiments.py --run-id taimma-NEW` after building both release workers.',
        '- `--report-only` rebuilds tables/figures; `--resume` requires unchanged frozen sources, binaries and config.', '',
        'Failure records are retained, including resource limit and stderr. No threshold or pattern cap is changed to hide a failure. '
        'See the implementation documentation for exact build commands and counter definitions.', '']
    if remeasurements:
        lines += ['## Measurement interruptions', '',
            f'{len(remeasurements["replacement_jobs"])} timing trials overlapped the declared manuscript compilation/verification '
            'interval or showed a difference exceeding 5 seconds between civil elapsed time and the monotonic execution clock. '
            'They were repeated after the main run with the same frozen binary, inputs and settings. '
            'All original trials are retained in [original_records.jsonl](original_records.jsonl); '
            'the primary tables use the replacement for every affected job, selected solely by these timing-integrity rules. '
            'The counter runs remain unchanged. '
            'The [selection ledger](remeasurements.json) and [replacement trials](replacement_records.jsonl) record this adjustment.', '']
    if (folder / 'audit.json').exists():
        lines += ['## Output audit', '',
            'The [audit record](audit.json) verifies complete compressed outputs, input statistics, '
            'timing selection, counter accounting, parameter monotonicity and paired per-size candidate counts. '
            'Its hashes identify the audited records and audit script.', '']
    (folder / 'summary.md').write_text('\n'.join(lines))
    if not manifest['pilot']:
        update_registry(manifest, records, folder)
    print(f'Report: {folder}', flush=True)
    return folder


def update_registry(manifest, records, folder):
    registry = ROOT / 'experiments/registry/experiments.csv'
    with registry.open(newline='') as source:
        reader = csv.DictReader(source)
        keys = reader.fieldnames
        previous = [row for row in reader if row['run_id'] != manifest['run_id']]
    for stage in ('EX-3', 'EX-4'):
        conditions = [row for row in manifest['conditions'] if row['stage'] == stage]
        trials = [r for r in records if r['stage'] == stage]
        counts = Counter(r['status'] for r in trials)
        failed = {r['job']['condition'] for r in trials if r['status'] != 'ok'}
        completed = 0
        for row in conditions:
            expected = sum(job['condition'] == row['id'] for job in manifest['execution_order'])
            got = [r for r in trials if r['job']['condition'] == row['id']]
            if len(got) == expected and row['id'] not in failed:
                completed += 1
        previous.append(dict(run_id=manifest['run_id'], stage=stage,
            status='completed' if completed == len(conditions) else 'has_failures',
            expected_conditions=len(conditions), completed_conditions=completed,
            failed_conditions=len(failed), pending_conditions=len(conditions)-completed-len(failed),
            successful_records=counts['ok'], timeout_records=counts['timeout'],
            memory_limit_records=counts['memory_limit'], unavailable_records=counts['unavailable'],
            error_records=counts['error'], invalid_output_records=counts['invalid_output'],
            report_path=str((folder / 'report.json').relative_to(ROOT)),
            records_sha256=digest(folder / 'records.jsonl'), updated_at_utc=datetime.now(timezone.utc).isoformat(),
            source_run_dir=str((ROOT / 'runs' / manifest['run_id']).relative_to(ROOT))))
    with registry.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=keys)
        writer.writeheader()
        writer.writerows(previous)
