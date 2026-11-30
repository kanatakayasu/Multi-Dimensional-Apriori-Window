# ICCDE 2027：タイトル・著者・アブスト

更新日：2026-11-30。現在の正本は [英語main.tex](../eng/main.tex) と
[日本語main.tex](../jpn/main.tex)。書式移行は [migration.md](migration.md) を参照。
移行前の記録は [TAIMMAの初稿記録](../../TAIMMA2027/doc/frontmatter_draft.md) に保存されている。
TeXを執筆用の正本とし、最終英語原稿は会議公式Wordテンプレートへ移して仕上げる。

## タイトル

**Lagged Apriori-Window: Exact Mining of Dense Intervals for Directed Itemset Pairs**

日本語：**Lagged Apriori-Window：有向アイテム集合ペアの密集区間の厳密抽出**

タイトル・研究上の位置づけは移行元から維持した。通常Apriori-Windowと有向集合ペア探索を
含む全体を提案とし、既報を引用しながら通常版の貢献と今回追加した部分を説明する。

## 著者・所属

ユーザー確認済みの著者順・大学名・都市・メールをそのまま使い、
[frontmatter/authors.tex](../frontmatter/authors.tex)を日英から共用する。

| 順序 | 著者 | 所属 | メール |
|---|---|---|---|
| 1 | Kanata Takayasu | Keio University, Yokohama, Japan | kanata1222@keio.jp |
| 2 | Taihei Takahashi | Keio University, Yokohama, Japan | taihei-t@keio.jp |
| 3 | Satoshi Suga | Kansai University, Osaka, Japan | stssg526@gmail.com |
| 4 | Satoshi Kurihara | Keio University, Yokohama, Japan | satoshi@keio.jp |

Kanata Takayasuを責任著者として表示する。部局・ORCIDは推測して補わない。
会議の匿名化要否は未確定なので、作業用原稿は著者を表示する。

## アブストと分類

英文は[00_abstract.tex](../eng/sec/00_abstract.tex)、対応する日本語は
[日本語00_abstract.tex](../jpn/sec/00_abstract.tex)。英文247語の内容は変更していない。

1. センサ・システムログでイベントの組合せと集中期間を特定する用途。
2. Apriori-Windowによるパターン・密集区間の同時かつ厳密な列挙。
3. Apriori Interval PruningとScan Stride Skipping。
4. 前件・有向親の密集区間と寄与区間の端点走査による拡張。
5. 正確性検証、主要4合成条件で1.26〜1.52倍、100万時刻で平均14.86秒という実測結果。

数値の根拠は[EX-3・EX-4の結果](ex34_results.md)。通常版のストライドルールを範囲ラグへ
そのまま適用したとは主張しない。外部手法に対する速度優位や実データでの有用性も未評価である。

キーワードはData mining、Frequent pattern mining、Temporal pattern mining、Apriori。
ACMではコンマ区切りの`keywords{...}`をabstract環境の外、`maketitle`の前に置く。
CCSは`Information systems~Data mining`。日英の[共通CCSファイル](../frontmatter/ccs.tex)で定義する。

## 本文と末尾

`main.tex`から番号付き`sec/`を読み込む。
`00_abstract`、`01_intro`、`02_related_work`、`03_problem_definition`、`04_proposed_method`、
`05_experiments`、`06_conclusion`、`07_credits`、`08_references`、`09_appendix`の順。

Introduction、Related Work、Problem Definition、Proposed Method、説明図2点、
疑似コード2件、定義・補題・定理と証明、引用16文献を引き継いだ。
実験章・結論・付録は執筆待ちで、謝辞・開示欄も確認待ちの表示を保持する。
参考文献はACMのBibTeXスタイル、付録は参考文献の後へ変更した。

会議名・日付は[venue.tex](../frontmatter/venue.tex)に集約する。
DOI・ISBN・権利許諾は未割当として扱い、採択・出版済みとは主張しない。

## ビルド

各言語ディレクトリで`latexmk main.tex`を実行する。英語はpdfLaTeX、日本語はXeLaTeX。
PDFはそれぞれ`out/main.pdf`。現在は日英とも12ページで、ページ数による削減は行っていない。
具体的な照合結果は[migration_checks.json](migration_checks.json)に記録する。
