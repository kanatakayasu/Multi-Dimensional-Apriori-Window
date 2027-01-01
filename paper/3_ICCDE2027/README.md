# ICCDE 2027 — Lagged Apriori-Window

日本語を内容の正本とし、英語・Wordはそれぞれ明示指示時に同期する。
2026-12-31現在、採用した査読修正1・2・4を日英TeXとWordに反映済み。日英TeX・Word出力PDFはいずれも10ページ。

## 原稿と提出ファイル

| 用途 | ファイル |
|---|---|
| 日本語TeX | [jpn/main.tex](jpn/main.tex)・[PDF](jpn/out/main.pdf) |
| 英語TeX | [eng/main.tex](eng/main.tex)・[PDF](eng/out/main.pdf) |
| 査読修正を同期したWord原稿 | [Lagged Apriori.docx](<submission/Lagged Apriori.docx>) |
| Microsoft Wordから出力した提出用PDF | [Lagged Apriori.pdf](<submission/Lagged Apriori.pdf>)（10ページ、約1.10 MB） |
| 2026-12-05の旧生成稿・確認PDFとの区別 | [submission/README.md](submission/README.md) |

現行提出PDFの全ページ・書式・内容の確認は [同期・検証記録](doc/word_sync_20261231.md)。
2026-12-05に自動生成したLibreOfficeの確認PDF（11ページ）には今回の査読修正を反映していない。
ファイルを準備・検証した記録であり、会議への提出完了を表すものではない。

## ビルドと構成

リポジトリルートから実行する。

```sh
(cd paper/3_ICCDE2027/jpn && latexmk main.tex)
(cd paper/3_ICCDE2027/eng && latexmk main.tex)
```

英語はpdfLaTeX、日本語はXeLaTeX・xeCJKを使用する。macOSのHiraginoフォントが必要。
クラスは `\documentclass[manuscript,screen]{acmart}`（1段組、査読用行番号なし）。
これはTeX執筆用設定であり、会議が直接配布する公式テンプレートはWordである。

- `sec/00_abstract.tex`、`01_intro.tex`〜`06_conclusion.tex`、`07_credits.tex`、`08_references.tex`、`09_appendix.tex` を各言語の `main.tex` から読む。
- `frontmatter/`: 日英共通の著者情報・会議情報・CCS。
- `research/refs.bib`: 共通書誌。ACM標準スタイルの著者名アルファベット順。現行稿は8文献。
- `style/`: 固定版のACMクラス・BibTeXスタイル。配布物を変更しない。
- `eng/fig/`・`jpn/fig/`: 現行稿で使う5図と再現用JSONのみ。
- `archive/`: 旧稿・旧定義・未掲載図表。[旧図表の移動対応表](archive/assets/moves.json)。
- `template/`: 会議配布WordとCTAN配布ACM LaTeX資料。[取得元](sources.json)。

旧詳細稿は `(cd paper/3_ICCDE2027/eng && latexmk expanded.tex)`（日本語は `jpn`）でビルドする。
保存済みセクション本文を保ち、ドライバで `archive/assets/` の旧図表を参照する。

## 掲載中の実験

3配置は局所集中（Localized）、短期反復（Fragmented）、集中期間の不一致（Misaligned）。
全域頻出を含む元測定の全記録は保持する。EX-1は本稿の定義に対する出力の一致を比較し、他手法との計算コスト比較は掲載しない。
EX-1には複数アイテムを含む全8,160条件の正確性検証を追記した。
EX-2・3の時間図は通常Apriori-Window前処理を除くラグ段階である。EX-2本文には前処理込みの採掘時間と入力・結果出力まで含む時間の速度比も追記した。EX-3の総処理時間表は追加しない。

| 実験 | 元run | 掲載範囲 |
|---|---|---|
| EX-1：比較 | `iccde-20261204-ex1-four-profiles-v1` | 3配置×5 seeds、G=[1,3]、15入力 |
| EX-2：アブレーション | `iccde-20261203-review-ex23-v1` | 3配置×4構成、12条件・240試行 |
| EX-3：系列長 | `iccde-20261204-ex3-four-profiles-v1` | 3配置×5系列長、15条件・300試行 |

[掲載範囲・数値・図の再現手順](doc/three_profiles_20261205.md)と[照合記録](doc/three_profiles_20261205_checks.json)を参照。
各言語の `fig/ex1_measurement_source.json`、`ex2_measurement_source.json`、`ex3_measurement_source.json` に出典と集計値を保存する。
EX-4実データは [結果](doc/ex4_results.md)を保存し、本文には掲載せず今後の課題とする。
前件・後件を同じ窓に要求した旧実験値は、現行定義の結果として使用しない。

## 関連文書

- [定義・証明](doc/formalization.md)・[証明監査と検証](doc/proof_review_20261204.md)
- [編集方針](AGENTS.md)
- [投稿要件・日程・公式出典](doc/submission_requirements.md)
- [Word生成・確認手順](doc/word_build.md)
- [査読修正のWord同期・PDF検証](doc/word_sync_20261231.md)
- [実験設計](doc/experiment_design.md)
- [前件のみを窓内とする定義への改訂](doc/antecedent_window_revision.md)
- [整理前のREADMEと改訂履歴](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/history/readme-before-cleanup-20261205.md)
- [旧投稿先TAIMMAの保存稿（Git履歴）](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/TAIMMA2027/README.md)

`doc/` の実験設計・結果・監査には実施時点の方針を残す。過去の「保留」「未同期」は
現在の指示として扱わない。反映済みの初稿・途中の文章同期チェック・重複したREADME履歴は整理し、
必要な旧記録へのリンクはGitの保存版へ向けている。
