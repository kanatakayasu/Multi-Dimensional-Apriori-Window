# 高安奏多 修士論文

Apriori-Windowを基盤とした、多次元トランザクションデータに対する密集アイテムセット領域の厳密抽出を扱います。全データが利用可能なバッチ処理を対象とします。書式は高橋泰平氏の修論テンプレートを基にしています。

2027-01-01の方針変更により、ストリーミング処理とその評価を本文・付録の対象から外しました。一次元Apriori-Windowは区間計算の基礎として説明し、一次元単独の比較とアブレーションは付録へ移しました。

## 原稿と実験構成

- [main.tex](main.tex)：表紙、和英要旨、目次、本文・付録の読み込み
- [sec/](sec/)：序論、関連研究、提案手法、実験方法、結果と考察、結論など
- [PDF](out/main.pdf)：現行原稿のビルド出力
- [master.bib](master.bib)：共通書誌。[確認記録](doc/bibliography_verification.md)
- [変更・検証記録](doc/md_focus_revision_20270101.md)

| 論文での位置 | 内容 | 保存記録のID |
|---|---|---|
| 実験A | 多次元の抽出結果と独立正解の一致、既存手法との比較。12条件・36反復 | A2 |
| 実験B | 入力規模・アイテム数・次元数に対する時間とメモリ。一次元は比較の基準条件 | B |
| 実験C | 多次元実データ4種類への適用。2種類で所定の計時反復が完了 | E |
| 付録：一次元比較 | 3条件・9反復と局所頻出手法との比較 | A1 |
| 付録：一次元アブレーション | Naive / Stride-only / Pruning-only / Full | C |

保存ID Dは掲載対象から外しました。保存済みの測定結果・入力・実装を削除せず、元の実験IDを保ちます。約128.2倍の高速化は一次元アブレーションの結果であり、多次元手法全体の速度比とは扱いません。

論文の窓幅は閉区間 `[s,s+W]` の `W`、多次元APIの `window_bins` は `B=W+1` です。最大パターン長の上限は設けません。非空セル数と元イベント数、ゼロ起点の軸長と観測範囲幅を区別します。

## ビルド

```sh
cd paper/5_修士論文
latexmk -interaction=nonstopmode -halt-on-error main.tex
```

pLaTeX・pBibTeX・dvipdfmxと日本語文献スタイル `junsrt.bst` を使用します。PDFは `out/main.pdf` に出力されます。

## 掲載図表の再生成

リポジトリルートで実行します。

```sh
python3 -m experiments.thesis.manuscript
```

既定の入力は [保存済みレポート](../../experiments/reports/thesis-20261120-real-32g/report.json) です。採掘・計時を実行せず、原レポート、台帳、元の図表を保持します。

- 本文Aと一次元補足の表・図は、保存A2/A1の行をそれぞれ選んで生成します。
- 本文Cの表・要旨・結果文は保存Eの数値から生成し、論文中の呼称を実験Cに揃えます。
- 実験B、一次元アブレーション、実データ領域の図は、元の図を同一バイト列のまま使用します。
- 出典run、対象条件、元レポートと生成物のSHA-256は [md_manuscript_sources.json](doc/md_manuscript_sources.json) に保存します。
- 現行の表は `table/thesis_main_*.tex` と `table/thesis_supplement_*.tex`、および実験Bの `table/thesis_results_B.tex` です。
- 未掲載となった旧図表の重複コピーは整理しました。原本は [保存runの表](../../experiments/reports/thesis-20261120-real-32g/tables/) と [保存runの図](../../experiments/reports/thesis-20261120-real-32g/figures/) に保持しています。

異なる保存レポートを使う場合は `--report` で明示します。実データの採用runと未完了状態もそのレポートに従い、別runの成功値で失敗を補いません。

## 現在の限界

- 多次元の移動条件は正解が単一アイテムだけであり、複数アイテムの移動領域を復元できたという結論には使いません。
- 実験Bの次元間比較には窓体積や密集度の違いが含まれます。
- NYPDとNYC 311は時間上限に達しています。途中出力や打切り時間を完全列挙・完了時間として扱いません。
- STCP-Minerは原著仕様・実装の照合が未完了で、未評価です。[調査記録](../../experiments/reports/stcp-source-audit-20261125/report.md)

## 保存した履歴

[変更前のREADME](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/8d28567/paper/%E9%AB%98%E5%AE%89%E5%A5%8F%E5%A4%9A/doc/history/readme-before-md-focus-20270101.md) と [以前の検討事項](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/8d28567/paper/%E9%AB%98%E5%AE%89%E5%A5%8F%E5%A4%9A/doc/history/discussion-before-md-focus-20270101.md) は当時の実験A〜Eと判断の記録です。旧題目・旧構成を現在の編集指示として扱いません。

実験を再実行する手順は本文の付録に記載しています。今回の構成変更では再実験を行っていません。
