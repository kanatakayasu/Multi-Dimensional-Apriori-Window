# ICCDE EX-2・3：iccde-20261203-v2-ex23-pilot-v1

定義：`antecedent-window-v2`。予備測定：True。

96条件、192/192試行。状態：`{'ok': 192}`。EX-4は未実施。

本測定は5入力seed×3新規計時プロセス＋各seedの計数プロセス1回。seed内平均の後、seed間平均±標本標準偏差を算出。
予備測定は独立seed・各構成1回ずつ。計数実行の時間は主計時へ混ぜない。
総採掘時間は通常前処理を含み、入出力を除く。全プロセスの経過時間もCSVに保存する。
メモリはOSの高水準RSSと0.1秒間隔で測った同時プロセス群RSSの大きい方。両値も個別に保存する。
アイテム集合のサイズ上限なし。全構成で候補単位の親存在検査を維持する。通常Apriori-Windowは提案全体の一部。

## EX-2：機構の効果

| 配置 | 構成 | 通常前処理 | 総時間 s | 前処理 s | 最大RSS MiB | パターン数 | 完了seed |
|---|---|---|---:|---:|---:|---:|---:|
| localized | Full | full | 0.073 ± 0.000 | 0.003 ± 0.000 | 7.9 | 2928 | 1/1 |
| localized | No-skip | full | 0.107 ± 0.000 | 0.003 ± 0.000 | 7.9 | 2928 | 1/1 |
| localized | No-interval | full | 0.091 ± 0.000 | 0.000 ± 0.000 | 10.7 | 2928 | 1/1 |
| localized | No-interval + No-skip | full | 0.920 ± 0.000 | 0.000 ± 0.000 | 10.8 | 2928 | 1/1 |
| localized | Left-only | full | 0.070 ± 0.000 | 0.003 ± 0.000 | 7.9 | 2928 | 1/1 |
| localized | Parent-only | full | 0.095 ± 0.000 | 0.000 ± 0.000 | 10.7 | 2928 | 1/1 |
| localized | Full | naive | 0.115 ± 0.000 | 0.044 ± 0.000 | 8.0 | 2928 | 1/1 |
| localized | Full | stride-only | 0.073 ± 0.000 | 0.003 ± 0.000 | 8.0 | 2928 | 1/1 |
| localized | Full | pruning-only | 0.081 ± 0.000 | 0.011 ± 0.000 | 8.0 | 2928 | 1/1 |
| misaligned | Full | full | 0.053 ± 0.000 | 0.003 ± 0.000 | 6.8 | 2150 | 1/1 |
| misaligned | No-skip | full | 0.085 ± 0.000 | 0.003 ± 0.000 | 6.9 | 2150 | 1/1 |
| misaligned | No-interval | full | 0.064 ± 0.000 | 0.000 ± 0.000 | 8.6 | 2150 | 1/1 |
| misaligned | No-interval + No-skip | full | 0.711 ± 0.000 | 0.000 ± 0.000 | 8.6 | 2150 | 1/1 |
| misaligned | Left-only | full | 0.051 ± 0.000 | 0.003 ± 0.000 | 6.7 | 2150 | 1/1 |
| misaligned | Parent-only | full | 0.069 ± 0.000 | 0.000 ± 0.000 | 8.7 | 2150 | 1/1 |
| misaligned | Full | naive | 0.092 ± 0.000 | 0.041 ± 0.000 | 6.8 | 2150 | 1/1 |
| misaligned | Full | stride-only | 0.052 ± 0.000 | 0.003 ± 0.000 | 6.7 | 2150 | 1/1 |
| misaligned | Full | pruning-only | 0.060 ± 0.000 | 0.010 ± 0.000 | 6.9 | 2150 | 1/1 |
| fragmented | Full | full | 0.042 ± 0.000 | 0.003 ± 0.000 | 5.5 | 1039 | 1/1 |
| fragmented | No-skip | full | 0.077 ± 0.000 | 0.003 ± 0.000 | 5.5 | 1039 | 1/1 |
| fragmented | No-interval | full | 0.041 ± 0.000 | 0.000 ± 0.000 | 6.1 | 1039 | 1/1 |
| fragmented | No-interval + No-skip | full | 0.638 ± 0.000 | 0.000 ± 0.000 | 6.1 | 1039 | 1/1 |
| fragmented | Left-only | full | 0.038 ± 0.000 | 0.003 ± 0.000 | 5.5 | 1039 | 1/1 |
| fragmented | Parent-only | full | 0.046 ± 0.000 | 0.000 ± 0.000 | 6.1 | 1039 | 1/1 |
| fragmented | Full | naive | 0.080 ± 0.000 | 0.042 ± 0.000 | 5.6 | 1039 | 1/1 |
| fragmented | Full | stride-only | 0.042 ± 0.000 | 0.003 ± 0.000 | 5.5 | 1039 | 1/1 |
| fragmented | Full | pruning-only | 0.051 ± 0.000 | 0.013 ± 0.000 | 5.6 | 1039 | 1/1 |
| dense | Full | full | 0.950 ± 0.000 | 0.014 ± 0.000 | 51.9 | 24900 | 1/1 |
| dense | No-skip | full | 1.592 ± 0.000 | 0.014 ± 0.000 | 52.0 | 24900 | 1/1 |
| dense | No-interval | full | 1.088 ± 0.000 | 0.000 ± 0.000 | 70.5 | 24900 | 1/1 |
| dense | No-interval + No-skip | full | 6.691 ± 0.000 | 0.000 ± 0.000 | 70.6 | 24900 | 1/1 |
| dense | Left-only | full | 0.892 ± 0.000 | 0.020 ± 0.000 | 52.0 | 24900 | 1/1 |
| dense | Parent-only | full | 1.148 ± 0.000 | 0.000 ± 0.000 | 70.7 | 24900 | 1/1 |
| dense | Full | naive | 1.032 ± 0.000 | 0.111 ± 0.000 | 52.0 | 24900 | 1/1 |
| dense | Full | stride-only | 0.929 ± 0.000 | 0.015 ± 0.000 | 51.9 | 24900 | 1/1 |
| dense | Full | pruning-only | 0.980 ± 0.000 | 0.040 ± 0.000 | 51.9 | 24900 | 1/1 |
| shuffled | Full | full | 0.028 ± 0.000 | 0.004 ± 0.000 | 5.0 | 435 | 1/1 |
| shuffled | No-skip | full | 0.046 ± 0.000 | 0.004 ± 0.000 | 5.0 | 435 | 1/1 |
| shuffled | No-interval | full | 0.026 ± 0.000 | 0.000 ± 0.000 | 5.2 | 435 | 1/1 |
| shuffled | No-interval + No-skip | full | 0.561 ± 0.000 | 0.000 ± 0.000 | 5.2 | 435 | 1/1 |
| shuffled | Left-only | full | 0.029 ± 0.000 | 0.004 ± 0.000 | 5.0 | 435 | 1/1 |
| shuffled | Parent-only | full | 0.026 ± 0.000 | 0.000 ± 0.000 | 5.2 | 435 | 1/1 |
| shuffled | Full | naive | 0.065 ± 0.000 | 0.041 ± 0.000 | 5.0 | 435 | 1/1 |
| shuffled | Full | stride-only | 0.027 ± 0.000 | 0.003 ± 0.000 | 4.9 | 435 | 1/1 |
| shuffled | Full | pruning-only | 0.036 ± 0.000 | 0.012 ± 0.000 | 5.0 | 435 | 1/1 |

![アブレーション](ex2_ablation.png)

shuffledはアイテム頻度と集合サイズ分布を保つが、ラグ対応と出力数も変える。配置間の差を局所性だけの効果とは扱わない。
候補開始点数の削減は位置列読込量の削減と同じではない。生き残った候補は位置列全体を照合する。

## EX-3：規模と感度

| 配置・軸 | 構成 | 総時間 s | 最大RSS MiB | パターン数 | 開始点成分数 | 完了seed |
|---|---|---:|---:|---:|---:|---:|
| localized: T=10000 | Full | 0.087 ± 0.000 | 7.9 | 2928 | 10584 | 1/1 |
| localized: T=10000 | No-skip | 0.106 ± 0.000 | 7.9 | 2928 | 10584 | 1/1 |
| localized: T=10000 | No-interval | 0.094 ± 0.000 | 10.8 | 2928 | 10584 | 1/1 |
| fragmented: T=10000 | Full | 0.042 ± 0.000 | 5.5 | 1039 | 7534 | 1/1 |
| fragmented: T=10000 | No-skip | 0.076 ± 0.000 | 5.5 | 1039 | 7534 | 1/1 |
| fragmented: T=10000 | No-interval | 0.051 ± 0.000 | 6.2 | 1039 | 7534 | 1/1 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | Full | 0.585 ± 0.000 | 28.2 | 8074 | 129972 | 1/1 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | No-skip | 1.312 ± 0.000 | 28.5 | 8074 | 129972 | 1/1 |
| localized: T=100000, N=24, W=120, theta=10, lag_width=[1, 12], lag_offset=[1, 12] | No-interval | 0.680 ± 0.000 | 35.2 | 8074 | 129972 | 1/1 |
| localized: T=1000000 | Full | 7.188 ± 0.000 | 179.5 | 16774 | 1294996 | 1/1 |
| localized: T=1000000 | No-skip | 17.746 ± 0.000 | 181.2 | 16774 | 1294996 | 1/1 |
| localized: T=1000000 | No-interval | 8.882 ± 0.000 | 188.7 | 16774 | 1294996 | 1/1 |
| fragmented: T=1000000 | Full | 5.627 ± 0.000 | 139.6 | 7021 | 822855 | 1/1 |
| fragmented: T=1000000 | No-skip | 13.956 ± 0.000 | 140.7 | 7021 | 822855 | 1/1 |
| fragmented: T=1000000 | No-interval | 5.558 ± 0.000 | 143.3 | 7021 | 822855 | 1/1 |
| localized: N=12 | Full | 0.629 ± 0.000 | 31.0 | 8147 | 242885 | 1/1 |
| localized: N=12 | No-skip | 1.496 ± 0.000 | 31.2 | 8147 | 242885 | 1/1 |
| localized: N=12 | No-interval | 0.539 ± 0.000 | 31.2 | 8147 | 242885 | 1/1 |
| fragmented: N=12 | Full | 0.390 ± 0.000 | 25.9 | 3445 | 171231 | 1/1 |
| fragmented: N=12 | No-skip | 1.370 ± 0.000 | 24.6 | 3445 | 171231 | 1/1 |
| fragmented: N=12 | No-interval | 0.371 ± 0.000 | 24.3 | 3445 | 171231 | 1/1 |
| localized: N=96 | Full | 0.773 ± 0.000 | 36.8 | 5184 | 61654 | 1/1 |
| localized: N=96 | No-skip | 1.295 ± 0.000 | 38.1 | 5184 | 61654 | 1/1 |
| localized: N=96 | No-interval | 1.233 ± 0.000 | 65.1 | 5184 | 61654 | 1/1 |
| fragmented: N=96 | Full | 0.428 ± 0.000 | 21.9 | 1712 | 31224 | 1/1 |
| fragmented: N=96 | No-skip | 1.021 ± 0.000 | 21.7 | 1712 | 31224 | 1/1 |
| fragmented: N=96 | No-interval | 0.585 ± 0.000 | 31.6 | 1712 | 31224 | 1/1 |
| localized: W=30 | Full | 0.259 ± 0.000 | 18.0 | 2527 | 52350 | 1/1 |
| localized: W=30 | No-skip | 0.297 ± 0.000 | 18.9 | 2527 | 52350 | 1/1 |
| localized: W=30 | No-interval | 0.301 ± 0.000 | 20.9 | 2527 | 52350 | 1/1 |
| localized: W=480 | Full | 1.269 ± 0.000 | 58.5 | 19610 | 267452 | 1/1 |
| localized: W=480 | No-skip | 6.136 ± 0.000 | 58.0 | 19610 | 267452 | 1/1 |
| localized: W=480 | No-interval | 1.300 ± 0.000 | 63.5 | 19610 | 267452 | 1/1 |
| localized: theta=4 | Full | 7.556 ± 0.000 | 237.9 | 123153 | 844457 | 1/1 |
| localized: theta=4 | No-skip | 10.923 ± 0.000 | 237.9 | 123153 | 844457 | 1/1 |
| localized: theta=4 | No-interval | 6.127 ± 0.000 | 255.7 | 123153 | 844457 | 1/1 |
| localized: theta=40 | Full | 0.045 ± 0.000 | 10.8 | 82 | 778 | 1/1 |
| localized: theta=40 | No-skip | 0.046 ± 0.000 | 10.7 | 82 | 778 | 1/1 |
| localized: theta=40 | No-interval | 0.057 ± 0.000 | 10.5 | 82 | 778 | 1/1 |
| localized: lag_width=[1, 1] | Full | 0.091 ± 0.000 | 11.6 | 132 | 7004 | 1/1 |
| localized: lag_width=[1, 1] | No-skip | 0.202 ± 0.000 | 12.0 | 132 | 7004 | 1/1 |
| localized: lag_width=[1, 1] | No-interval | 0.054 ± 0.000 | 11.6 | 132 | 7004 | 1/1 |
| localized: lag_width=[1, 240] | Full | 11.918 ± 0.000 | 442.9 | 467833 | 2287255 | 1/1 |
| localized: lag_width=[1, 240] | No-skip | 18.479 ± 0.000 | 446.9 | 467833 | 2287255 | 1/1 |
| localized: lag_width=[1, 240] | No-interval | 17.491 ± 0.000 | 794.7 | 467833 | 2287255 | 1/1 |
| localized: lag_offset=[361, 372] | Full | 0.543 ± 0.000 | 27.1 | 7022 | 110384 | 1/1 |
| localized: lag_offset=[361, 372] | No-skip | 1.166 ± 0.000 | 27.0 | 7022 | 110384 | 1/1 |
| localized: lag_offset=[361, 372] | No-interval | 0.632 ± 0.000 | 32.0 | 7022 | 110384 | 1/1 |
| localized: planted_long_lag=[361, 372] | Full | 0.540 ± 0.000 | 27.7 | 7274 | 109386 | 1/1 |
| localized: planted_long_lag=[361, 372] | No-skip | 1.142 ± 0.000 | 26.7 | 7274 | 109386 | 1/1 |
| localized: planted_long_lag=[361, 372] | No-interval | 0.655 ± 0.000 | 32.2 | 7274 | 109386 | 1/1 |

![EX-3 time](ex3_time.png)

![EX-3 memory](ex3_memory.png)

![EX-3 patterns](ex3_patterns.png)

![EX-3 components](ex3_components.png)

ラグの拡大は出力・候補も変えるので、ラグ幅だけの計算量評価とは扱わない。
planted_long_lagはG=[361,372]を植え込んだ独立の診断条件。通常入力上でのlag_offsetとは区別する。

## 再現と保存

- [構造化集計](report.json)、[全試行](trials.csv)、[カウンタ](metrics.csv)、[監査](audit.json)。
- [凍結条件・入力・ソース・バイナリのハッシュ](manifest.json)、[元レコード](records.jsonl)。
- 入力・圧縮した完全出力・実行ファイル・ソースの実体は`runs/iccde-20261203-v2-ex23-pilot-v1/`に保存。
- `python3 -m experiments.iccde.v2 --run-id iccde-NEW`で新規実行。`--pilot`は別seedの予備測定。
- `python3 -m experiments.iccde.v2_report --run-id RUN_ID`で監査・再集計。
