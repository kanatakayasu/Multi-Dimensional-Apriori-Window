# ICCDE Word同期・確認記録

2026-12-04の明示指示により、日本語の最新差分を英語TeXへ反映し、現在の英語原稿全体を会議公式Wordテンプレートへ同期した。

- 原稿: [Word](../submission/iccde2027_full_paper.docx)
- 確認用: [Word由来のPDF](../submission/iccde2027_full_paper.pdf)
- 現行のページ数・ハッシュ・検証結果: [word_build_checks.json](word_build_checks.json)
- 前回の日英同期: [bilingual_sync_20261204_clarity_checks.json](bilingual_sync_20261204_clarity_checks.json)
- 旧定義のWord稿に対する過去の監査: [experiment_build_checks.json](experiment_build_checks.json)

## 反映範囲

タイトル、著者情報、アブスト、関連研究、問題定義、提案手法、実験章、結論、参考文献を同期した。
5.1には、EX-1では直接列挙と比較手法のパラメータ探索が可能な小規模データを、
EX-2・EX-3では高速化と計算費用を評価する大規模データを使う理由を追加した。
背景頻度・埋め込む関係・ラグ範囲も評価目的に合わせて設定する点を明記した。

EX-1は設計のみを掲載する。途中結果は掲載せず、実験は再開していない。
EX-4本文・図は除き、実データでの解釈性・有用性の評価は結論の今後の課題に含めた。
EX-2・EX-3の既存測定値と図は変更していない。

以後も日本語を編集の正本とする。次の英語更新・Word更新は、それぞれユーザーの明示指示後に行う。

## 変換方法

日英の各フォルダで `latexmk main.tex` を実行した後、リポジトリルートから実行する。

```sh
python3 -m venv /tmp/iccde-word-env
/tmp/iccde-word-env/bin/pip install pypandoc_binary==1.17 python-docx==1.2.0 PyMuPDF==2.2 lxml==6.2.1
/tmp/iccde-word-env/bin/python tools/scripts/build_iccde_word.py
```

依存関係は一時環境に置き、プロジェクト・システムの依存ファイルを変更しない。
中間TeX・DOCX、PNG、変換記録はGit対象外の `runs/iccde-word-build/` に生成する。
現在の変換処理は次の内容を維持する。

- 公式 `template/acm_template.docx` のスタイル定義とUS Letterの用紙・余白設定。
  サンプル本文・画像・ヘッダー・フッターは取り込まない。
- タイトルは `eng/main.tex`、著者・所属・メールは共通の `frontmatter/authors.tex`、
  キーワードは英語アブストから取得する。菅先生の連絡先は `s.suga@kansai-u.ac.jp`。
- 6章、関連研究3小節、提案手法の第3階層見出し、実験章4小節。
- 編集可能なOMML数式、番号付き7式、2本の疑似コードと2つの補題・証明。
  疑似コード内で改ページせず、入力・出力行はTeXと同じく行番号に含めない。
- 現行の4図と代替テキスト。Fig. 1は本文幅、Fig. 2は64%幅、Fig. 3・4は各32%幅で横並び。
  横並びには罫線なしの配置用Word表を1つ使う。データ表はない。PDF図を300 dpiの画像として取り込む。
- 引用文献7件を共有BibTeXと保存済みACM CSLから生成する。
  図・数式・節等の参照番号は英語TeXのauxで解決する。
  これらは固定文字列なので、TeXの番号が変わった場合は再生成する。

公式スタイルのXML一致と全余白・用紙サイズの一致を変換時にも検証する。
ページ合わせのためのフォント・余白変更は行わない。
LibreOfficeでもスクリプト体の数式文字を維持できるようUnicode文字を使い、数式の文字サイズは公式本文の9 ptに合わせる。
第3階層の見出しは、Pandocが未定義の `Heading3` を付けた場合も公式の `Head3` に対応付ける。

## PDF出力と確認

確認PDFはLibreOffice 26.8.3 ARMを専用プロファイルで起動して生成する。
システムにインストールせず、一時マウントした公式配布アプリから実行できる。
実行パスとFontconfigはローカル環境に合わせる。今回の例:

```sh
FONTCONFIG_FILE=/tmp/iccde-fonts.conf /tmp/iccde-lo/LibreOffice.app/Contents/MacOS/soffice \
  -env:UserInstallation=file:///tmp/iccde-lo-profile-20261204 \
  --headless --convert-to pdf --outdir /tmp/iccde-render \
  paper/ICCDE2027/submission/iccde2027_full_paper.docx
```

Fontconfigには `~/Library/Fonts` のLinux Libertine O・Linux Biolinum O・InconsolataN、
システムとLibreOfficeのフォントディレクトリを指定する。フォントやアプリ本体をリポジトリには追加しない。

出力PDFの全ページを確認し、本文・数式の欠落、図の切れ、見出し・キャプションの分離を点検してから
`submission/iccde2027_full_paper.pdf` に保存する。その後:

```sh
/tmp/iccde-word-env/bin/python tools/scripts/check_iccde_submission.py \
  --visual-reviewed --renderer 'LibreOffice 26.8.3 ARM'
```

監査では日英のコンパイルと引用・ラベルの対応、中間DOCXからの全段落・数式の保持、
図の数・幅・代替テキスト、PDF本文、数式番号・図番号・疑似コード・参考文献、ページ内への収まりを照合する。
旧実験の数値や旧図表数を検証条件に流用しない。

Microsoft Word本体での再描画・改ページは未検証であり、PDFはLibreOfficeによる確認結果である。
9〜10ページ・4 MB以下という保存済みの投稿要件との一致は監査JSONで別途報告する。
今回は進捗の同期であり、EX-1の完了や投稿準備の完了を意味しない。

前回のソース検証（Python 451件、Rust 101件）は `runs/iccde-20261204-clarity-sync/` に保存済みで、
以後アルゴリズム・実験コードの変更はない。今回の追加確認はTeX、Word変換処理、生成文書を対象とする。
