# 旧DSAA EX-2草稿の自動更新処理

旧稿の表のプレースホルダーと `paper/DSAA2026/` を前提とした処理を履歴として保存する。
現行稿は表ではなく拡張版の図を使用するため、この2ファイルは実行用の入口ではない。
`--dry-run` でも実験や図生成が走る旧仕様を含む。元ファイルの内容は変更していない。

- 実験: `experiments/run/run_ex2_extended.py`
- 図生成: `experiments/run/plot_ex2_extended.py --output-dir <保存先>`
- v4の旧結果だけを図示: `experiments/figures/gen_fig_ex2_scalability.py`

コマンドはリポジトリルートから実行する。過去の測定結果は `experiments/results/` に保持する。
