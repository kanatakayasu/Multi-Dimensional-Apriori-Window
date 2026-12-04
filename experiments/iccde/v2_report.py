"""Report current EX-2/3 without importing historical experimental conclusions."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import shutil

from experiments.taimma.report import aggregate, csv_file, fmt, mean
from experiments.taimma.runner import ROOT, key
from experiments.thesis.runtime import digest, write_json

LABELS = {'full': 'Full', 'start-scan': 'No-skip', 'no-interval': 'No-interval',
          'no-interval-no-skip': 'No-interval + No-skip', 'left-only': 'Left-only', 'parent-only': 'Parent-only'}


def audit(folder, manifest, records):
    expected = {key(j) for j in manifest['execution_order']}
    actual = [key(r['job']) for r in records]
    assert len(actual) == len(set(actual)), 'duplicate trial jobs'
    assert set(actual) <= expected, 'unexpected trial jobs'
    hashes = {r['output_sha256'] for r in records if r['status'] == 'ok'}
    hashes |= {r['ordinary_sha256'] for r in records if r.get('ordinary_sha256')}
    for sha in hashes:
        h = hashlib.sha256()
        with gzip.open(folder / 'outputs' / f'{sha}.jsonl.gz', 'rb') as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b''):
                h.update(chunk)
        assert h.hexdigest() == sha, 'archive hash mismatch'
    groups = {}
    for r in records:
        if r['status'] != 'ok':
            continue
        assert r['exact_output_equal']
        group = r['equality_group']
        assert groups.setdefault(group, r['output_sha256']) == r['output_sha256']
        if r['job']['mode'] == 'metrics':
            assert r['counter_invariants_ok']
    by_condition = {r['id']: r for r in manifest['conditions']}
    paired_counters = {}
    for r in records:
        if r['status'] != 'ok' or r['job']['mode'] != 'metrics':
            continue
        c = by_condition[r['job']['condition']]
        if c['ordinary_variant'] != 'full' or c['variant'] not in (
                'full', 'start-scan', 'no-interval', 'no-interval-no-skip'):
            continue
        family = 'restricted' if c['variant'] in ('full', 'start-scan') else 'unrestricted'
        group = (r['equality_group'], family)
        counters = {k: v for k, v in r['metrics']['counters'].items()
                    if k not in ('stride_evaluations', 'stride_skipped_starts', 'start_evaluations')}
        assert paired_counters.setdefault(group, counters) == counters, 'skip ablation changed candidate/matching work'
    for meta in manifest['inputs'].values():
        assert digest(meta['path']) == meta['sha256']
    for mode, meta in manifest['binaries'].items():
        assert digest(folder / 'bin' / mode) == meta['sha256']
    for rel, sha in manifest['sources'].items():
        assert digest(folder / 'source' / rel) == sha
    return dict(expected_records=len(expected), completed_records=len(actual),
        complete=len(actual) == len(expected), output_archives_checked=len(hashes),
        exact_equality_groups=len(groups), exact_output_mismatches=0,
        metric_invariant_failures=0, paired_candidate_counter_groups=len(paired_counters),
        input_files_checked=len(manifest['inputs']),
        frozen_sources_checked=len(manifest['sources']), frozen_binaries_checked=len(manifest['binaries']))


def plots(folder, rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
    variants = ['full', 'start-scan', 'no-interval', 'no-interval-no-skip']
    colors = ['#0072B2', '#D55E00', '#009E73', '#777777']
    fig, axs = plt.subplots(1, 5, figsize=(14, 3.8), layout='constrained')
    for ax, profile in zip(axs, ['localized', 'misaligned', 'fragmented', 'dense', 'shuffled']):
        for x, (v, color) in enumerate(zip(variants, colors)):
            r = next(r for r in rows if r['stage'] == 'EX-2' and r['source']['profile'] == profile
                     and r['variant'] == v and r['ordinary_variant'] == 'full')
            y = r['timing']['mining_seconds']
            if y:
                ax.bar(x, y['mean'], yerr=y['sd'], color=color, capsize=2)
        ax.set_title(profile)
        ax.set_yscale('log')
        ax.set_ylabel('Mining time (s)')
        ax.set_xticks(range(4), [LABELS[v] for v in variants], rotation=55, ha='right')
    for suffix in ('png', 'pdf'):
        fig.savefig(folder / f'ex2_ablation.{suffix}', dpi=180)
    plt.close(fig)
    panels = [('T', 'localized'), ('T', 'fragmented'), ('N', 'localized'), ('N', 'fragmented'),
              ('W', 'localized'), ('theta', 'localized'), ('lag_width', 'localized'), ('lag_offset', 'localized')]
    for metric, ylabel, scale, filename in [('mining_seconds', 'Mining time (s)', 1, 'time'),
            ('peak_rss_bytes', 'Observed peak RSS (MiB)', 2**-20, 'memory'),
            ('patterns', 'Output patterns', 1, 'patterns'), ('components', 'Dense-start components', 1, 'components')]:
        fig, axs = plt.subplots(2, 4, figsize=(14, 6.5), layout='constrained')
        for ax, (axis, profile) in zip(axs.flat, panels):
            selected = variants[:3] if metric in ('mining_seconds', 'peak_rss_bytes') else ['full']
            for v, color in zip(selected, colors):
                points = []
                for r in rows:
                    if r['stage'] != 'EX-3' or r['variant'] != v or r['source']['profile'] != profile:
                        continue
                    for a in r['axes']:
                        if a['axis'] == axis and r['timing'].get(metric):
                            value = a['value']
                            x = value[1]-value[0]+1 if axis == 'lag_width' else value[0] if axis == 'lag_offset' else value
                            y = r['timing'][metric]
                            points.append((x, y['mean']*scale, y['sd']*scale))
                points.sort()
                if points:
                    x, y, err = zip(*points)
                    ax.errorbar(x, y, yerr=err, fmt='o-', markersize=3, color=color, label=LABELS[v], capsize=2)
            ax.set_title(f'{axis}: {profile}')
            ax.set_xlabel({'lag_width': 'Number of allowed integer lags', 'lag_offset': 'Minimum lag (width 12)'}.get(axis, axis))
            ax.set_ylabel(ylabel)
            if axis == 'T':
                ax.set_xscale('log')
            if metric in ('mining_seconds', 'patterns', 'components'):
                ax.set_yscale('log')
        axs.flat[0].legend(fontsize=7)
        for suffix in ('png', 'pdf'):
            fig.savefig(folder / f'ex3_{filename}.{suffix}', dpi=180)
        plt.close(fig)


def registry(manifest, records, target):
    path = ROOT / 'experiments/registry/experiments.csv'
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        previous = [r for r in reader if r['run_id'] != manifest['run_id']]
    paused = (target / 'pause.json').exists() and not manifest.get('finished_at')
    for stage in ('EX-2', 'EX-3'):
        conditions = [r for r in manifest['conditions'] if r['stage'] == stage]
        if not conditions:
            continue
        selected = [r for r in records if r['stage'] == stage]
        counts = Counter(r['status'] for r in selected)
        failures = {r['job']['condition'] for r in selected if r['status'] != 'ok'}
        complete = sum(sum(r['job']['condition'] == c['id'] for r in selected) ==
                       sum(j['condition'] == c['id'] for j in manifest['execution_order']) and c['id'] not in failures
                       for c in conditions)
        pending = len(conditions)-complete-len(failures)
        previous.append(dict(run_id=manifest['run_id'], stage=stage + ('-pilot' if manifest['pilot'] else ''),
            status='completed' if complete == len(conditions) else 'paused_by_user' if paused else 'in_progress' if pending else 'has_failures',
            expected_conditions=len(conditions), completed_conditions=complete, failed_conditions=len(failures),
            pending_conditions=pending, successful_records=counts['ok'], timeout_records=counts['timeout'],
            memory_limit_records=counts['memory_limit'], unavailable_records=counts['unavailable'],
            error_records=counts['error'], invalid_output_records=counts['invalid_output'],
            report_path=str((target/'report.json').relative_to(ROOT)), records_sha256=digest(target/'records.jsonl'),
            updated_at_utc=datetime.now(timezone.utc).isoformat(), source_run_dir=f'runs/{manifest["run_id"]}'))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(previous)


def report(run_id, verify=True, make_plots=True):
    folder = ROOT / 'runs' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text())
    records = [json.loads(s) for s in (folder / 'records.jsonl').read_text().splitlines()]
    target = ROOT / 'experiments/reports' / run_id
    target.mkdir(parents=True, exist_ok=True)
    rows = aggregate(manifest, records)
    statuses = dict(Counter(r['status'] for r in records))
    checks = audit(folder, manifest, records) if verify else None
    paused = (folder / 'pause.json').exists() and not manifest.get('finished_at')
    write_json(target / 'report.json', dict(run_id=run_id, support_semantics='antecedent-window-v2',
        pilot=manifest['pilot'], execution_status='paused_by_user' if paused else 'completed' if manifest.get('finished_at') else 'in_progress',
        trial_statuses=statuses, conditions=rows, audit=checks))
    for name in ('manifest.json', 'records.jsonl'):
        shutil.copy2(folder / name, target / name)
    if paused:
        shutil.copy2(folder / 'pause.json', target / 'pause.json')
    if checks:
        write_json(target / 'audit.json', checks | dict(records_sha256=digest(folder / 'records.jsonl'),
                                                     auditor_sha256=digest(__file__)))
    csv_file(target / 'trials.csv', [dict(**r['job'], stage=r['stage'], status=r['status'],
        mining_seconds=r.get('mining_seconds'), prepass_seconds=r.get('prepass_seconds'),
        lag_seconds=r.get('mining_seconds',0)-r.get('prepass_seconds',0),
        wall_seconds=r['wall_seconds'], peak_rss_bytes=r.get('peak_rss_bytes'),
        kernel_peak_rss_bytes=r.get('kernel_peak_rss_bytes'),
        sampled_peak_tree_rss_bytes=r.get('sampled_peak_tree_rss_bytes'),
        patterns=r.get('patterns'), components=r.get('components'),
        output_sha256=r.get('output_sha256')) for r in records])
    csv_file(target / 'metrics.csv', [dict(**r['job'], **r['metrics']['counters'],
        ordinary_window_evaluations=r['ordinary_window_evaluations'])
        for r in records if r['job']['mode'] == 'metrics' and r['status'] == 'ok'])
    has_ablation = any(r['stage'] == 'EX-2' for r in rows)
    title = 'EX-2・3' if has_ablation else 'EX-3'
    lines = [f'# ICCDE {title}：{run_id}', '', f'定義：`antecedent-window-v2`。予備測定：{manifest["pilot"]}。', '',
        f'{len(rows)}条件、{len(records)}/{len(manifest["execution_order"])}試行。状態：`{statuses}`。', '',
        *(['**ユーザー指示で中断中。以下は途中集計であり、完了した実験結果ではない。**', '',
           '未記録の中断試行は保存し、時間・出力の集計には含めない。[中断記録](pause.json)に再開方法を記載。', ''] if paused else []),
        '本測定は5入力seed×3新規計時プロセス＋各seedの計数プロセス1回。seed内平均の後、seed間平均±標本標準偏差を算出。',
        '予備測定は独立seed・各構成1回ずつ。計数実行の時間は主計時へ混ぜない。',
        '総採掘時間は通常前処理を含み、入出力を除く。全プロセスの経過時間もCSVに保存する。',
        'メモリはOSの高水準RSSと0.1秒間隔で測った同時プロセス群RSSの大きい方。両値も個別に保存する。',
        'アイテム集合のサイズ上限なし。全構成で候補単位の親存在検査を維持する。通常Apriori-Windowは提案全体の一部。']
    if has_ablation:
        lines += ['', '## EX-2：機構の効果', '',
            '| 配置 | 構成 | 通常前処理 | 総時間 s | 前処理 s | 最大RSS MiB | パターン数 | 完了seed |',
            '|---|---|---|---:|---:|---:|---:|---:|']
        for r in rows:
            if r['stage'] == 'EX-2':
                lines.append(f'| {r["source"]["profile"]} | {LABELS[r["variant"]]} | {r["ordinary_variant"]} | '
                    f'{fmt(r,"mining_seconds")} | {fmt(r,"prepass_seconds")} | {r["max_peak_rss_bytes"]/2**20:.1f} | '
                    f'{mean(r,"patterns")} | {r["complete_seeds"]}/{r["expected_seeds"]} |')
        lines += ['', '### 主2×2の時間比と処理回数', '',
            '時間比はseed間平均時間の比。1未満ならFullの方が遅い。前処理費用を含み、全配置で速くなるとは仮定しない。', '',
            '| 配置 | 両方なし / Full | No-skip / Full | No-interval / Full | Full候補開始点 | Full実評価 | Full省略 |',
            '|---|---:|---:|---:|---:|---:|---:|']
        for profile in manifest['config']['ex2']['profiles']:
            group = {r['variant']: r for r in rows if r['stage'] == 'EX-2'
                     and r['source']['profile'] == profile and r['ordinary_variant'] == 'full'}
            full = group['full']
            base_time = mean(full, 'mining_seconds')
            ratios = [(mean(group[v], 'mining_seconds') / base_time if base_time and mean(group[v], 'mining_seconds') else None)
                      for v in ('no-interval-no-skip', 'start-scan', 'no-interval')]
            formatted = [f'{v:.2f}' if v is not None else '未完了' for v in ratios]
            counters = [mean(full, k, counter=True) for k in ('candidate_starts', 'stride_evaluations', 'stride_skipped_starts')]
            lines.append(f'| {profile} | ' + ' | '.join(formatted + [str(v) for v in counters]) + ' |')
        if make_plots and not manifest['pilot']:
            lines += ['', '![アブレーション](ex2_ablation.png)']
        if 'shuffled' in manifest['config']['ex2']['profiles']:
            lines += ['', 'shuffledはアイテム頻度と集合サイズ分布を保つが、ラグ対応と出力数も変える。配置間の差を局所性だけの効果とは扱わない。']
        lines += ['', '候補開始点数の削減は位置列読込量の削減と同じではない。生き残った候補は位置列全体を照合する。']
    lines += ['',
        '## EX-3：規模と感度', '', '| 配置・軸 | 構成 | 総時間 s | 最大RSS MiB | パターン数 | 開始点成分数 | 完了seed |',
        '|---|---|---:|---:|---:|---:|---:|']
    for r in rows:
        if r['stage'] == 'EX-3':
            axes = ', '.join(f'{a["axis"]}={a["value"]}' for a in r['axes'])
            lines.append(f'| {r["source"]["profile"]}: {axes} | {LABELS[r["variant"]]} | {fmt(r,"mining_seconds")} | '
                f'{r["max_peak_rss_bytes"]/2**20:.1f} | {mean(r,"patterns")} | {mean(r,"components")} | '
                f'{r["complete_seeds"]}/{r["expected_seeds"]} |')
    if make_plots and not manifest['pilot']:
        for name in ('time', 'memory', 'patterns', 'components'):
            lines += ['', f'![EX-3 {name}](ex3_{name}.png)']
    if any(axis.startswith('lag_') for axis in manifest['config']['ex3']['axes']):
        lines += ['', 'ラグの拡大は出力・候補も変えるので、ラグ幅だけの計算量評価とは扱わない。']
    if manifest['config']['ex3'].get('diagnostic_planted_lag'):
        lines += ['planted_long_lagはG=[361,372]を植え込んだ独立の診断条件。通常入力上でのlag_offsetとは区別する。']
    lines += ['',
        '## 再現と保存', '',
        '- [構造化集計](report.json)、[全試行](trials.csv)、[カウンタ](metrics.csv)、[監査](audit.json)。',
        '- [凍結条件・入力・ソース・バイナリのハッシュ](manifest.json)、[元レコード](records.jsonl)。',
        f'- 入力・圧縮した完全出力・実行ファイル・ソースの実体は`runs/{run_id}/`に保存。',
        '- `python3 -m experiments.iccde.v2 --run-id iccde-NEW`で新規実行。`--pilot`は別seedの予備測定。',
        '- `python3 -m experiments.iccde.v2_report --run-id RUN_ID`で監査・再集計。', '']
    (target / 'summary.md').write_text('\n'.join(lines))
    if make_plots and not manifest['pilot']:
        plots(target, rows)
    registry(manifest, records, target)
    print(json.dumps(dict(report=str(target), statuses=statuses, audit=checks), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--skip-audit', action='store_true')
    parser.add_argument('--no-plots', action='store_true')
    args = parser.parse_args()
    report(args.run_id, not args.skip_audit, not args.no_plots)
