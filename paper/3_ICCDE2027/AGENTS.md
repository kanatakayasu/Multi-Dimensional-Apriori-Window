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

## 現行状態（2026-12-05）

- EX-1〜3は局所集中（Localized）、短期反復（Fragmented）、集中期間の不一致（Misaligned）の3配置。
  全域頻出（Dense）は掲載から外したが、全配置の測定結果を保存している。
- EX-1は15入力、EX-2は12条件・240試行、EX-3は15条件・300試行を掲載。
  EX-3元runは4配置・400試行を完了・監査済み。日英とも最新の3配置を反映済み。
- 日本語・英語TeXは10ページ。内容・図の再現手順は [掲載範囲](doc/three_profiles_20261205.md)を参照。
- 明示指示によりWordも同期済み。生成稿は `submission/iccde2027_full_paper.docx`。
  同名PDFはLibreOfficeの確認用（11ページ）。ユーザーのWord出力 `submission/Lagged Apriori.pdf` が提出用（10ページ）。
  [提出ファイルの区別](submission/README.md)と[検証](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/user_word_pdf_20261205_checks.json)を参照。
- `archive/assets/` は現行稿で使わない図表。履歴の出典JSONに記録された旧パスは `archive/assets/moves.json` で確認する。
