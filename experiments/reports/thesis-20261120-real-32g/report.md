# 修論新規実験: thesis-20261120-real-32g

基礎入力: [records.json](<../../../runs/thesis-20261119-fresh/records.json>)。過去のDSAA・AROB実験の測定値は転記しない。
時刻は計算カーネル区間の計測値。計算時間はwarmupとcounterを除いた成功反復の平均・標本標準偏差をJSONに保存する。
最大RSSは成功した計時プロセスの最大値であり，計算カーネルだけの増分ではない。失敗・未取得・未定義の値を0で補わない。

[機械可読集計](report.json) / [全試行索引](trials.json) / [採用パラメータと全探索](accuracy_parameters.json)

実験Eは[延長再計測](<../../../runs/thesis-20261120-real-32g/records.json>)の全試行に置き換えた。制限時間は1試行 3,600 秒。プロセス木のメモリ上限は 32 GiB。入力・窓・閾値・計測条件・バイナリの一致を検査し，元のEの成功値や失敗値は合算しない。

| 実験 | 全成功条件 | 失敗を含む条件 | 未完了条件 | 宣言条件 | 状態 |
|---|---|---|---|---|---|
| A | 3 | 12 | 0 | 15 | has_failures |
| B | 15 | 0 | 0 | 15 | completed |
| C | 4 | 0 | 0 | 4 | completed |
| D | 15 | 0 | 0 | 15 | completed |
| E | 2 | 2 | 0 | 4 | has_failures |

条件内に1件でも失敗があれば失敗条件へ数える。has_failuresは実験全体の終了を意味せず，同じ条件内に未完了の試行が残ることもある。

## 実験A

同じGTに対する最良再現力をseedごとに選ぶ。未知データへの汎化性能を測る選択ではない。F1とJaccardは独立に最大化し，未完了の選択は平均に含めない。

| 条件 | 独立GTパターン | 長さ>=2 | 長さ分布 | 独立GT区間 | 一致/成功反復 | 成功/設定反復 | GT状態 |
|---|---|---|---|---|---|---|---|
| A1_seed42 | 15 | 5 | {1: 10, 2: 5} | 15 | 3/3 | 3/3 | ok |
| A2_rectangle_seed42 | 58 | 18 | {1: 40, 2: 18} | 1228 | 3/3 | 3/3 | ok |
| A2_moving_seed42 | 40 | 0 | {1: 40} | 714 | 3/3 | 3/3 | ok |
| A2_intermittent_seed42 | 53 | 13 | {1: 40, 2: 13} | 1330 | 3/3 | 3/3 | ok |
| A2_expanding_seed42 | 42 | 2 | {1: 40, 2: 2} | 1014 | 3/3 | 3/3 | ok |
| A1_seed55 | 15 | 5 | {1: 10, 2: 5} | 16 | 3/3 | 3/3 | ok |
| A2_rectangle_seed55 | 56 | 16 | {1: 40, 2: 16} | 1183 | 3/3 | 3/3 | ok |
| A2_moving_seed55 | 40 | 0 | {1: 40} | 682 | 3/3 | 3/3 | ok |
| A2_intermittent_seed55 | 54 | 14 | {1: 40, 2: 14} | 1366 | 3/3 | 3/3 | ok |
| A2_expanding_seed55 | 47 | 7 | {1: 40, 2: 7} | 1099 | 3/3 | 3/3 | ok |
| A1_seed68 | 15 | 5 | {1: 10, 2: 5} | 15 | 3/3 | 3/3 | ok |
| A2_rectangle_seed68 | 57 | 17 | {1: 40, 2: 17} | 1191 | 3/3 | 3/3 | ok |
| A2_moving_seed68 | 40 | 0 | {1: 40} | 630 | 3/3 | 3/3 | ok |
| A2_intermittent_seed68 | 58 | 18 | {1: 40, 2: 18} | 1276 | 3/3 | 3/3 | ok |
| A2_expanding_seed68 | 42 | 2 | {1: 40, 2: 2} | 1018 | 3/3 | 3/3 | ok |

| 条件 | 手法 | F1平均(SD) | 有効条件 | Jaccard平均(SD) | 有効条件 | 成功設定/宣言設定 | 時間切れ | 利用不可 |
|---|---|---|---|---|---|---|---|---|
| A1 | LPFIM | 1.000 (0.000) | 3/3 | 0.980 (0.002) | 3/3 | 81/81 | 0 | 0 |
| A1 | LPPM | 1.000 (0.000) | 3/3 | 0.981 (0.003) | 3/3 | 240/240 | 0 | 0 |
| A1 | RPM | 1.000 (0.000) | 3/3 | 0.980 (0.002) | 3/3 | 18/18 | 0 | 0 |
| A2_rectangle | Colocation | 1.04e-10 (1.82e-12) | 3/3 | -- | 0/3 | 27/27 | 0 | 0 |
| A2_rectangle | STCP-Miner | -- | 0/3 | -- | 0/3 | 0/3 | 0 | 3 |
| A2_rectangle | MZoom | 1.77e-04 (1.62e-04) | 3/3 | 0.115 (0.003) | 3/3 | 36/36 | 0 | 0 |
| A2_rectangle | D-Cube | 1.19e-05 (9.15e-06) | 3/3 | 0.115 (0.003) | 3/3 | 72/72 | 0 | 0 |
| A2_rectangle | CatchCore | 1.04e-10 (1.82e-12) | 3/3 | 0.115 (0.003) | 3/3 | 48/48 | 0 | 0 |
| A2_rectangle | ST-DBSCAN | -- | 0/3 | 0.144 (8.41e-04) | 3/3 | 108/108 | 0 | 0 |
| A2_rectangle | LISA | -- | 0/3 | 0.240 (0.003) | 3/3 | 12/12 | 0 | 0 |
| A2_moving | Colocation | 7.28e-11 (0.000) | 3/3 | -- | 0/3 | 27/27 | 0 | 0 |
| A2_moving | STCP-Miner | -- | 0/3 | -- | 0/3 | 0/3 | 0 | 3 |
| A2_moving | MZoom | 1.04e-04 (5.73e-05) | 3/3 | 0.101 (0.004) | 3/3 | 36/36 | 0 | 0 |
| A2_moving | D-Cube | 8.26e-05 (5.04e-05) | 3/3 | 0.101 (0.004) | 3/3 | 72/72 | 0 | 0 |
| A2_moving | CatchCore | 7.28e-11 (0.000) | 3/3 | 0.101 (0.004) | 3/3 | 48/48 | 0 | 0 |
| A2_moving | ST-DBSCAN | -- | 0/3 | 0.104 (0.002) | 3/3 | 108/108 | 0 | 0 |
| A2_moving | LISA | -- | 0/3 | 0.074 (0.007) | 3/3 | 12/12 | 0 | 0 |
| A2_intermittent | Colocation | 1.00e-10 (4.81e-12) | 3/3 | -- | 0/3 | 27/27 | 0 | 0 |
| A2_intermittent | STCP-Miner | -- | 0/3 | -- | 0/3 | 0/3 | 0 | 3 |
| A2_intermittent | MZoom | 6.05e-05 (9.29e-05) | 3/3 | 0.132 (0.007) | 3/3 | 36/36 | 0 | 0 |
| A2_intermittent | D-Cube | 2.18e-04 (3.66e-04) | 3/3 | 0.132 (0.007) | 3/3 | 72/72 | 0 | 0 |
| A2_intermittent | CatchCore | 1.00e-10 (4.81e-12) | 3/3 | 0.132 (0.007) | 3/3 | 48/48 | 0 | 0 |
| A2_intermittent | ST-DBSCAN | -- | 0/3 | 0.139 (0.002) | 3/3 | 108/108 | 0 | 0 |
| A2_intermittent | LISA | -- | 0/3 | 0.263 (0.016) | 3/3 | 12/12 | 0 | 0 |
| A2_expanding | Colocation | 7.94e-11 (5.25e-12) | 3/3 | -- | 0/3 | 27/27 | 0 | 0 |
| A2_expanding | STCP-Miner | -- | 0/3 | -- | 0/3 | 0/3 | 0 | 3 |
| A2_expanding | MZoom | 3.44e-05 (4.02e-05) | 3/3 | 0.125 (0.002) | 3/3 | 36/36 | 0 | 0 |
| A2_expanding | D-Cube | 2.64e-05 (4.32e-05) | 3/3 | 0.125 (0.002) | 3/3 | 72/72 | 0 | 0 |
| A2_expanding | CatchCore | 7.94e-11 (5.25e-12) | 3/3 | 0.125 (0.002) | 3/3 | 48/48 | 0 | 0 |
| A2_expanding | ST-DBSCAN | -- | 0/3 | 0.122 (0.005) | 3/3 | 108/108 | 0 | 0 |
| A2_expanding | LISA | -- | 0/3 | 0.152 (0.014) | 3/3 | 12/12 | 0 | 0 |

F1最良設定におけるPrecisionとRecallを以下に示す。両指標とも同じF1採用試行の値であり，それぞれを再最適化しない。

| 条件 | 手法 | Precision平均(SD) | 有効条件 | Recall平均(SD) | 有効条件 |
|---|---|---|---|---|---|
| A1 | LPFIM | 1.000 (0.000) | 3/3 | 1.000 (0.000) | 3/3 |
| A1 | LPPM | 1.000 (0.000) | 3/3 | 1.000 (0.000) | 3/3 |
| A1 | RPM | 1.000 (0.000) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_rectangle | Colocation | 5.18e-11 (9.09e-13) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_rectangle | STCP-Miner | -- | 0/3 | -- | 0/3 |
| A2_rectangle | MZoom | 8.84e-05 (8.11e-05) | 3/3 | 0.547 (0.244) | 3/3 |
| A2_rectangle | D-Cube | 5.94e-06 (4.57e-06) | 3/3 | 0.842 (0.034) | 3/3 |
| A2_rectangle | CatchCore | 5.18e-11 (9.09e-13) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_rectangle | ST-DBSCAN | -- | 0/3 | -- | 0/3 |
| A2_rectangle | LISA | -- | 0/3 | -- | 0/3 |
| A2_moving | Colocation | 3.64e-11 (0.000) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_moving | STCP-Miner | -- | 0/3 | -- | 0/3 |
| A2_moving | MZoom | 5.21e-05 (2.86e-05) | 3/3 | 0.633 (0.318) | 3/3 |
| A2_moving | D-Cube | 4.13e-05 (2.52e-05) | 3/3 | 0.475 (0.025) | 3/3 |
| A2_moving | CatchCore | 3.64e-11 (0.000) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_moving | ST-DBSCAN | -- | 0/3 | -- | 0/3 |
| A2_moving | LISA | -- | 0/3 | -- | 0/3 |
| A2_intermittent | Colocation | 5.00e-11 (2.41e-12) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_intermittent | STCP-Miner | -- | 0/3 | -- | 0/3 |
| A2_intermittent | MZoom | 3.03e-05 (4.65e-05) | 3/3 | 0.488 (0.097) | 3/3 |
| A2_intermittent | D-Cube | 1.09e-04 (1.83e-04) | 3/3 | 0.664 (0.300) | 3/3 |
| A2_intermittent | CatchCore | 5.00e-11 (2.41e-12) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_intermittent | ST-DBSCAN | -- | 0/3 | -- | 0/3 |
| A2_intermittent | LISA | -- | 0/3 | -- | 0/3 |
| A2_expanding | Colocation | 3.97e-11 (2.63e-12) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_expanding | STCP-Miner | -- | 0/3 | -- | 0/3 |
| A2_expanding | MZoom | 1.72e-05 (2.01e-05) | 3/3 | 0.776 (0.285) | 3/3 |
| A2_expanding | D-Cube | 1.32e-05 (2.16e-05) | 3/3 | 0.793 (0.318) | 3/3 |
| A2_expanding | CatchCore | 3.97e-11 (2.63e-12) | 3/3 | 1.000 (0.000) | 3/3 |
| A2_expanding | ST-DBSCAN | -- | 0/3 | -- | 0/3 |
| A2_expanding | LISA | -- | 0/3 | -- | 0/3 |

### seed別採用設定

- **A1_seed42**: GT=ok, patterns=15, intervals=15。
  - LPFIM pattern: f1=1; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/LPFIM/grid001/job.json>)。
  - LPFIM region: mean_jaccard=0.979979; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/LPFIM/grid001/job.json>)。
  - LPPM pattern: f1=1; `{"max_period": 5, "max_spill": 5, "min_duration": 25}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/LPPM/grid004/job.json>)。
  - LPPM region: mean_jaccard=0.980627; `{"max_period": 5, "max_spill": 5, "min_duration": 100}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/LPPM/grid008/job.json>)。
  - RPM pattern: f1=1; `{"max_period": 5, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/RPM/grid000/job.json>)。
  - RPM region: mean_jaccard=0.979026; `{"max_period": 10, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed42/RPM/grid001/job.json>)。
- **A2_rectangle_seed42**: GT=ok, patterns=58, intervals=1228。
  - Colocation pattern: f1=1.05501e-10; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=1.14217e-05; `{"_compact_output": true, "density_measure": "susp", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/MZoom/grid009/job.json>)。
  - MZoom region: mean_jaccard=0.113085; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=2.79868e-06; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.113904; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/D-Cube/grid018/job.json>)。
  - CatchCore pattern: f1=1.05501e-10; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.113085; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.143683; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.237322; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed42/LISA/grid003/job.json>)。
- **A2_moving_seed42**: GT=ok, patterns=40, intervals=714。
  - Colocation pattern: f1=7.27596e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=0.000137309; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.104351; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=3.81456e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/D-Cube/grid016/job.json>)。
  - D-Cube region: mean_jaccard=0.104351; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=7.27596e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.104351; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.104691; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.0693664; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed42/LISA/grid003/job.json>)。
- **A2_intermittent_seed42**: GT=ok, patterns=53, intervals=1330。
  - Colocation pattern: f1=9.64064e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=7.15251e-06; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.135543; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=1.19722e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.135543; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=9.64064e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.135543; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.137341; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.244732; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed42/LISA/grid003/job.json>)。
- **A2_expanding_seed42**: GT=ok, patterns=42, intervals=1014。
  - Colocation pattern: f1=7.63976e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=1.84953e-05; `{"_compact_output": true, "density_measure": "susp", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/MZoom/grid009/job.json>)。
  - MZoom region: mean_jaccard=0.124145; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=2.4414e-06; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.124145; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=7.63976e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.124145; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.118073; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.137547; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed42/LISA/grid003/job.json>)。
- **A1_seed55**: GT=ok, patterns=15, intervals=16。
  - LPFIM pattern: f1=1; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/LPFIM/grid001/job.json>)。
  - LPFIM region: mean_jaccard=0.978408; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/LPFIM/grid001/job.json>)。
  - LPPM pattern: f1=1; `{"max_period": 5, "max_spill": 5, "min_duration": 100}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/LPPM/grid008/job.json>)。
  - LPPM region: mean_jaccard=0.979067; `{"max_period": 10, "max_spill": 5, "min_duration": 100}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/LPPM/grid028/job.json>)。
  - RPM pattern: f1=1; `{"max_period": 5, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/RPM/grid000/job.json>)。
  - RPM region: mean_jaccard=0.979067; `{"max_period": 10, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed55/RPM/grid001/job.json>)。
- **A2_rectangle_seed55**: GT=ok, patterns=56, intervals=1183。
  - Colocation pattern: f1=1.01863e-10; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=0.000183067; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.118327; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=2.10928e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.118327; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=1.01863e-10; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.118327; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.143108; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.239311; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed55/LISA/grid003/job.json>)。
- **A2_moving_seed55**: GT=ok, patterns=40, intervals=682。
  - Colocation pattern: f1=7.27596e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=3.81463e-05; `{"_compact_output": true, "density_measure": "susp", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/MZoom/grid009/job.json>)。
  - MZoom region: mean_jaccard=0.102056; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=7.24739e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/D-Cube/grid017/job.json>)。
  - D-Cube region: mean_jaccard=0.102428; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 3}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/D-Cube/grid020/job.json>)。
  - CatchCore pattern: f1=7.27596e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.102056; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.105053; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.071718; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed55/LISA/grid003/job.json>)。
- **A2_intermittent_seed55**: GT=ok, patterns=54, intervals=1366。
  - Colocation pattern: f1=9.82254e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=6.67568e-06; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.13609; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=2.68221e-07; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/D-Cube/grid016/job.json>)。
  - D-Cube region: mean_jaccard=0.13609; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=9.82254e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.13609; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.13966; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.271095; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed55/LISA/grid003/job.json>)。
- **A2_expanding_seed55**: GT=ok, patterns=47, intervals=1099。
  - Colocation pattern: f1=8.54925e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=8.01016e-05; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.123345; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=7.62873e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/D-Cube/grid017/job.json>)。
  - D-Cube region: mean_jaccard=0.123345; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=8.54925e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.123345; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.128115; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.164572; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed55/LISA/grid003/job.json>)。
- **A1_seed68**: GT=ok, patterns=15, intervals=15。
  - LPFIM pattern: f1=1; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/LPFIM/grid001/job.json>)。
  - LPFIM region: mean_jaccard=0.982097; `{"max_gap": 10, "min_duration": 100, "min_support_rate": 0.1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/LPFIM/grid001/job.json>)。
  - LPPM pattern: f1=1; `{"max_period": 5, "max_spill": 5, "min_duration": 100}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/LPPM/grid008/job.json>)。
  - LPPM region: mean_jaccard=0.984179; `{"max_period": 10, "max_spill": 5, "min_duration": 500}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/LPPM/grid032/job.json>)。
  - RPM pattern: f1=1; `{"max_period": 5, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/RPM/grid000/job.json>)。
  - RPM region: mean_jaccard=0.982097; `{"max_period": 10, "min_occurrences": 10, "min_recurrence": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A1_seed68/RPM/grid001/job.json>)。
- **A2_rectangle_seed68**: GT=ok, patterns=57, intervals=1191。
  - Colocation pattern: f1=1.03682e-10; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=0.00033555; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.112918; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=1.17375e-05; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.112918; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=1.03682e-10; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.112918; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.144765; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.242336; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_rectangle_seed68/LISA/grid003/job.json>)。
- **A2_moving_seed68**: GT=ok, patterns=40, intervals=630。
  - Colocation pattern: f1=7.27596e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=0.000137309; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.0974711; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=0.000137309; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/D-Cube/grid016/job.json>)。
  - D-Cube region: mean_jaccard=0.0974711; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=7.27596e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.0974711; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.101378; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.0817649; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_moving_seed68/LISA/grid003/job.json>)。
- **A2_intermittent_seed68**: GT=ok, patterns=58, intervals=1276。
  - Colocation pattern: f1=1.05501e-10; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=0.00016781; `{"_compact_output": true, "density_measure": "susp", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/MZoom/grid008/job.json>)。
  - MZoom region: mean_jaccard=0.123487; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=0.000640312; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/D-Cube/grid016/job.json>)。
  - D-Cube region: mean_jaccard=0.123487; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=1.05501e-10; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.123487; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.141041; `{"eps_space": 2, "eps_time": 2, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/ST-DBSCAN/grid017/job.json>)。
  - LISA region: mean_jaccard=0.272985; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_intermittent_seed68/LISA/grid003/job.json>)。
- **A2_expanding_seed68**: GT=ok, patterns=42, intervals=1018。
  - Colocation pattern: f1=7.63976e-11; `{"_compact_output": true, "min_pi": 0.1, "radius": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/Colocation/grid000/job.json>)。
  - MZoom pattern: f1=4.64688e-06; `{"_compact_output": true, "density_measure": "susp", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/MZoom/grid009/job.json>)。
  - MZoom region: mean_jaccard=0.126991; `{"_compact_output": true, "density_measure": "geo", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/MZoom/grid000/job.json>)。
  - D-Cube pattern: f1=6.1091e-07; `{"_compact_output": true, "density_measure": "susp", "mass_threshold": 1.2, "policy": "density", "top_k": 2}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/D-Cube/grid019/job.json>)。
  - D-Cube region: mean_jaccard=0.126991; `{"_compact_output": true, "density_measure": "geo", "mass_threshold": 1.0, "policy": "density", "top_k": 1}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/D-Cube/grid000/job.json>)。
  - CatchCore pattern: f1=7.63976e-11; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/CatchCore/grid000/job.json>)。
  - CatchCore region: mean_jaccard=0.126991; `{"_compact_output": true, "cons": 10.0, "etas": 5.0, "hs": 2, "p": 0.001}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/CatchCore/grid000/job.json>)。
  - ST-DBSCAN region: mean_jaccard=0.120056; `{"eps_space": 1, "eps_time": 3, "min_pts": 5}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/ST-DBSCAN/grid026/job.json>)。
  - LISA region: mean_jaccard=0.153394; `{"permutations": 999, "seed": 42, "weight": "knn5"}`; [試行](<../../../runs/thesis-20261119-fresh/trials/A2_expanding_seed68/LISA/grid003/job.json>)。

## 実験B

次元比較の設計変更は保留。dimension条件間の差を次元だけの効果と解釈しない。

| 条件 | 成功/反復 | 平均ms | 標本SD(ms) | 最大RSS(MiB) | 状態 |
|---|---|---|---|---|---|
| B_dimension1 | 3/3 | 31.551 | 0.414 | 23.2 | ok |
| B_dimension2 | 3/3 | 471.313 | 3.866 | 30.5 | ok |
| B_dimension3 | 3/3 | 1,367.082 | 20.973 | 41.4 | ok |
| B_time100 | 3/3 | 56.528 | 5.720 | 5.5 | ok |
| B_time1000 | 3/3 | 466.003 | 7.017 | 30.5 | ok |
| B_time10000 | 3/3 | 4,730.866 | 25.574 | 256.2 | ok |
| B_time100000 | 3/3 | 47,090.305 | 970.587 | 2,388.3 | ok |
| B_space10 | 3/3 | 35.258 | 0.762 | 5.1 | ok |
| B_space100 | 3/3 | 450.998 | 0.829 | 29.0 | ok |
| B_space1000 | 3/3 | 5,342.129 | 17.831 | 268.0 | ok |
| B_space10000 | 3/3 | 68,343.784 | 10,868.955 | 2,632.5 | ok |
| B_items20 | 3/3 | 589.227 | 51.494 | 30.4 | ok |
| B_items40 | 3/3 | 2,020.396 | 51.708 | 37.4 | ok |
| B_items60 | 3/3 | 5,122.274 | 492.039 | 44.0 | ok |
| B_items80 | 3/3 | 12,995.607 | 457.500 | 51.0 | ok |

## 実験C

| 構成 | 成功/反復 | 平均(SD), ms | Naive比速度 | 窓評価回数 | 削減率 | 計時出力一致 | 計数状態/一致 |
|---|---|---|---|---|---|---|---|
| Naive | 3/3 | 3,180.914 (19.486) | 1.00 | 117157072 | 0.000 | {'checked': 3, 'matched': 3, 'mismatched': 0} | ok/True |
| Stride-only | 3/3 | 111.012 (1.619) | 28.65 | 17209 | 1.000 | {'checked': 3, 'matched': 3, 'mismatched': 0} | ok/True |
| Pruning-only | 3/3 | 282.513 (15.535) | 11.26 | 4804021 | 0.959 | {'checked': 3, 'matched': 3, 'mismatched': 0} | ok/True |
| Full | 3/3 | 24.811 (1.815) | 128.21 | 7720 | 1.000 | {'checked': 3, 'matched': 3, 'mismatched': 0} | ok/True |

計数ビルドの時間・メモリは計時反復の集計へ含めない。

## 実験D

| 条件 | 成功/反復 | 平均(SD), ms | RSS(MiB) | 一致/成功 | 通常平均追加遅延(SD) | 最大追加遅延 | EOF割合(SD) | 状態 |
|---|---|---|---|---|---|---|---|---|
| D_d1/batch | 3/3 | 219.132 (3.767) | 28.5 | batch基準 | -- | -- | -- | ok |
| D_d1/delta1 | 3/3 | 6,329.875 (54.648) | 2.7 | 3/3 | 0.000 (0.000) | 0 | 0.010 (0.000) | ok |
| D_d1/delta10 | 3/3 | 746.388 (63.479) | 2.7 | 3/3 | 4.406 (0.000) | 9 | 0.010 (0.000) | ok |
| D_d1/delta100 | 3/3 | 149.660 (11.372) | 2.8 | 3/3 | 54.010 (0.000) | 99 | 0.010 (0.000) | ok |
| D_d1/delta1000 | 3/3 | 82.871 (7.698) | 3.3 | 3/3 | 482.723 (0.000) | 955 | 0.010 (0.000) | ok |
| D_d1/delta100000 | 3/3 | 145.822 (0.444) | 26.3 | 3/3 | -- | -- | 1.000 (0.000) | ok |
| D_d2/batch | 3/3 | 636.655 (25.332) | 30.4 | batch基準 | -- | -- | -- | ok |
| D_d2/delta1 | 3/3 | 12,527.254 (188.263) | 4.6 | 3/3 | 0.000 (0.000) | 0 | 0.011 (0.000) | ok |
| D_d2/delta10 | 3/3 | 2,549.331 (713.868) | 4.8 | 3/3 | 4.476 (0.000) | 9 | 0.020 (0.000) | ok |
| D_d2/delta100 | 3/3 | 926.862 (204.141) | 7.8 | 3/3 | 48.617 (0.000) | 99 | 0.113 (0.000) | ok |
| D_d2/delta1000 | 3/3 | 591.892 (51.455) | 28.3 | 3/3 | -- | -- | 1.000 (0.000) | ok |
| D_d3/batch | 3/3 | 2,318.939 (129.110) | 40.8 | batch基準 | -- | -- | -- | ok |
| D_d3/delta1 | 3/3 | 54,338.420 (24,338.063) | 30.3 | 3/3 | 0.000 (0.000) | 0 | 0.676 (0.000) | ok |
| D_d3/delta10 | 3/3 | 4,570.022 (101.152) | 30.9 | 3/3 | 4.352 (0.000) | 9 | 0.717 (0.000) | ok |
| D_d3/delta100 | 3/3 | 1,366.974 (31.330) | 44.3 | 3/3 | -- | -- | 1.000 (0.000) | ok |

通常出力の追加遅延は emitted_at − end − 1 ビン。EOF出力は遅延集計から除き，割合を別記する。

## 実験E

| データ | 成功/反復 | 平均(SD), ms | RSS(MiB) | パターン数 | 区間成分数 | 状態 |
|---|---|---|---|---|---|---|
| Chicago Crime | 3/3 | 1,285,044.896 (2,272.315) | 11,768.5 | 1051823 | 151448846 | ok |
| NYPD | 0/3 | -- | -- | -- | -- | timeout |
| NYC 311 | 0/3 | -- | -- | -- | -- | timeout |
| USGS | 3/3 | 26.319 (0.037) | 7.6 | 31 | 14818 | ok |

### Chicago Crimeの抽出例

[全区間JSONL](<../../../runs/thesis-20261120-real-32g/trials/E_chicago/repeat0/output.jsonl>)。区間成分数の多い順。同数ならID辞書順。支持度の順位ではない。

| ID | アイテム名 | 区間成分数 | 代表空間開始点 | 代表時間閉区間 |
|---|---|---|---|---|
| [31] | STALKING | 2667 | [0, 10] | [221,226] |
| [31, 32] | STALKING; THEFT | 2571 | [0, 10] | [221,226] |
| [3, 31] | BATTERY; STALKING | 2545 | [0, 10] | [221,226] |
| [1] | ARSON | 2515 | [0, 11] | [113,119] |
| [3, 31, 32] | BATTERY; STALKING; THEFT | 2485 | [0, 10] | [221,226] |

領域図の選択パターン: [31, 32] (STALKING; THEFT)。
2アイテム以上のパターンから区間成分数の最多を選び，存在しない場合だけsingletonを用いる。
時間×第1空間軸への存在射影を表示し，他の空間軸は消去する。観測端では切らない。集約セル内のカテゴリ共存を表し，元イベントの同時発生を示すものではない。

### USGSの抽出例

[全区間JSONL](<../../../runs/thesis-20261120-real-32g/trials/E_usgs/repeat0/output.jsonl>)。区間成分数の多い順。同数ならID辞書順。支持度の順位ではない。

| ID | アイテム名 | 区間成分数 | 代表空間開始点 | 代表時間閉区間 |
|---|---|---|---|---|
| [1] | M2.5-3.0 | 5489 | [0, 7, 0] | [380,399] |
| [2] | M3.0-4.0 | 4881 | [0, 8, 0] | [387,408] |
| [1, 2] | M2.5-3.0; M3.0-4.0 | 2442 | [0, 10, 0] | [76,97] |
| [3] | M4.0-5.0 | 687 | [0, 9, 0] | [1000,1026] |
| [1, 3] | M2.5-3.0; M4.0-5.0 | 390 | [0, 9, 0] | [1000,1026] |

領域図の選択パターン: [1, 2] (M2.5-3.0; M3.0-4.0)。
2アイテム以上のパターンから区間成分数の最多を選び，存在しない場合だけsingletonを用いる。
時間×第1空間軸への存在射影を表示し，他の空間軸は消去する。観測端では切らない。集約セル内のカテゴリ共存を表し，元イベントの同時発生を示すものではない。

## 来歴

生成UTC: 2026-11-21T16:12:21.291866+00:00

集計スクリプトSHA-256: `5008ca5ad84818afb6433e6f6f664fa5497a08e13495c4147fcef1f4f326bbbd`。入力ハッシュはreport.jsonのsource_sha256に保存。
実行中のスナップショットでは未完了条件が残る。実験ごとの採用runはstage_run_directoriesに記録する。

- [thesis_results_A.tex](<tables/thesis_results_A.tex>)
- [thesis_results_B.tex](<tables/thesis_results_B.tex>)
- [thesis_results_C.tex](<tables/thesis_results_C.tex>)
- [thesis_results_D.tex](<tables/thesis_results_D.tex>)
- [thesis_results_E.tex](<tables/thesis_results_E.tex>)
- [thesis_results_E_patterns.tex](<tables/thesis_results_E_patterns.tex>)
- [thesis_results_A_params.tex](<tables/thesis_results_A_params.tex>)
- [thesis_results_E_summary.tex](<tables/thesis_results_E_summary.tex>)
- [thesis_results_E_text.tex](<tables/thesis_results_E_text.tex>)
- [thesis_results_A.pdf](<figures/thesis_results_A.pdf>)
- [thesis_results_B.pdf](<figures/thesis_results_B.pdf>)
- [thesis_results_C.pdf](<figures/thesis_results_C.pdf>)
- [thesis_results_D.pdf](<figures/thesis_results_D.pdf>)
- [thesis_results_E.pdf](<figures/thesis_results_E.pdf>)