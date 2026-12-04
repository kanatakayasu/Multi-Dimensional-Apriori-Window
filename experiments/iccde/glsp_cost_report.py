"""Summarize saved diagnostic costs; performs no mining or parameter search."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import statistics

from experiments.iccde.common import ROOT
from experiments.thesis.runtime import digest, write_json


def summarize(run_id):
    if Path(run_id).name != run_id or not run_id.startswith('iccde-'):
        raise ValueError('Invalid run ID')
    folder = ROOT / 'runs' / run_id
    target = ROOT / 'experiments/reports' / run_id
    manifest = json.loads((folder / 'manifest.json').read_text())
    audit = json.loads((target / 'audit.json').read_text())
    assert manifest.get('finished_at') and audit['cost_records_verified']
    records = []
    for case in manifest['cases']:
        for mode in manifest['config']['glsp_modes']:
            name = f'G-LSP-{mode}.costs.json'
            path = folder / case['name'] / name
            assert digest(path) == case['files'][name], path
            records.append(dict(case=case['name'], count_mode=mode,
                                path=str(path.relative_to(ROOT)), sha256=digest(path),
                                **json.loads(path.read_text())))
    fields = ['mining_wall_seconds', 'mining_cpu_seconds', 'worker_peak_rss_bytes',
              'subprocess_wall_seconds', 'retained_evidence_patterns', 'retained_evidence_windows']
    aggregates = []
    for mode in manifest['config']['glsp_modes']:
        rows = [r for r in records if r['count_mode'] == mode]
        group = dict(count_mode=mode, inputs=len(rows))
        for field in fields:
            values = [r[field] for r in rows]
            group[field] = dict(mean=statistics.mean(values), sd=statistics.stdev(values),
                                minimum=min(values), maximum=max(values))
        aggregates.append(group)
    report = dict(run_id=run_id, generated_at=datetime.now(timezone.utc).isoformat(),
        source_manifest_sha256=digest(folder / 'manifest.json'), all_cost_hashes_verified=True,
        records=records, aggregates=aggregates,
        interpretation='One isolated reconstruction process per input/mode. Evidence construction shared across grids. Not native optimized runtime or standalone best-parameter mining time.')
    write_json(target / 'costs.json', report)
    lines = ['# G-LSP 共通表現実験の保存済みコスト', '',
             '採掘・グリッド探索の再実行は行わず、保存済みの80プロセス（40入力×2計数解釈）を集計した。',
             '各値は40入力の平均。異なる入力間の平均であり、同一条件の反復平均ではない。', '',
             '| 計数解釈 | 候補生成・計数の実時間 | 同CPU時間 | プロセスのピークRSS | 起動・出力を含む実時間 |',
             '|---|---:|---:|---:|---:|']
    labels = {'pairs-strict': '対応する時刻ペア', 'tail-strict': '後件時刻を一度ずつ'}
    for row in aggregates:
        values = [row[k]['mean'] for k in fields[:4]]
        lines.append(f'| {labels[row["count_mode"]]} | {values[0]*1000:.3f} ms | {values[1]*1000:.3f} ms | {values[2]/(1024**2):.2f} MiB | {values[3]*1000:.3f} ms |')
    lines += ['', '## 計測範囲', '',
              '- 候補生成・計数は、G-LSPの全候補区間と整数計数を構成するPython処理。gzip保存・起動時間を含まない。',
              '- その結果を最小出現数1/6および支持度・確信度の全グリッドで再利用した。特定設定の独立採掘時間ではない。',
              '- ピークRSSは、Python・NumPy・候補構築・gzip保存を含む独立プロセス全体の最大値。追加消費メモリではない。',
              '- 閾値照会ごとの実時間・CPU時間は各grid.jsonl.gz、最小出現数での選別・検索用リストの準備時間はrecords.jsonlに保存済み。',
              '- 出力区間数は保存しているが、不採択の候補を含む全評価回数のカウンタは今回も計測していない。', '',
              '## 提案手法との比較に残る作業', '',
              '提案手法について保存したのは、独立正解作成とRustの9構成をまとめて確認する実時間である。',
              'Full単独のCPU時間・ピークRSSはこのrunにはなく、上表との速度比は算出しない。',
              '比較用には、同じ入力・選択済み設定でFullと比較構成を独立プロセスで反復計測する。',
              'F1のグリッド探索をやり直す必要はない。なおLP-treeの高速化を再現していないため、',
              '現在のPython再構成の計時だけで原手法に対する速度優越は主張できない。', '',
              '数値・入力別記録・元ファイルのハッシュは `costs.json` に保存した。', '']
    (target / 'costs.md').write_text('\n'.join(lines))
    print(target / 'costs.md')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', required=True)
    summarize(parser.parse_args().run_id)
