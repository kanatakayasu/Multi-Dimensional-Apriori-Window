# 実験と記録の構成

実験番号は論文ごとに異なる。現在のICCDE掲載条件は
[3配置の再現手順](../paper/3_ICCDE2027/doc/three_profiles_20261205.md)を参照する。

| 場所 | 役割 |
|---|---|
| `iccde/` | 現行ラグ定義の実験、比較手法、監査、集計。旧定義の生成処理も履歴として含む |
| `taimma/` | 旧投稿先から継承した生成・計測基盤。ICCDEからも利用するため残す |
| `thesis/` | 保存実験A〜Eの実行・評価・独立参照と、現行修論A〜Cへの図表生成 |
| `run/` | DSAA・AROBの実行スクリプトと他パイプラインの入口 |
| `common.py` | ファイルSHA-256、JSON保存、標本統計、macOS/LinuxのピークRSS解析 |
| `configs/` | 実行設定と、保存結果から掲載範囲を選ぶ設定 |
| `registry/experiments.csv` | run ID・目的・状態の台帳 |
| `reports/<run-id>/` | 追跡対象の測定記録・集計・監査 |
| `results/` | DSAA等の過去の測定結果。保存済み結果を上書きしない |
| `data/`・`preprocess/` | 前処理済み入力と前処理スクリプト |
| `figures/` | DSAAの図生成スクリプト。プレビューは `generated/`（Git対象外）、掲載図は各原稿の `fig/` |
| `third_party/` | 比較手法の配布コードとライセンス |

生ログ、全出力、入力・ソース・バイナリの凍結コピーはルートの `runs/`（Git対象外）に保存する。
`reports/` だけで全生データがGitに含まれるわけではない。実験の再開は各runのソース・環境照合に従う。
共通コードの変更後に過去の未完了runを現在のコードで再開すると、ハッシュ不一致で停止する場合がある。
既存の凍結ソースと測定結果は書き換えない。

2027-01-01以降のRust実装は `apriori_window/` に統合した。新規runのビルド入口は
`cargo build --manifest-path apriori_window/Cargo.toml --release --locked`。
各workerの名前・引数は維持し、出力先は `apriori_window/target/release/` に揃えた。
計数用ビルドと時間計測用ビルドを分ける手順・importの移行先は
[統合構成](../docs/decisions/implementation-layout.md)を参照する。
過去のプロトコルにある旧パスは当時のコミット・凍結ソースに対応する。

## 修論の集計と原稿への反映

- `thesis/report.py`：指定runの検証・集計、Markdown、台帳、旧A〜E形式の出力を扱う入口。
- `thesis/report_tables.py`：集計済みレポートからLaTeX表と結果文を生成する。
- `thesis/report_figures.py`：集計済みレポートから図を生成する。描画ライブラリは実行時に読み込む。
- `thesis/manuscript.py`：保存レポートから現行の多次元修論の掲載範囲を選ぶ。

現行修論の本文A・B・Cには保存A2・B・Eを使い、保存A1・Cは一次元の付録へ回す。
保存Dは掲載しないが、その実装と測定記録は保持する。現行図表の再生成には
`python3 -m experiments.thesis.manuscript` を使う。`report.py` の公開関数は従来どおりimportできる。
未掲載となった旧図表の原本は `reports/thesis-20261120-real-32g/tables/` と `figures/` にある。

## 実験を再実行せず図を生成する

リポジトリルートから実行する。出力先を明示すれば原稿の図を変更せず確認できる。

```sh
python3 experiments/figures/gen_fig_ex1_heatmap.py --output-dir runs/dsaa-figures/ex1
python3 experiments/figures/gen_fig_ex2_scalability.py --output-dir runs/dsaa-figures/ex2-v4
python3 experiments/run/plot_ex2_extended.py --output-dir runs/dsaa-figures/ex2-extended
```

EX-1は過去の3-seed平均値をソース内に保持した再描画処理。EX-2の2スクリプトはそれぞれ
`results/ex2_v4/ex2_v4_results.json`、`results/ex2_extended/results.json`を読む。
現行DSAA稿は拡張版の図を使う。`--publish` はEX-1で日英稿、拡張版EX-2で英語稿へコピーする明示オプション。
インポートだけでは入力を読まず、図・フォルダも作成しない。

ICCDEの図・Wordの操作は [tools/README.md](../tools/README.md)。
全Pythonテストはルートで `make test-python`、Rustを含む検証は `make test`。

## 保存実験の案内

各runの測定値・監査・出典を保存する。日付が古いことや未掲載であることだけを理由に削除しない。
掲載範囲とrun全体の条件数は異なる場合がある。現在の対応は次のとおり。

| 利用先 | 保存run・資料 | 掲載範囲の確認先 |
|---|---|---|
| AROB | [arob-20261128-streaming-v1](reports/arob-20261128-streaming-v1/summary.md) | [AROBの再現手順](../paper/2_AROB2027/README.md#reproducibility) |
| ICCDE EX-1 | [iccde-20261204-ex1-four-profiles-v1](reports/iccde-20261204-ex1-four-profiles-v1/summary.md) | [3配置の選択と図生成](../paper/3_ICCDE2027/doc/three_profiles_20261205.md) |
| ICCDE EX-2 | [iccde-20261203-review-ex23-v1](reports/iccde-20261203-review-ex23-v1/summary.md) | 同上、EX-2の部分を使用 |
| ICCDE EX-3 | [iccde-20261204-ex3-four-profiles-v1](reports/iccde-20261204-ex3-four-profiles-v1/summary.md) | 同上、保存4配置から掲載3配置を選択 |
| 多次元修論 | [thesis-20261120-real-32g](reports/thesis-20261120-real-32g/report.md) | [原稿と実験番号の対応](../paper/5_修士論文/README.md) |
| 修論データ統計 | [thesis_metadata.md](reports/thesis_metadata.md) | [前処理](#多次元データの前処理) |
| STCP比較の適用可否 | [stcp-source-audit-20261125](reports/stcp-source-audit-20261125/report.md) | 原著・公開実装・未実行条件の区別 |

DSAAの保存結果は兄弟ディレクトリ [results/](results) にある。
CASASのパラメータ探索メモは [run/results/](run/results) にある。
これらの旧探索値を現在の掲載runの測定値として混在させない。

`taimma-*`、旧定義の `iccde-20261130-*`、pilot・中断run、修論の初期runも、
設定選定・定義変更・不一致調査の履歴として保持する。現行結果への置き換えは行わない。
[台帳](registry/experiments.csv)の状態は集計時点の記録であり、プロセスが現在実行中かどうかを表さない。

生ログや凍結ソースはGit対象外の `runs/<run-id>/` にある。
過去のJSONに含まれる移動前の文書パスやソースハッシュは測定当時の記録として維持する。
2027-01-01の文書整理による移動・削除は
[整理記録](../docs/maintenance/repository-refactor-20270101.md)で確認できる。

## 実行設定と掲載範囲の選択

設定ファイルは保存runの再現にも使うため、名称が古いものやpilot用も保持する。
論文のEX番号とファイル名の番号が一致しない世代がある。掲載内容の確認には以下を使う。

| 用途 | 設定 |
|---|---|
| AROBの再計測 | [arob2027.json](configs/arob2027.json) |
| ICCDE EX-1の保存4配置の実行条件 | [iccde2027_ex1_four_profiles.json](configs/iccde2027_ex1_four_profiles.json) |
| ICCDE EX-2掲載範囲の選択 | [iccde2027_ex2_three_profiles_paper.json](configs/iccde2027_ex2_three_profiles_paper.json) |
| ICCDE EX-3掲載範囲の選択 | [iccde2027_ex3_three_profiles_paper.json](configs/iccde2027_ex3_three_profiles_paper.json) |
| ICCDE EX-3の保存4配置の実行条件 | [iccde2027_ex3_four_profiles.json](configs/iccde2027_ex3_four_profiles.json) |

`*_three_profiles_paper.json` は保存結果からの選択用であり、runの凍結済み実行設定を置換しない。
ICCDE EX-1の3配置・ラグ範囲の選択は図生成CLIの引数で行う。
[具体的なコマンド](../paper/3_ICCDE2027/doc/three_profiles_20261205.md)を参照する。

`iccde2027_review_*`、`v2_*`、`poermh*`、`*_local*`、`*_reimplementation*`、
`*_pilot*`、`taimma2027.json` などは各runの設計・比較・監査用。
旧定義の条件を現行稿の条件として読み替えない。
修論の実験条件は `experiments/thesis/` と各runの凍結設定で管理する。

## 多次元データの前処理

実行場所はリポジトリルート。入力CSVは `dataset/`、出力TSVとメタデータは
`experiments/data/` に置く。以下は変換処理であり、データのダウンロードは行わない。

| データ | スクリプト | 入力CSV | 主な指定 |
|---|---|---|---|
| Chicago Crime | [preprocess_chicago_crime.py](preprocess/preprocess_chicago_crime.py) | `dataset/chicago_crime/crime_latlon.csv` | `--bin-size` |
| NYPD | [preprocess_nyc_crime.py](preprocess/preprocess_nyc_crime.py) | `dataset/nyc_crime/complaints.csv` | `--bin-size` |
| NYC 311 | [preprocess_nyc_311.py](preprocess/preprocess_nyc_311.py) | `dataset/nyc_311/requests.csv` | `--bin-size` |
| USGS | [preprocess_usgs_earthquake.py](preprocess/preprocess_usgs_earthquake.py) | `dataset/usgs_earthquake/earthquakes.csv` | `--dims`、`--region`、`--bin-lat`、`--bin-lon`、`--bin-depth`、`--max-depth`、`--items`、`--time-bin` |

各CLIのオプションは `python3 experiments/preprocess/<script>.py --help` で確認できる。
同じ出力名のファイルがある場合は上書きするため、保存実験の入力を変える前に出典とハッシュを確認する。

NYC 311とNYPDの週・緯度・経度への変換は `preprocess/nyc.py` を共有する。
従来の2つのCLI名、既定値、出力ファイル名・形式は維持する。
前処理の境界・重複・不正行の扱いは `preprocess/tests/` で検証する。

3次元は時間・緯度・経度、4次元はさらに深度を座標とする。
同じセルのカテゴリを集合化して1行にするため、TSVの行数は元イベント数ではない。
地震データでは `--items` によりマグニチュード帯と深度帯を選べる。
出力名に条件を含み、対応する `_meta.json` に設定とアイテム対応を保存する。

修論の実入力・SHA-256・観測範囲・非空セル数は
[再計測レポート](reports/thesis_metadata.md)と[JSON](reports/thesis_metadata.json)を参照する。
軸長 `max + 1` と観測範囲 `max − min + 1`、設定上のビン数を区別する。
旧 `paper/research/DATASET_*.md` の説明はここへ集約し、古い件数や不存在のパスは引き継いでいない。
