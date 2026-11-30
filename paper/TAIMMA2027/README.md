# TAIMMA 2027

TAIMMA 2027向けの英文原稿・日本語版原稿と、Springer LNCS形式の公式LaTeXテンプレート。
テンプレートは2026-11-27にSpringerの配布元から取得した。
2026-11-30に投稿先をICCDE 2027へ変更した。新しい要件・テンプレートは
[ICCDE2027](../ICCDE2027/README.md)を参照。同日に英日原稿をACM形式へ移行済み。以降の編集はICCDE側で行い、このフォルダは移行前の原稿として保持する。
2026-11-28に、範囲ラグと左辺の密集区間枝刈りを扱う論文のタイトル・著者・所属・
アブストを作成し、続けてIntroduction、Problem Definition、Proposed Method、Related Workを執筆した。
アブストは、Apriori-Windowによるパターンと密集区間の同時・厳密列挙を基盤とし、
時間的な関係への拡張と、既存の密集区間を再利用する枝刈りによって枠組みを強化する論調。
通常Apriori-Windowと有向集合ペア探索を含む全体を本稿の提案手法として扱う。
通常版もProposed Method内で説明し、既報を引用しながら、通常版と今回追加した部分の貢献を整理する。
2026-11-29に英日アブストを改訂し、ログ分析での用途、Apriori枝刈り・ストライド調整、
有向関係への適応、実験の順に整理した。キーワードのSliding windowsはAprioriに置き換えた。

**タイトル案：Lagged Apriori-Window: Exact Mining of Dense Intervals for Directed Itemset Pairs**

## 原稿のビルド

英語版は、リポジトリのルートから実行する。

```sh
cd paper/TAIMMA2027/eng
latexmk main.tex
```

日本語版は、別途リポジトリのルートから実行する。

```sh
cd paper/TAIMMA2027/jpn
latexmk main.tex
```

日本語版はXeLaTeXとxeCJKを使う。フォントはmacOSのHiragino Mincho ProN、
Hiragino Sans、Arial、Courier Newを指定し、欧文本文・数式は英語版と同じnewtx系を使う。
他の環境では `jpn/main.tex` のフォント指定を利用可能なものに置き換える。

PDFは英語版が [`eng/out/main.pdf`](eng/out/main.pdf)、
日本語版が [`jpn/out/main.pdf`](jpn/out/main.pdf)。現時点ではタイトル・著者・所属・
247語の英文アブストと対応する日本語版・キーワード、Introduction、Related Work、Problem Definition、Proposed Method、
第5・6章の見出し、
謝辞・利益相反の記載欄、付録の見出し、本文で引用した参考文献16件を含む。
Related Workは、頻出集合・局所区間、時刻間パターン、エピソードルールと計数、提案手法全体の位置づけの4節からなる。
Proposed Methodには通常のApriori-Windowの説明、二段階探索、疑似コード2件、
補題3件と完全性の定理、計算量を記載した。説明図は2点。
Experiments、Conclusionと付録の内容は今後執筆する。現在の草稿は英語版13ページ、日本語版14ページ。
日本語版は英語版の執筆済み内容を、章構成・数式・引用・参照ラベルを対応させて翻訳した。
実験・結論・付録の未執筆状態と、謝辞・利益相反の確認欄も英語版に合わせている。
著者名は確認済みのローマ字表記を維持し、図本体と参考文献データは英語版と共用する。
日本語版のページ数は英語版に合わせず、内容確認用として扱う。
日本語訳の検討記録と主張の根拠は
[`doc/frontmatter_draft.md`](doc/frontmatter_draft.md)、
[`doc/introduction_draft.md`](doc/introduction_draft.md)、
[`doc/related_work_draft.md`](doc/related_work_draft.md)、
[`doc/formalization.md`](doc/formalization.md) を参照。
著者4名・順序・所属大学は既存原稿から変更しないことを確認済み。
部局名・完全な機関住所・ORCIDは既存原稿にないため未記載。

## 実験設計

[`doc/experiment_design.md`](doc/experiment_design.md) に、正確性、同一仕様での比較、
アブレーション、規模・パラメータ感度、CASASの事例分析の5本を整理した。
通常Apriori-Windowも提案に含め、前処理の費用を含む評価とする。
比較構成・初期パラメータ・計測指標・追加実装・実施順を記載している。
EX-3・EX-4の確定条件と予備測定の記録は
[`doc/ex34_protocol.md`](doc/ex34_protocol.md)、再現手順は
[`apriori_window_pair/doc/experiments.md`](../../apriori_window_pair/doc/experiments.md) を参照。
EX-3・EX-4は主測定1,580試行と監査を完了した。[結果と解釈](doc/ex34_results.md)を参照。
2026-11-30に主測定の結果を日英アブストへ反映した。本文の実験章にはまだ転記していない。

## ファイル

| パス | 内容 |
|---|---|
| `eng/main.tex` | LNCSの設定・タイトル・著者・所属と各セクションの読み込み |
| `eng/sec/00_abstract.tex` | 英文アブスト（247語）・キーワード |
| `eng/sec/01_intro.tex` | Introduction |
| `eng/sec/02_related_work.tex` | Related Work |
| `eng/sec/03_problem_definition.tex` | Problem Definition |
| `eng/sec/04_proposed_method.tex` | Proposed Method |
| `eng/sec/05_experiments.tex` | Experiments |
| `eng/sec/06_conclusion.tex` | Conclusion |
| `eng/sec/07_credits.tex` | Acknowledgments / Disclosure of Interests（記載内容は未確定） |
| `eng/sec/08_appendix.tex` | Appendix（必要に応じて補足資料を追加） |
| `eng/sec/09_references.tex` | References（BibTeXによる自動生成） |
| `eng/.latexmkrc` | pdfLaTeX/BibTeXのビルド設定。生成物は `eng/out/`、文献検索先は `research/` |
| `eng/llncs.cls`, `eng/splncs04.bst` | 公式テンプレートから改変せずコピーしたスタイル |
| `jpn/main.tex` | 日本語版のLNCS・日本語フォント設定、タイトル・著者・所属と各章の読み込み |
| `jpn/sec/` | 英語版と同じ00〜09のファイル名を使った各章の日本語原稿 |
| `jpn/.latexmkrc` | XeLaTeX/BibTeXのビルド設定。生成物は `jpn/out/`、文献検索先は `research/` |
| `jpn/llncs.cls`, `jpn/splncs04.bst` | 英語版と同じ、改変していない公式スタイル |
| `doc/frontmatter_draft.md` | 日本語訳・著者情報の出典・主張と確認事項 |
| `doc/introduction_draft.md` | Introductionの日本語訳・論調・引用と実装の根拠 |
| `doc/related_work_draft.md` | Related Workの日本語訳・提案手法全体の位置づけ・引用根拠 |
| `doc/formalization.md` | 問題定義・通常版と拡張版の手順・証明・計算量の日本語説明 |
| `doc/experiment_design.md` | 実験5本の設計、比較条件、計測・再現性、実施順と残作業 |
| `doc/ex34_protocol.md` | EX-3・EX-4の確定条件、予備測定、評価範囲 |
| `doc/ex34_results.md` | 完了した主測定の結果、トレードオフ、論文に記載できる主張 |
| `eng/fig/pair_support.pdf` | 開始時刻単位の支持度と窓内包含の例 |
| `eng/fig/pruning_sweep.pdf` | 左辺・有向親による区間枝刈りと寄与区間の例 |
| `eng/fig/example_data.json` | 図の元系列・支持度・区間の直接列挙結果 |
| `template/samplepaper.tex` | 公式サンプル原稿 |
| `template/samplepaper.pdf` | 配布元に含まれるサンプル PDF |
| `template/llncs.cls` | LNCS 文書クラス |
| `template/splncs04.bst` | 配布元の BibTeX スタイル |
| `template/llncsdoc.pdf` | 文書クラスの説明書 |
| `template/latex-proceedings-template.zip` | ダウンロードした ZIP 原本 |
| `doc/instructions-for-authors.pdf` | Springer Computer Science Proceedings の執筆要領 |
| `sources.json` | 取得元 URL・取得日・SHA-256・展開ファイル一覧 |
| `research/literature_review.md` | 固定ラグ・2時点集合ペアの関連研究29文献（2026-11-28調査） |
| `research/gap_analysis.md` | 既存研究との重なり、未確認の差、比較評価案 |
| `research/positioning_range.md` | 現行の範囲ラグ版と既存研究との比較・貢献・評価方針 |
| `research/refs.bib` | 調査29文献、Apriori-Window、Apriori、FP-GrowthのBibTeX（計32件） |
| `research/sources.json` | 各文献の確認元・確認日・証拠範囲 |

`template/` のZIP展開ファイルは改変していない。英文の執筆は `eng/`、日本語版は `jpn/` で行う。
DSAAと同じ通し番号付きファイル名を使い、AROB・DSAAと同様に `main.tex` から
`\input{sec/01_intro}` などで読み込む。アブストのファイル番号は00だが、
紙面上の章番号は付けず、Introductionから1〜6とする。

本文の後は「謝辞・利益相反 → 付録 → 参考文献」の順。
LNCSの執筆要領に合わせ、付録は参考文献の前に置く。末尾のこれらの見出しは番号なし。
参考文献の書誌データは `research/refs.bib` を共用し、公式の `splncs04` で整形する。
日本語版では `eng/fig/` の図を参照し、キャプションを日本語化している。
英語版を改訂した際は、対応する日本語版の章も更新する。
Introductionの執筆に伴い、暫定の `\nocite{...}` を外し、本文で引用した文献だけを出力する。
基盤となるApriori-Window論文はarXivの書誌・要旨を確認して追加した。
関連研究29文献の調査記録は固定ラグ初版を対象としており、現在の範囲ラグ版との
比較は `research/positioning_range.md` とRelated Workに反映した。
CP-growthは本文まで確認し、相対時刻付きパターンの周期的区間と本稿の固定窓密度を区別した。
謝辞の資金提供者や利益相反の有無は未確認のため、記載欄にはDraftと明示している。

## 説明図の生成

リポジトリルートで実行する。Python 3とMatplotlibが必要。

```sh
python3 tools/scripts/gen_figs.py --output-dir paper/TAIMMA2027/eng/fig
```

図のPDFと確認用PNGを `eng/fig/` に生成する。図は説明のために構成した系列を用い、
実験結果ではない。支持度を元バスケットから直接列挙し、本文の区間および
最初の後件から導いた寄与区間との一致を確認してから描画する。
本文ではベクターPDFを読み込み、PNGは表示確認に利用する。

## サンプルのビルド

リポジトリのルートから実行する。

```sh
cd paper/TAIMMA2027/template
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=out samplepaper.tex
```

生成物は `template/out/` に出力される。配布元の `samplepaper.pdf` は保持される。
TeX 環境には `llncs` の依存パッケージに加え、サンプルで使用する
`newtxtext`、`newtxmath` などが必要。

## 投稿に向けた基本条件

2026-11-28に会議公式サイトの「Submission Guideline」を再確認した。
書式はSpringer LNCSの1段組。

- 通常論文：**12〜15ページ**（原文："Full papers: minimum 12 pages, maximum 15 pages."）。
- ショートペーパー：**6ページ以上**（原文："Short papers: minimum 6 pages."）。
  「6ページ以内」ではない。会議のこの案内にはショートの上限は明記されていない。

査読は single-blind で、原稿には著者氏名・所属（完全な機関住所を含む）・
メールアドレスを記載する。公式テンプレートの Abstract は 150〜250 語。
最新の締切・投稿条件は会議公式サイトで確認する。

- [TAIMMA 2027 公式サイト](https://www.taimma-conf.org/)
- [Springer 公式テンプレート・執筆要領](https://link.springer.com/series/558/information-for-authors-and-editors)
- [Microsoft CMT 投稿先](https://cmt3.research.microsoft.com/TAIMMA2027)
