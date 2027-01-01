# 現行稿から外した図表

2026-12-05に現行の `eng/fig/`、`jpn/fig/`、`tables/` から移動した。
元パスとSHA-256は [moves.json](moves.json)。ファイル内容は変更していない。

- `eng/fig/pair_support.*`・`pruning_sweep.*`、`ex4_time/memory/output.pdf`、`ex5_*.pdf`、
  `tables/`: 両時点窓内という旧定義の保存稿で使用する図表。
- 日英の `ex4_hh113.*`・`ex4_mv001.*` と出典JSON: 現行定義の実データ実験。掲載から外したが記録は保持。
- `jpn/table/ex1_cost.tex`: 掲載から外したEX-1計算コスト表。

保存稿は従来どおり日英の原稿ディレクトリで `latexmk expanded.tex` によりビルドできる。
ドライバ側の検索パスを変更し、保存済みセクション本文は変更していない。
旧生成物のJSONに含まれるパスは生成当時の記録であり、移動先は上記対応表で解決する。

旧定義の表・測定図: `python3 -m experiments.iccde.paper_assets`
旧説明図: `python3 tools/scripts/gen_figs.py`
いずれもこのアーカイブへ生成する。実験は再実行しない。
