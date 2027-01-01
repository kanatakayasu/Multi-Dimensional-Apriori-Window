# EX-1：ラグ範囲[1,3]の掲載結果

> 実施時点の記録。現在の掲載範囲・同期状態は [原稿案内](../README.md) を参照する。

2026-12-04。ユーザー指示により固定ラグ[1,1]を本文・図から外し、範囲ラグの4配置を横並びヒートマップに整理した。
`iccde-20261204-ex1-four-profiles-v1`の既存結果から[1,3]の20入力を選び、すべての掲載平均を再集計した。
配置・seed・グリッド・設定選択規約は変えていない。実験は再実行しておらず、全40入力の結果・旧図・監査は保持する。

追加の本文短縮（2026-12-04）：主条件の一致度と直接列挙との一致を本文に残し、
min6・確信度無効化・Jaccard単独最適化の補助解析は本文から外した。
以下には削除せず保存する。主張は今回の比較設定・探索範囲における不一致に限定する。
合成データの配置時刻・seed番号・時刻シフトなどは[生成設計](ex1_four_profiles_design.md)を参照する。

## 主結果と保存した補助解析

各入力でF1最大、同点なら時間被覆Jaccard最大の既存設定を使う。設定の選び直しは行わない。
Jaccard単独最大は補助解析であり、ヒートマップと本文の主平均はF1で選んだ同一設定である。

| 手法・条件 | F1 | 時間被覆Jaccard | Jaccard単独最大 |
|---|---:|---:|---:|
| Full | 1.000000 | 1.000000 | 1.000000 |
| G-LSP/pairs-strict/min1 | 0.437792 | 0.539416 | 0.672045 |
| G-LSP/pairs-strict/min6 | 1.000000 | 0.751868 | 0.751868 |
| G-LSP/tail-strict/min1 | 0.366958 | 0.628904 | 0.669529 |
| G-LSP/tail-strict/min6 | 0.992857 | 0.743547 | 0.743547 |
| SSPMTW/nonoverlap | 0.950000 | 0.576212 | 0.659797 |
| SSPMTW/head | 0.941667 | 0.625238 | 0.672291 |
| SSPMTW/tail | 0.955714 | 0.595938 | 0.684610 |

主条件はFull、G-LSP/pairs-strict/min1、SSPMTW/nonoverlap。min6は原法への最小出現数制約の追加条件である。
全20入力で正解が非空。Fullの全パターン・全区間は独立な直接列挙と一致する。
G-LSPの選択済み主設定から確信度だけを無効化した場合はF1=0.398771、Jaccard=0.539194。

## 原稿の構成

- 5.1 EX-1：小規模生成規則・4配置・共通記号化を説明し、評価と結果を示す。
- 5.2 EX-2：5.1の4配置を参照し、規模、背景頻度、前件・後件サイズ、確率的植込み、周期、ラグなどの違いを説明する。記号化を行わないことも明示する。
- 5.3 EX-3：5.2の生成・測定条件を参照し、局所集中・短期反復の系列長のみを変える。
- EX-2・EX-3の実測値・図は変更しない。英語TeX・Wordも更新しない。

## 図の再生成

```sh
python3 tools/scripts/gen_figs.py --iccde-ex1-report experiments/reports/iccde-20261204-ex1-four-profiles-v1/report.json --iccde-ex1-lag-range 1 3
```

`jpn/fig/ex1_measurement_source.json`に元report・auditのハッシュ、選択ラグ、20入力の平均、図のハッシュを保存する。
ラグ選択を省けば、全40入力の縦並び図を再生成できる。保存済みのrunへ上書きせず、必要なら別の`--output-dir`を指定する。

[原稿検証](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/ex1_range_only_paper_checks.json) ／ [全40入力の結果](ex1_four_profiles_results.md)。
