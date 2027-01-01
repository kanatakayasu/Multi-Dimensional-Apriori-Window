# 提出用Word・PDFのACMテンプレート照合

2026-12-31。現在の [提出用Word](<../submission/Lagged Apriori.docx>) と [提出用PDF](<../submission/Lagged Apriori.pdf>) を確認した。原稿・Word・PDFの変更は行っていない。

**用紙・余白・フォント・ページ数などの基本書式は会議配布のACMテンプレートに適合する。ただし、厳密には2種類の段落スタイル指定が未反映であり、完全準拠とするには修正が必要。** 内容・グラフ・実験値の変更を必要とする指摘ではない。

## 確認基準と方法

[ICCDE Submission](https://www.iccde.org/submission.html) と、同ページが指定する [ACM Wordテンプレート](https://www.iccde.org/acm_template.docx) を再取得した。現在の配布テンプレートは、リポジトリ内の [保存済み原本](../template/acm_template.docx) とSHA-256が一致する。

Wordの用紙・余白・段組、スタイル定義と各段落への適用、直接指定の書式、メタデータ、画像・数式を調べた。PDFではフォントとサイズ、全ページの文字位置、図表配置を確認した。今回の全ページ一覧に加え、同一ハッシュのPDFについて直前に行った全10ページの拡大目視確認を引き継いだ。

対象は会議が公開配布する1段組の投稿用テンプレート。ACMの出版工程で行うTAPS検証や、採択後の個別指示への適合を確認した記録ではない。配布テンプレートにも、採択後は各出版先の案内に従うことが記されている。

## 適合を確認した項目

| 項目 | 結果 |
|---|---|
| 用紙・段組 | US Letter、1段組。公式Wordと一致 |
| 余白 | 上88 pt、下142 pt、左72 pt、右102 pt。公式Wordと一致 |
| 本文 | Linux Libertine O、9 pt。行間・段落設定の定義も一致 |
| タイトル・著者・所属 | 公式の `Title_document`、`Authors`、`Affiliation` を使用。タイトル12 pt、著者11 pt、所属9 ptをPDFでも確認 |
| 要旨 | `Abstract`、Linux Libertine O、8 pt。独立した「Abstract」見出しがない形式もテンプレートと一致 |
| 見出し | `Head1`〜`Head3` を使用。Linux Biolinum O、9 pt |
| 図・キャプション | 5図すべて `Image`。キャプションは `FigureCaption`、8 pt、図の下に配置。5図すべて代替テキストあり |
| 数式・疑似コード | 編集可能な数式264個。番号付き7式に `DisplayFormula` と右側の式番号。疑似コード2件に `AlgorithmCaption` / `Algorithm` |
| 謝辞・参考文献 | 謝辞は参考文献の前。公式スタイルを使用。8文献に `Bib_entry`、7 pt、番号付き引用を使用。参考文献は表セル内に置かれていない |
| メタデータ | 論文タイトル、英語指定 `en-US`、CCSのXMLが設定済み。CCSのID・説明はTeXと一致 |
| ヘッダー・フッター | なし。投稿用テンプレートの指示と一致 |
| ページ数・容量 | PDFは10ページ、1,102,295 bytes。Wordは366,713 bytes。公開要件の「8ページ超、最大10ページ」「4 MB以下」を満たす |
| PDF | 全フォント埋め込み済み。全10ページで本文がテンプレートの版面内に収まることを確認 |
| 編集履歴 | 変更履歴・コメントなし |

使用中の20種類の名前付き段落スタイルは、公式原本と定義が一致する。Word保存によるXML名前空間の追加や、組み込みスタイル名・日本語フォント別名のローカライズは、英語本文の書式変更と区別した。

数式は中央・右端タブで式と番号を配置している。図4・5のキャプション後の改ページ許可は局所的な配置設定であり、本文フォント・行間・余白を圧縮する変更はない。

## 修正すべき2点

### 1. 定義・補題・定理・証明のスタイル

テンプレートの「Math statements」は次のように指示する。

> Math statements should have the “Statement” style applied.

実際に用意されているスタイル名は `Statements`。現稿では、Definition 3.1、Lemma 4.1・4.2、Theorem 4.3、およびその説明・証明の計10段落が通常本文の `Para` になっている。

**最小対応：該当段落に公式の `Statements` を適用する。** 数式段落の `DisplayFormula` は維持し、文言・数式・証明内容を変更する必要はない。公式スタイルは斜体や段落前後の間隔も指定するため、適用後はWordからPDFを出し直して10ページに収まるか確認する。

### 2. 数式直後の本文スタイル

テンプレートの「Equations」は次のように指示する。

> the subsequent text after the DisplayFormula (numbered equation) or DisplayFormulaUnnum (unnumbered equation) must have the paragraph style ParaContinue applied.

現稿では、式(1)〜(7)の直後の7段落がいずれも `Para` になっている。

**最小対応：この7段落だけを `ParaContinue` に変更する。** 本文の内容を変更する必要はない。

段落の特定情報と冒頭文字列は [機械照合記録](../../../runs/iccde-template-audit-20261231/checks.json) に保存した。上の2点以外に、確認対象の基本書式について追加の必須修正は見つからなかった。

## 修正不要と判断した点

- `ACM Reference Format` の自論文引用欄は、テンプレート自身が採択後の処理で自動生成されると説明している。サンプル欄がないことだけを欠落とは判断しない。
- 公開配布Wordが1段組のため、ACMの出版用2段組サンプルに合わせて今の原稿を組み直す根拠はない。
- タイトル、言語、CCSメタデータは設定済みであり、追加対応は不要。

## ファイルの同一性

- Word：`2ea6f26bed37e2246154df07455dd2a5c1b628dce4b19d7c3e07d0383aeb3851`
- PDF：`9abb77fb0865da440bafaa44de1e492dce92e3724668dfb590c99896d01c5ed5`
- 会議配布テンプレート：`c465800167d2d9700cf96f755f2b8a27bfced2bf40fd55dfbcf8b3186ee4ccc5`

原本の再取得、抽出テキスト、XML照合、PDFフォント・版面検証、全ページ一覧画像は `runs/iccde-template-audit-20261231/` に保存した。今回の点検による提出ファイルの変更はない。
