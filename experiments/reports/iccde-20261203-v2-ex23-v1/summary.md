# ICCDE EX-2・3：iccde-20261203-v2-ex23-v1

定義：`antecedent-window-v2`。予備測定：False。

144条件、1006/2880試行。状態：`{'ok': 1006}`。EX-4は未実施。

**ユーザー指示で中断中。以下は途中集計であり、完了した実験結果ではない。**

未記録の中断試行は保存し、時間・出力の集計には含めない。[中断記録](pause.json)に再開方法を記載。

本測定は5入力seed×3新規計時プロセス＋各seedの計数プロセス1回。seed内平均の後、seed間平均±標本標準偏差を算出。
予備測定は独立seed・各構成1回ずつ。計数実行の時間は主計時へ混ぜない。
総採掘時間は通常前処理を含み、入出力を除く。全プロセスの経過時間もCSVに保存する。
メモリはOSの高水準RSSと0.1秒間隔で測った同時プロセス群RSSの大きい方。両値も個別に保存する。
アイテム集合のサイズ上限なし。全構成で候補単位の親存在検査を維持する。通常Apriori-Windowは提案全体の一部。

## EX-2：機構の効果

| 配置 | 構成 | 通常前処理 | 総時間 s | 前処理 s | 最大RSS MiB | パターン数 | 完了seed |
|---|---|---|---:|---:|---:|---:|---:|
| localized | Full | full | unavailable | unavailable | 14.2 | None | 0/5 |
| localized | No-skip | full | unavailable | unavailable | 7.4 | None | 0/5 |
| localized | No-interval | full | unavailable | unavailable | 9.0 | None | 0/5 |
| localized | No-interval + No-skip | full | unavailable | unavailable | 19.8 | None | 0/5 |
| localized | Left-only | full | unavailable | unavailable | 14.3 | None | 0/5 |
| localized | Parent-only | full | unavailable | unavailable | 19.3 | None | 0/5 |
| localized | Full | naive | unavailable | unavailable | 9.8 | None | 0/5 |
| localized | Full | stride-only | unavailable | unavailable | 6.4 | None | 0/5 |
| localized | Full | pruning-only | unavailable | unavailable | 14.4 | None | 0/5 |
| misaligned | Full | full | unavailable | unavailable | 10.1 | None | 0/5 |
| misaligned | No-skip | full | unavailable | unavailable | 10.4 | None | 0/5 |
| misaligned | No-interval | full | unavailable | unavailable | 14.0 | None | 0/5 |
| misaligned | No-interval + No-skip | full | unavailable | unavailable | 9.6 | None | 0/5 |
| misaligned | Left-only | full | unavailable | unavailable | 7.5 | None | 0/5 |
| misaligned | Parent-only | full | unavailable | unavailable | 13.8 | None | 0/5 |
| misaligned | Full | naive | 0.101 ± 0.000 | 0.042 ± 0.000 | 7.4 | 2581 | 1/5 |
| misaligned | Full | stride-only | unavailable | unavailable | 10.1 | None | 0/5 |
| misaligned | Full | pruning-only | unavailable | unavailable | 10.1 | None | 0/5 |
| fragmented | Full | full | unavailable | unavailable | 6.1 | None | 0/5 |
| fragmented | No-skip | full | unavailable | unavailable | 6.1 | None | 0/5 |
| fragmented | No-interval | full | unavailable | unavailable | 7.3 | None | 0/5 |
| fragmented | No-interval + No-skip | full | 0.675 ± 0.000 | 0.000 ± 0.000 | 8.1 | 1003 | 1/5 |
| fragmented | Left-only | full | unavailable | unavailable | 6.1 | None | 0/5 |
| fragmented | Parent-only | full | unavailable | unavailable | 7.4 | None | 0/5 |
| fragmented | Full | naive | unavailable | unavailable | 6.2 | None | 0/5 |
| fragmented | Full | stride-only | unavailable | unavailable | 5.4 | None | 0/5 |
| fragmented | Full | pruning-only | unavailable | unavailable | 6.3 | None | 0/5 |
| dense | Full | full | unavailable | unavailable | 55.7 | None | 0/5 |
| dense | No-skip | full | unavailable | unavailable | 56.8 | None | 0/5 |
| dense | No-interval | full | unavailable | unavailable | 76.7 | None | 0/5 |
| dense | No-interval + No-skip | full | unavailable | unavailable | 75.7 | None | 0/5 |
| dense | Left-only | full | unavailable | unavailable | 51.8 | None | 0/5 |
| dense | Parent-only | full | unavailable | unavailable | 76.1 | None | 0/5 |
| dense | Full | naive | unavailable | unavailable | 55.9 | None | 0/5 |
| dense | Full | stride-only | unavailable | unavailable | 55.7 | None | 0/5 |
| dense | Full | pruning-only | unavailable | unavailable | 55.8 | None | 0/5 |
| shuffled | Full | full | unavailable | unavailable | 5.7 | None | 0/5 |
| shuffled | No-skip | full | unavailable | unavailable | 5.5 | None | 0/5 |
| shuffled | No-interval | full | unavailable | unavailable | 6.0 | None | 0/5 |
| shuffled | No-interval + No-skip | full | 0.552 ± 0.000 | 0.000 ± 0.000 | 7.0 | 443 | 1/5 |
| shuffled | Left-only | full | unavailable | unavailable | 5.6 | None | 0/5 |
| shuffled | Parent-only | full | 0.032 ± 0.003 | 0.000 ± 0.000 | 6.1 | 510 | 2/5 |
| shuffled | Full | naive | unavailable | unavailable | 5.5 | None | 0/5 |
| shuffled | Full | stride-only | unavailable | unavailable | 5.5 | None | 0/5 |
| shuffled | Full | pruning-only | 0.038 ± 0.000 | 0.012 ± 0.000 | 5.5 | 456 | 1/5 |

### 主2×2の時間比と処理回数

時間比はseed間平均時間の比。1未満ならFullの方が遅い。前処理費用を含み、全配置で速くなるとは仮定しない。

| 配置 | 両方なし / Full | No-skip / Full | No-interval / Full | Full候補開始点 | Full実評価 | Full省略 |
|---|---:|---:|---:|---:|---:|---:|
| localized | 未完了 | 未完了 | 未完了 | 4987702 | 126312.5 | 4861389.5 |
| misaligned | 未完了 | 未完了 | 未完了 | 3326377.5 | 84242.5 | 3242135 |
| fragmented | 未完了 | 未完了 | 未完了 | 2921508 | 70313 | 2851195 |
| dense | 未完了 | 未完了 | 未完了 | 45721449.333333336 | 1383769 | 44337680.333333336 |
| shuffled | 未完了 | 未完了 | 未完了 | None | None | None |

shuffledはアイテム頻度と集合サイズ分布を保つが、ラグ対応と出力数も変える。配置間の差を局所性だけの効果とは扱わない。
候補開始点数の削減は位置列読込量の削減と同じではない。生き残った候補は位置列全体を照合する。

## EX-3：規模と感度

| 配置・軸 | 構成 | 総時間 s | 最大RSS MiB | パターン数 | 開始点成分数 | 完了seed |
|---|---|---:|---:|---:|---:|---:|
| localized: T=10000 | Full | unavailable | 14.3 | None | None | 0/5 |
| localized: T=10000 | No-skip | unavailable | 9.6 | None | None | 0/5 |
| localized: T=10000 | No-interval | unavailable | 19.5 | None | None | 0/5 |
| fragmented: T=10000 | Full | unavailable | 6.1 | None | None | 0/5 |
| fragmented: T=10000 | No-skip | unavailable | 6.2 | None | None | 0/5 |
| fragmented: T=10000 | No-interval | unavailable | 6.0 | None | None | 0/5 |
| localized: T=30000 | Full | unavailable | 23.6 | None | None | 0/5 |
| localized: T=30000 | No-skip | unavailable | 22.7 | None | None | 0/5 |
| localized: T=30000 | No-interval | unavailable | 30.0 | None | None | 0/5 |
| fragmented: T=30000 | Full | unavailable | 10.0 | None | None | 0/5 |
| fragmented: T=30000 | No-skip | unavailable | 9.1 | None | None | 0/5 |
| fragmented: T=30000 | No-interval | 0.114 ± 0.000 | 10.4 | 1712 | 24398 | 1/5 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | Full | unavailable | 41.5 | None | None | 0/5 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | No-skip | unavailable | 29.5 | None | None | 0/5 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | No-interval | unavailable | 54.4 | None | None | 0/5 |
| fragmented: T=100000, N=24 | Full | unavailable | 20.6 | None | None | 0/5 |
| fragmented: T=100000, N=24 | No-skip | unavailable | 21.9 | None | None | 0/5 |
| fragmented: T=100000, N=24 | No-interval | unavailable | 26.2 | None | None | 0/5 |
| localized: T=300000 | Full | unavailable | 87.9 | None | None | 0/5 |
| localized: T=300000 | No-skip | unavailable | 64.6 | None | None | 0/5 |
| localized: T=300000 | No-interval | unavailable | 103.4 | None | None | 0/5 |
| fragmented: T=300000 | Full | unavailable | 52.4 | None | None | 0/5 |
| fragmented: T=300000 | No-skip | unavailable | 48.1 | None | None | 0/5 |
| fragmented: T=300000 | No-interval | unavailable | 47.4 | None | None | 0/5 |
| localized: T=1000000 | Full | unavailable | 235.3 | None | None | 0/5 |
| localized: T=1000000 | No-skip | unavailable | 237.0 | None | None | 0/5 |
| localized: T=1000000 | No-interval | unavailable | 256.1 | None | None | 0/5 |
| fragmented: T=1000000 | Full | unavailable | 154.2 | None | None | 0/5 |
| fragmented: T=1000000 | No-skip | unavailable | 154.6 | None | None | 0/5 |
| fragmented: T=1000000 | No-interval | unavailable | 160.7 | None | None | 0/5 |
| localized: N=12 | Full | unavailable | 44.7 | None | None | 0/5 |
| localized: N=12 | No-skip | unavailable | 44.4 | None | None | 0/5 |
| localized: N=12 | No-interval | unavailable | 44.4 | None | None | 0/5 |
| fragmented: N=12 | Full | unavailable | 28.5 | None | None | 0/5 |
| fragmented: N=12 | No-skip | unavailable | 26.1 | None | None | 0/5 |
| fragmented: N=12 | No-interval | unavailable | 27.7 | None | None | 0/5 |
| localized: N=48 | Full | 0.451 ± 0.000 | 32.6 | 4499 | 65346 | 1/5 |
| localized: N=48 | No-skip | 1.015 ± 0.201 | 49.2 | 5935.5 | 84232.5 | 2/5 |
| localized: N=48 | No-interval | unavailable | 74.8 | None | None | 0/5 |
| fragmented: N=48 | Full | unavailable | 22.2 | None | None | 0/5 |
| fragmented: N=48 | No-skip | unavailable | 19.7 | None | None | 0/5 |
| fragmented: N=48 | No-interval | unavailable | 27.0 | None | None | 0/5 |
| localized: N=96 | Full | unavailable | 33.0 | None | None | 0/5 |
| localized: N=96 | No-skip | unavailable | 63.4 | None | None | 0/5 |
| localized: N=96 | No-interval | unavailable | 105.4 | None | None | 0/5 |
| fragmented: N=96 | Full | unavailable | 23.8 | None | None | 0/5 |
| fragmented: N=96 | No-skip | 1.056 ± 0.000 | 23.6 | 2028 | 33573 | 1/5 |
| fragmented: N=96 | No-interval | unavailable | 35.8 | None | None | 0/5 |
| localized: W=30 | Full | unavailable | 21.0 | None | None | 0/5 |
| localized: W=30 | No-skip | unavailable | 21.3 | None | None | 0/5 |
| localized: W=30 | No-interval | unavailable | 25.1 | None | None | 0/5 |
| localized: W=60 | Full | unavailable | 32.1 | None | None | 0/5 |
| localized: W=60 | No-skip | unavailable | 33.8 | None | None | 0/5 |
| localized: W=60 | No-interval | unavailable | 38.9 | None | None | 0/5 |
| localized: W=240 | Full | unavailable | 57.2 | None | None | 0/5 |
| localized: W=240 | No-skip | unavailable | 36.5 | None | None | 0/5 |
| localized: W=240 | No-interval | unavailable | 44.7 | None | None | 0/5 |
| localized: W=480 | Full | unavailable | 83.6 | None | None | 0/5 |
| localized: W=480 | No-skip | unavailable | 84.6 | None | None | 0/5 |
| localized: W=480 | No-interval | 1.004 ± 0.000 | 97.5 | 13546 | 201102 | 1/5 |
| localized: theta=4 | Full | unavailable | 226.2 | None | None | 0/5 |
| localized: theta=4 | No-skip | unavailable | 398.3 | None | None | 0/5 |
| localized: theta=4 | No-interval | 4.509 ± 0.000 | 446.7 | 90935 | 631432 | 1/5 |
| localized: theta=6 | Full | 1.942 ± 0.000 | 132.2 | 26054 | 282638 | 1/5 |
| localized: theta=6 | No-skip | unavailable | 132.2 | None | None | 0/5 |
| localized: theta=6 | No-interval | unavailable | 92.7 | None | None | 0/5 |
| localized: theta=20 | Full | unavailable | 17.7 | None | None | 0/5 |
| localized: theta=20 | No-skip | unavailable | 18.5 | None | None | 0/5 |
| localized: theta=20 | No-interval | unavailable | 21.0 | None | None | 0/5 |
| localized: theta=40 | Full | unavailable | 12.1 | None | None | 0/5 |
| localized: theta=40 | No-skip | unavailable | 12.0 | None | None | 0/5 |
| localized: theta=40 | No-interval | unavailable | 11.5 | None | None | 0/5 |
| localized: lag_width=[1, 1] | Full | unavailable | 14.5 | None | None | 0/5 |
| localized: lag_width=[1, 1] | No-skip | 0.201 ± 0.000 | 13.1 | 124 | 6347 | 1/5 |
| localized: lag_width=[1, 1] | No-interval | unavailable | 12.1 | None | None | 0/5 |
| localized: lag_width=[1, 3] | Full | unavailable | 15.3 | None | None | 0/5 |
| localized: lag_width=[1, 3] | No-skip | 0.462 ± 0.000 | 17.8 | 1867 | 25899 | 1/5 |
| localized: lag_width=[1, 3] | No-interval | 0.160 ± 0.000 | 18.6 | 851 | 14067 | 1/5 |
| localized: lag_width=[1, 30] | Full | 4.557 ± 0.000 | 142.6 | 88350 | 542185 | 1/5 |
| localized: lag_width=[1, 30] | No-skip | unavailable | 66.4 | None | None | 0/5 |
| localized: lag_width=[1, 30] | No-interval | unavailable | 210.3 | None | None | 0/5 |
| localized: lag_width=[1, 120] | Full | unavailable | 295.6 | None | None | 0/5 |
| localized: lag_width=[1, 120] | No-skip | 8.949 ± 0.000 | 569.4 | 181638 | 915702 | 1/5 |
| localized: lag_width=[1, 120] | No-interval | unavailable | 995.3 | None | None | 0/5 |
| localized: lag_width=[1, 240] | Full | 15.269 ± 10.717 | 829.4 | 579161 | 2652425.5 | 2/5 |
| localized: lag_width=[1, 240] | No-skip | unavailable | 830.7 | None | None | 0/5 |
| localized: lag_width=[1, 240] | No-interval | unavailable | 1489.9 | None | None | 0/5 |
| localized: lag_offset=[31, 42] | Full | unavailable | 24.6 | None | None | 0/5 |
| localized: lag_offset=[31, 42] | No-skip | 1.830 ± 0.000 | 41.5 | 14564 | 180512 | 1/5 |
| localized: lag_offset=[31, 42] | No-interval | unavailable | 53.0 | None | None | 0/5 |
| localized: lag_offset=[121, 132] | Full | 0.389 ± 0.000 | 39.3 | 4478 | 89617 | 1/5 |
| localized: lag_offset=[121, 132] | No-skip | unavailable | 39.3 | None | None | 0/5 |
| localized: lag_offset=[121, 132] | No-interval | unavailable | 48.5 | None | None | 0/5 |
| localized: lag_offset=[361, 372] | Full | 0.420 ± 0.000 | 29.1 | 5113 | 88327 | 1/5 |
| localized: lag_offset=[361, 372] | No-skip | unavailable | 26.0 | None | None | 0/5 |
| localized: lag_offset=[361, 372] | No-interval | 0.609 ± 0.000 | 30.9 | 6715 | 116040 | 1/5 |
| localized: planted_long_lag=[361, 372] | Full | unavailable | 36.6 | None | None | 0/5 |
| localized: planted_long_lag=[361, 372] | No-skip | unavailable | 36.8 | None | None | 0/5 |
| localized: planted_long_lag=[361, 372] | No-interval | unavailable | 46.0 | None | None | 0/5 |

ラグの拡大は出力・候補も変えるので、ラグ幅だけの計算量評価とは扱わない。
planted_long_lagはG=[361,372]を植え込んだ独立の診断条件。通常入力上でのlag_offsetとは区別する。

## 再現と保存

- [構造化集計](report.json)、[全試行](trials.csv)、[カウンタ](metrics.csv)、[監査](audit.json)。
- [凍結条件・入力・ソース・バイナリのハッシュ](manifest.json)、[元レコード](records.jsonl)。
- 入力・圧縮した完全出力・実行ファイル・ソースの実体は`runs/iccde-20261203-v2-ex23-v1/`に保存。
- `python3 -m experiments.iccde.v2 --run-id iccde-NEW`で新規実行。`--pilot`は別seedの予備測定。
- `python3 -m experiments.iccde.v2_report --run-id RUN_ID`で監査・再集計。
