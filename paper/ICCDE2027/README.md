# ICCDE 2027 投稿準備

確認日：2026-11-30。投稿先をTAIMMAから **2027 13th International Conference on Computing and Data Engineering（ICCDE 2027）** に変更するための要件・テンプレート。
対象は [ICCDE公式サイト](https://www.iccde.org/) の会議である。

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
| ページ数 | **最大10ページ、8ページ超**。原文は “should be more than 8 pages”。整数ページで準備するなら9〜10ページがこの記述に合う |
| ページ数に含むもの | 図・表・参考文献をすべて含む |
| ファイル容量 | **4 MB以下** |
| 投稿時の段組 | 会議配布のWordテンプレートは **1段組**。本文にも1段組を保ち、スタイル・余白を変更しないと記載 |
| Word原本の設定 | US Letter（8.5×11インチ）。本文`Para`スタイルはLinux Libertine O、9 pt。これは取得ファイルの設定であり、LaTeXへ手動で転記する独立規定ではない |
| 査読 | “blind peer-reviewing”。single-blind / double-blind の区別は明記されていない |
| 匿名化 | 会議としての要否は未確認。テンプレートの「double-blindなら著者情報を除く」は条件付きの汎用説明 |
| アブストの語数 | 会議ページには指定なし。現在の英文247語を出発点とし、LNCSの150〜250語をICCDEの規定とは扱わない |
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

## 現在の原稿・実験から引き継ぐもの

- 日英原稿は [TAIMMA2027](../TAIMMA2027/README.md) にある。現在のLNCS版は英語13ページ、日本語14ページで、ICCDEへの書式移行前の草稿。
- 通常Apriori-Windowを提案全体に含め、Apriori枝刈り・ストライド調整から有向集合ペアへ拡張する論調を維持する。
- EX-3・EX-4は完了。[結果の解釈](../TAIMMA2027/doc/ex34_results.md)、[全測定](../../experiments/reports/taimma-20261129-ex34-v1/summary.md)、[監査](../../experiments/reports/taimma-20261129-ex34-v1/audit.json)を利用する。
- 投稿先変更後も凍結済みのrun ID、入力、バイナリ、計測条件を保持する。名前に`taimma`が残っていても、測定の対象は同じアルゴリズムである。

次の原稿編集では、ACMのタイトル・所属・CCS分類・参考文献形式へ移し、実験結果を本文へ入れたうえでページ数を再測定する。
LNCS版とACM版のページ数は直接換算できない。現在の草稿には実験章・結論の本文がまだないため、
9〜10ページに向けて関連研究・証明・疑似コードの説明量も整理する必要がある。
