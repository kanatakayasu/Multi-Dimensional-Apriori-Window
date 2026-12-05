# 実験と記録の構成

実験番号は論文ごとに異なる。現在のICCDE掲載条件は
[3配置の再現手順](../paper/ICCDE2027/doc/three_profiles_20261205.md)を参照する。

| 場所 | 役割 |
|---|---|
| `iccde/` | 現行ラグ定義の実験、比較手法、監査、集計。旧定義の生成処理も履歴として含む |
| `taimma/` | 旧投稿先から継承した生成・計測基盤。ICCDEからも利用するため残す |
| `thesis/` | 修士論文A〜Eの実行・評価・集計・独立参照 |
| `run/` | DSAA・AROBの実行スクリプトと他パイプラインの入口 |
| `common.py` | ファイルSHA-256、JSON保存、標本統計の共通処理 |
| `configs/` | 実行設定と、保存結果から掲載範囲を選ぶ設定 |
| `registry/experiments.csv` | run ID・目的・状態の台帳 |
| `reports/<run-id>/` | 追跡対象の測定記録・集計・監査 |
| `results/` | DSAA等の過去の測定結果。保存済み結果を上書きしない |
| `data/`・`preprocess/` | 前処理済み入力と前処理スクリプト |
| `figures/` | DSAAの図生成スクリプトと保存図。新規プレビューは `generated/`（Git対象外） |
| `archive/` | 現行稿では使わない旧草稿の自動更新処理 |
| `third_party/` | 比較手法の配布コードとライセンス |

生ログ、全出力、入力・ソース・バイナリの凍結コピーはルートの `runs/`（Git対象外）に保存する。
`reports/` だけで全生データがGitに含まれるわけではない。実験の再開は各runのソース・環境照合に従う。
共通コードの変更後に過去の未完了runを現在のコードで再開すると、ハッシュ不一致で停止する場合がある。
既存の凍結ソースと測定結果は書き換えない。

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
