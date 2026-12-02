# ICCDE 2027 投稿準備

確認日：2026-11-30。投稿先をTAIMMAから **2027 13th International Conference on Computing and Data Engineering（ICCDE 2027）** に変更するための要件・テンプレート。
対象は [ICCDE公式サイト](https://www.iccde.org/) の会議である。
**投稿区分はFull Paper（論文集掲載を目指す）に決定。ユーザー確認：2026-11-30。**

2026-11-30に、TAIMMAの日英草稿を **ACM投稿用の1段組** へ移行した。
現在の執筆先はこのフォルダの`eng/`と`jpn/`。移行時の詳細稿を保存したうえで、
後続の依頼に従い、EX-5・POERMH比較を追加して9〜10ページ向けの短縮稿を作成した。
**TeXを執筆・管理の正本とし、最終稿は会議公式Wordテンプレートへ移す**方針を確認済み。
このTeXは編集用の近似書式であり、LaTeX版をそのまま提出する前提にはしない。

**2026-12-01以降の編集は日本語版を先行する。** 英語への反映を指示された時点で、
日本語の累積修正をすべて英語版へ反映する。それまでは英語原稿・英語Word稿を自動更新しない。
同期基準は`8a423bc`。[編集方針](AGENTS.md)と[日本語の用語点検・反映状況](doc/terminology_review_jpn.md)を参照。
日本語版にはタイトル・アブスト・本文の用語整理に加え、**前件のみの窓内計数とラグ出現位置列への
Scan Stride Skipping**を反映済み。関連研究は時間的関係を扱う研究を統合した4小節とし、論文全体で19件の文献を引用する。
これらは英語への累積反映待ちである。
[定義・実装・原稿の改訂記録](doc/antecedent_window_revision.md)を参照。
[関連研究の構成・出典確認](doc/related_work_expansion_jpn.md)も記録した。

## 原稿とビルド

リポジトリルートから、それぞれ実行する。

```sh
cd paper/ICCDE2027/eng
latexmk main.tex
```

```sh
cd paper/ICCDE2027/jpn
latexmk main.tex
```

- [英語PDF](eng/out/main.pdf)／[英語main.tex](eng/main.tex)：英語執筆用原稿。pdfLaTeXを使用。
- [日本語PDF](jpn/out/main.pdf)／[日本語main.tex](jpn/main.tex)：内容確認用の対応原稿。XeLaTeX・xeCJKを使用。
- 日本語TeXは9ページ（提案手法までの推敲用に実験・結論を一時除外、Fig. 2はAABA--の数直線による説明図）、同期基準時の英語TeXは10ページ。公式Wordのページ数とは別に管理する。
  [日本語版の検証記録](doc/jpn_revision_checks.json)と、英語への[反映待ち一覧](doc/terminology_review_jpn.md)を参照。
- [公式Word稿](submission/iccde2027_full_paper.docx)／[Wordからの確認PDF](submission/iccde2027_full_paper.pdf)：
  公式テンプレートの1段組・本文スタイル・余白を維持。LibreOfficeで10ページ、4 MB以内。
  Microsoft Wordによる改ページの確認は未実施。[変換・確認記録](doc/word_build.md)を参照。
- [最終内容点検](doc/final_content_review.md)：同期基準時までの定義・枝刈り・実験説明・再現性の修正を日英に反映。
  [投稿条件の再確認](doc/submission_conditions_review.md)：匿名化・提出拡張子・締切時刻の3点は未確定。
  公式出典と未送信の問い合わせ案を記録した。
- 詳細な日英稿は[保存先](archive/expanded-20261130/README.md)を参照。
  `eng/expanded.tex`と`jpn/expanded.tex`で再コンパイルできる。
- 旧定義のEX-1〜5・POERMH結果は英語版と凍結記録に残す。現行日本語版では旧性能値や
  旧出力件数を新定義の結果として掲載しない。実験は未再実行。旧日本語実験章は
  [保存先](archive/both-endpoints-20261201/README.md)に保持した。[EX-1/2の結果](doc/ex12_results.md)，
  [EX-3/4の結果](doc/ex34_results.md)，[ビルド・数値照合](doc/experiment_build_checks.json)を参照。
- 日英とも未定義参照・欠字・はみ出しはない。既存の配置由来のUnderfull通知と，
  書誌データの住所・プレプリント巻号等に関するBibTeX通知は記録に残す。

英語版は`\documentclass[manuscript,screen]{acmart}`を使い、ページ番号を表示する。会議指定にない赤い査読用行番号は表示しない。
日本語版も同じ設定を使い、見出しと定理名を日本語化した。
日本語フォントはmacOSのHiragino Mincho ProN／Hiragino Sans。別OSではフォント指定の変更が必要。
クラス・BibTeXスタイルは`.latexmkrc`が`style/`の固定版を読み込み、参考文献は`research/refs.bib`を共用する。
日本語先行の書誌は`jpn/refs_additions.bib`で管理し、現在は収録5件のうちECLATとPrefixSpanの2件を引用する。
英語への同期指示があるまで共用書誌に統合しない。
クラスとスタイルの原本は変更していない。詳細は[移行記録](doc/migration.md)。

各節は`sec/00_abstract.tex`、`01_intro.tex`〜`06_conclusion.tex`、`07_credits.tex`、
`08_references.tex`、`09_appendix.tex`に分け、`main.tex`から読み込む。
現在の日本語版では`05_experiments.tex`と`06_conclusion.tex`の読み込みをコメントアウトし、
提案手法の後に参考文献を置く。両ファイルは再開用の草稿として保持する。
日本語の`09_appendix.tex`は現在コメントのみで、改訂履歴の付録は表示しない。
定義変更・旧実験の保存先は[改訂記録](doc/antecedent_window_revision.md)で管理する。
ACMに合わせ、アブスト・CCS・キーワードを`\maketitle`の前、参考文献を付録の前へ配置した。
著者・所属・メール、会議情報、CCSは`frontmatter/`で日英共用。匿名化の指定は未確定なので、確認済みの著者情報を表示する。
DOI・ISBN・権利情報は未割当として空欄／`none`にしている。ACM Reference Formatは草稿のメタデータによる自動表示で、採択・出版済みを意味しない。

提案手法は、通常Apriori-WindowとLagged Apriori-Windowのそれぞれを、アルゴリズムの概要、
Apriori Interval Pruning、Scan Stride Skippingの3小節で説明し、正確性と計算量を後続の節にまとめる。
説明図は日本語専用の`jpn/fig/ordinary_stride.pdf`と`jpn/fig/lagged_postings.pdf`。
図1はAROBを参考にした密集・非密集時の窓移動、図2は系列AABA--のラグ条件の判定と出現位置列の出力を示す。
図2では一本の数直線の上にA、下にBを置く。ラグ範囲[1,2]に対し、時刻1のAから
Bを探す範囲2〜3を矢印と色帯で示す。同じ線上で時刻1、2のAに「残す」、時刻4のAに「除く」と付記し、
Aの時刻列(1,2)を得る。
図2には観測窓を入れず、得られた位置列に図1と同じスキップ規則を適用することを本文で説明する。
旧Fig. 1（`antecedent_stride`）は削除した。英語図は更新していない。
構成例の再生成（実験ではない）はリポジトリルートで実行する。日本語ラベルにはYuGothicを使用する。

```sh
python3 tools/scripts/gen_figs.py --iccde-stride
```

実験表とEX-4の図は，測定報告から再生成する。表の数値は日英で共用する。

```sh
python3 -m experiments.iccde.paper_assets
```

## 日程・投稿先

| 項目 | 公式案内 |
|---|---|
| 開催 | 2027年2月17〜19日、Phuket, Thailand |
| 投稿締切 | **2026年12月5日**。締切時刻・タイムゾーンは公開ページに記載なし |
| 採否通知 | 2026年12月25日 |
| 登録締切 | 2027年1月5日 |
| 投稿システム | [ICONF](https://confsys.iconf.org/submission/iccde2027)。アカウントが必要 |
| 本研究に対応するトラック | Track 5: Artificial Intelligence and Data Mining。アルゴリズムを中心に扱うTrack 2も関連 |

日程の出典：[公式トップページ](https://www.iccde.org/)。分野の出典：[Call for Papers](https://www.iccde.org/cfp.html)。

## 論文の制約

[Submission](https://www.iccde.org/submission.html) と、そこから配布されるWordテンプレートを確認した。

| 項目 | 確認結果 |
|---|---|
| 投稿区分 | 論文集掲載を希望する場合はFull paper。Abstractのみは口頭発表用で、論文集には掲載されない |
| Short Paper | 2026-11-30にSubmission・CFP・Registrationを再確認したが、独立したShort Paper区分やそのページ制限は記載されていない |
| ページ数 | **最大10ページ、8ページ超**。原文は “should be more than 8 pages”。整数ページで準備するなら9〜10ページがこの記述に合う |
| ページ数に含むもの | 図・表・参考文献をすべて含む |
| ファイル容量 | **4 MB以下** |
| 投稿時の段組 | 会議配布のWordテンプレートは **1段組**。本文にも1段組を保ち、スタイル・余白を変更しないと記載 |
| Word原本の設定 | US Letter（8.5×11インチ）。本文`Para`スタイルはLinux Libertine O、9 pt。これは取得ファイルの設定であり、LaTeXへ手動で転記する独立規定ではない |
| 査読 | “blind peer-reviewing”。single-blind / double-blind の区別は明記されていない |
| 匿名化 | 会議としての要否は未確認。テンプレートの「double-blindなら著者情報を除く」は条件付きの汎用説明 |
| アブストの語数 | 会議ページには指定なし。現在の英文317語（空白区切り）。LNCSの150〜250語をICCDEの規定とは扱わない |
| 章構成 | 会議独自の固定章構成は見当たらない。現在のIntroduction〜Conclusionの構成を出発点にできる |
| ファイル形式 | 公開ページでは投稿可能な拡張子を明記していない。Wordテンプレートは配布されているが、PDF必須・LaTeXソース必須とは断定できない |
| 独創性・重複投稿 | 未発表で、査読中に他会議・雑誌へ同時投稿しない。既発表の自著を再利用する場合は引用し、今回の追加貢献とその意義を明示する |

「1登録につき10ページまで、超過ページは有料」という文言もあるが、同じページには投稿上限10ページとある。
**超過料金を払えば10ページを超えて投稿できるとは判断しない。** 超過の上限・単価は公開ページにない。
付録や補足資料の別枠も明記されていないため、参考文献や付録を上限外として扱わない。

ACMでは投稿原稿と出版版の書式を区別する。標準クラスの`sigconf`は2段組だが、
ICCDEが投稿時に`sigconf`を指定した事実は確認できていない。
現時点で「2段組10ページまで」として原稿量を見積もる根拠はない。

## 保存したテンプレート

| ファイル | 出典・位置づけ |
|---|---|
| [template/acm_template.docx](template/acm_template.docx) | **会議公式ページが直接指定するテンプレート**。リンク表示は`.doc`だが実ファイルは`.docx` |
| [template/acmart.zip](template/acmart.zip) | [CTAN](https://ctan.org/pkg/acmart)配布のACM標準LaTeXクラス原本。ICCDE専用配布物ではない |
| [template/acmart/README](template/acmart/README) | 配布元・保守者・LPPL 1.3ライセンス・更新履歴。取得版は2.22 |
| [template/acmart/acmart.pdf](template/acmart/acmart.pdf) | クラスの説明書 |
| [template/acmart/samples/acmmanuscript.pdf](template/acmart/samples/acmmanuscript.pdf) | ACM標準の投稿用1段組サンプル |
| [template/acmart/samples/sigconf.pdf](template/acmart/samples/sigconf.pdf) | ACM標準の出版用2段組サンプル |
| [sources.json](sources.json) | 出典URL・取得日・SHA-256・ZIP展開ファイル一覧 |

ZIPの展開内容は未改変。クラスは`acmart.ins`、サンプルは`samples/samples.ins`から生成する配布方式。
同梱サンプルが示す投稿時の設定は`\documentclass[manuscript,screen,review]{acmart}`であり、
これはACM標準の説明で、ICCDEによるLaTeX受入可否や匿名化の指定を確定するものではない。
本作業稿では`review`を外し、赤い査読用行番号を表示しない設定にしている。

ACM本体のテンプレート・著者案内ページは今回の取得環境ではHTTP 403だったため、
LaTeXはCTANの安定配布版を取得した。会議が直接配布するWord原本を優先資料とする。

## 出版・費用

主催者は、採択論文をACMのConference Proceedings Seriesで出版し、ACM Digital Libraryに収録すると案内している。
Ei Compendex・Scopus、CPCIへの審査申請についても記載があるが、これは主催者の案内であり、個々の論文の索引登録を確認したものではない。

[Registration](https://www.iccde.org/registration.html)では、Full paper登録費は学生・委員450 USD、一般480 USD。
採択論文ごとに少なくとも著者1名の登録が必要。旅費と **ACMのAPCは登録費に含まれない**。
ACM Open参加機関や免除条件でAPCの要否が変わる。著者所属の対象資格・実際の請求額は未確認。
会議が示す参照先は [ACM ICPS author guidance](https://www.acm.org/publications/icps/author-guidance)。
カメラレディ締切、発表時間、オンライン発表可否、欠席時の出版扱いは、確認した公開ページでは確定できていない。

## 研究内容・実験の継承

- 移行元の [TAIMMA2027](../TAIMMA2027/README.md) は履歴として保管し、以降の執筆はこのフォルダで行う。
- 通常Apriori-Windowを提案全体に含め、Apriori枝刈り・ストライド調整から有向集合ペアへ拡張する論調を維持する。
- EX-3・EX-4は完了。[結果の解釈](doc/ex34_results.md)、[全測定](../../experiments/reports/taimma-20261129-ex34-v1/summary.md)、[監査](../../experiments/reports/taimma-20261129-ex34-v1/audit.json)を利用する。
- EX-1は49,318条件で不一致0。EX-2は21条件・315試行がすべて成功し，40群で完全出力が一致した。
  [確定条件](doc/ex12_protocol.md)，[結果の解釈](doc/ex12_results.md)，
  [全測定](../../experiments/reports/iccde-20261130-ex2-v1/summary.md)を参照。
- 投稿先変更後も凍結済みのrun ID、入力、バイナリ、計測条件を保持する。名前に`taimma`が残っていても、測定の対象は同じアルゴリズムである。

日英の実験章・結論・付録への反映は完了した。
EX-5は80試行・16群一致で完了し、12事例を独立に照合した。
[EX-5結果](doc/ex5_results.md)と[プロトコル](doc/ex5_protocol.md)を参照。
POERMHは49,318条件で候補欠落0、局所化98,636比較で不一致0。
採用v2の150試行も25群で一致した。[比較結果](doc/poermh_results.md)と
[原実装の仕様照合](research/poermh_audit.md)を参照。
本文には定義・証明・通常アルゴリズム・主要4表・2図を残し、詳細な感度図や全設定は保存稿・再現資料へ移した。

本文・編集可能な数式・Word表・図・参考文献を変換し、会議配布テンプレートのスタイルを適用した。
スタイル定義とページ寸法・余白の一致を検査し、LibreOffice出力の全ページを確認した。
Microsoft Wordでは原稿・公式テンプレートを開けたことを自動操作で確認できず、表示確認済みとは扱わない。
最小DOCXの試験は開けたため、原稿の破損やWord全体の不調とは断定していない。
修正の正本は引き続き日英TeXとし、変換スクリプトから英語Wordを再生成する。
