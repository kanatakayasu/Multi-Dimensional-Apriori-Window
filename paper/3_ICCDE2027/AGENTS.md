# ICCDE原稿の編集方針

リポジトリ全体の指示と併せて適用する。ユーザーの最新指示を優先する。

- 日本語版（`jpn/main.tex`、`jpn/sec/`）を修正の正本とする。
- 英語TeXは同期の明示指示がある時だけ、日本語の累積変更を反映する。
- Wordの同期には別途明示指示が必要。英語TeXの同期許可はWordの同期許可ではない。
- 日本語のみの編集が、共用の図表・書誌・frontmatterを通じて英語に及ばないよう配慮する。
- 日本語編集時は日本語をコンパイルする。英語同期時はタイトル・見出し・本文・図表・用語・引用を照合し、日英をコンパイルする。
- 測定値、監査記録、凍結済みの入力・ソース・バイナリは文章修正の対象にしない。
- 実験の再実行は別途指示を待つ。現行掲載範囲の再集計には保存済み結果を使う。
- 過去の経緯は [履歴](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/history/editorial-notes-before-cleanup-20261205.md)を参照し、古い「実行中」「保留」を現行指示として扱わない。

## 現行状態（2026-12-31）

- EX-1〜3は局所集中（Localized）、短期反復（Fragmented）、集中期間の不一致（Misaligned）の3配置。
  全域頻出（Dense）は掲載から外したが、全配置の測定結果を保存している。
- EX-1は15入力、EX-2は12条件・240試行、EX-3は15条件・300試行を掲載。
  EX-3元runは4配置・400試行を完了・監査済み。日英とも最新の3配置を反映済み。
- 日本語・英語TeXは10ページ。内容・図の再現手順は [掲載範囲](doc/three_profiles_20261205.md)を参照。
- 採用した査読修正1・2・4を日英TeXとWordに同期済み。EX-1の複数アイテム検証、EX-2の前処理・入出力を含む速度比、他手法との比較解釈を反映した。EX-3の総処理時間表は追加しない。
- 現行Wordは `submission/Lagged Apriori.docx`。Microsoft Wordから出力した `submission/Lagged Apriori.pdf` が提出用（10ページ）。全ページを確認済み。
  `submission/iccde2027_full_paper.docx` と同名PDFは2026-12-05の旧生成稿で、今回の査読修正は未反映。PDFはLibreOfficeの確認用（11ページ）。
  [提出ファイルの区別](submission/README.md)と[今回の同期・検証](doc/word_sync_20261231.md)を参照。
- `archive/assets/` は現行稿で使わない図表。履歴の出典JSONに記録された旧パスは `archive/assets/moves.json` で確認する。
