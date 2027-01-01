# ICCDE Word同期・確認記録

> 実施時点の記録。現在の掲載範囲・同期状態は [原稿案内](../README.md) を参照する。

2026-12-05の「次はWordに反映」という指示に基づき、3配置へ統一した最新の英語TeX全体を公式Wordテンプレートへ同期した。

**追加確認：ユーザーがMicrosoft Wordから出力した [Lagged Apriori.pdf](<../submission/Lagged Apriori.pdf>) は10ページ・1,099,816 bytes。**
3配置の最新版であること、本文191箇所、図5点、番号付き7式、疑似コード2本、参考文献8件を照合し、全10ページを目視確認した。
用紙・余白・フォント埋込み・図と数式の表示に問題を認めなかった。PDF自体は編集していない。
[ユーザー出力PDFの検証](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/user_word_pdf_20261205_checks.json)を参照。下記11ページはLibreOfficeでの確認用出力の結果である。

- [Word原稿](../submission/iccde2027_full_paper.docx)
- [確認用PDF](../submission/iccde2027_full_paper.pdf)
- [現行のハッシュ・検証結果](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/word_build_checks.json)
- 英語TeXは10ページ。公式Wordテンプレートで変換し、LibreOfficeで出力した確認PDFは**11ページ**。
  Word約0.32 MB、PDF約0.70 MB。4 MB以下だが、確認PDFは公開上限10ページを超える。
  今回は内容の同期であり、ページ合わせのための本文削除・フォント縮小・余白変更は行っていない。

## 反映範囲

タイトル、著者・所属・メール、アブスト、キーワード、関連研究、問題定義、提案手法、実験、結論、謝辞、参考文献を同期した。
現在の英語TeX・日本語TeXは編集していない。8件の参考文献の番号も英語TeXと照合した。

- 全実験で局所集中・短期反復・集中期間の不一致の3配置を掲載する。
- EX-1：ラグ範囲[1,3]・15入力とF1/Jaccardヒートマップ。
  平均F1・JaccardはG-LSPで0.505・0.542、SSPMTWで1・0.542。
  SSPMTWのパターン集合が一致したことと、比較手法の被覆期間が一致しなかったことを区別する。
- EX-2：3配置のアブレーション。通常版前処理を除くラグ段階時間、12.1〜17.6倍の結果。
- EX-3：完了・監査済みrunの3配置・15条件・300試行を掲載する。
  100万時刻で7.03秒・4.79秒・5.18秒、平均ピークRSSは175.4・137.2・157.8 MiB。
  [3配置への統一記録](three_profiles_20261205.md)の要旨・本文・結論と図を反映済み。
- 6章、8小節、6つの第3階層見出し、1定義、2補題、1定理、3証明。
- 編集可能なOMML数式253個、番号付き7式、疑似コード2本。
- 図5点と代替テキスト。Fig. 1は本文幅、Fig. 2は82%、Fig. 3は64%、Fig. 4・5は各36%幅で横並び。
- 参考文献8件と謝辞。EX-4は掲載せず、実データ評価は今後の課題とする。

更新先は `submission/iccde2027_full_paper.docx` と同名PDF。
ユーザーが保存した `submission/Lagged Apriori.docx` と `Lagged Apriori.pdf` は変更していない。
以後は再び日本語を編集の正本とし、英語・Wordの更新はそれぞれ次の明示指示後に行う。

## 変換方法

既存環境 `/tmp/iccde-word-env` のPandoc、python-docx、PyMuPDF、lxmlを用いる。
新規環境が必要な場合の依存関係は [word_build_checks.json](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/c04f7fd/paper/ICCDE2027/doc/word_build_checks.json) に記録している。
英語フォルダで `latexmk main.tex` を実行し、auxの参照番号を最新にした後、リポジトリルートで実行する。

```sh
/tmp/iccde-word-env/bin/python tools/scripts/build_iccde_word.py
```

中間TeX・DOCX、300 dpiの図PNG、変換記録は `runs/iccde-word-build/` に生成する。
公式 `template/acm_template.docx` のスタイルXML、US Letterの用紙・余白を維持する。
テンプレートのサンプル本文・画像・ヘッダー・フッターは含めない。
著者情報は `frontmatter/authors.tex`、本文・図は `eng/`、参考文献は共有BibTeXとACM CSLから取得する。
図番号・式番号・引用番号は英語TeXのauxに対応させる。
数式は編集可能なOMML、疑似コードは途中改ページを避ける段落、横並び図のキャプションは罫線なしの配置用表とする。

謝辞の公式 `AckHead` / `AckPara` スタイルを使用し、現行TeXから定義・補題・定理・証明の個数を読み取って照合する。
今回、Pandocが集合差記号をASCIIバックスラッシュとしてOMMLへ出力し、LibreOfficeで表示が崩れる問題を修正した。
変換用の中間TeXだけで `\setminus` を数学記号U+2216へ置換し、元のTeXと数式の意味を保持する。
DOCX・PDFで2箇所の集合差記号を照合し、PDFの数式エラー表示も検査する。
公式のスタイル定義自体は変更しない。

## PDF出力と確認

今回の確認PDFはLibreOffice 26.8.3 ARMで出力した。
変換時にこちらからMicrosoft Word本体での再保存・PDF出力は行っていない。
その後、ユーザー提供のWord出力PDFで10ページに収まることを確認した（冒頭参照）。

```sh
FONTCONFIG_FILE=/tmp/iccde-fonts.conf /tmp/iccde-lo/LibreOffice.app/Contents/MacOS/soffice \
  -env:UserInstallation=file:///tmp/iccde-lo-profile-three-profiles-20261205 \
  --headless --convert-to pdf --outdir runs/iccde-word-sync-three-profiles-20261205 \
  paper/3_ICCDE2027/submission/iccde2027_full_paper.docx
```

全11ページを目視確認し、本文・数式・図・キャプションの欠落や切れがないことを確認した。
確認後のPDFを `submission/iccde2027_full_paper.pdf` に保存し、次を実行した。

```sh
/tmp/iccde-word-env/bin/python tools/scripts/check_iccde_submission.py \
  --visual-reviewed --renderer 'LibreOffice 26.8.3 ARM'
```

監査では、中間DOCXの144段落・数式の保持、PDFの長い本文文字列191箇所、見出し・証明・式番号・疑似コード番号、
5図の幅・代替テキスト、8文献、ページ内への収まりを照合した。
別途、3配置の掲載値・文言を照合し、原稿・図・実験記録・ユーザー保存の提出用コピーなど174ファイルの不変を確認した。
ページ上限・ファイルサイズと、内容変換の正確性は別々に記録する。

今回の旧Word・旧PDF、ソースのハッシュ、画像・ログ・補足検証は `runs/iccde-word-sync-three-profiles-20261205/` に保存した。
