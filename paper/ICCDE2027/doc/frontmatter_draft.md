# ICCDE 2027：タイトル・著者・アブスト

初稿記録：2026-11-30（本文概要・語数・ページ数は当時の記録）。
著者メールのみ2026-12-03の依頼に基づき更新した。最新の本文・構成は[README](../README.md)を参照。
現在の正本は [英語main.tex](../eng/main.tex) と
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
| 3 | Satoshi Suga | Kansai University, Osaka, Japan | s.suga@kansai-u.ac.jp |
| 4 | Satoshi Kurihara | Keio University, Yokohama, Japan | satoshi@keio.jp |

Kanata Takayasuを責任著者として表示する。部局・ORCIDは推測して補わない。
会議の匿名化要否は未確定なので、作業用原稿は著者を表示する。

## アブストと分類

英文は[00_abstract.tex](../eng/sec/00_abstract.tex)、対応する日本語は
[日本語00_abstract.tex](../jpn/sec/00_abstract.tex)。現在の英文は298語（空白区切り）。
EX-1〜5とPOERMH比較の完了に合わせて結果部分を更新した。

1. センサ・システムログでイベントの組合せと集中期間を特定する用途。
2. Apriori-Windowによるパターン・密集区間の同時かつ厳密な列挙。
3. Apriori Interval PruningとScan Stride Skipping。
4. 前件・有向親の密集区間と寄与区間の端点走査による拡張。
5. 49,318条件での正確性，5設定で全体照合＋局所化の比較実装に対し3.69〜6.56倍，
   主要4合成配置で区間制限なしの構成に対し1.26〜1.52倍，100万時刻で平均14.86秒という実測結果。

数値の根拠は[EX-1・EX-2の結果](ex12_results.md)と[EX-3・EX-4の結果](ex34_results.md)。
さらに[POERMH適応比較](poermh_results.md)と[CASAS解釈事例](ex5_results.md)を反映した。
通常版のストライドルールを範囲ラグへそのまま適用したとは主張しない。
POERMHの比較は起動・変換・局所化込みの処理全体として解釈し、実データは記述的な事例として扱う。

キーワードはData mining、Frequent pattern mining、Temporal pattern mining、Apriori。
ACMではコンマ区切りの`keywords{...}`をabstract環境の外、`maketitle`の前に置く。
CCSは`Information systems~Data mining`。日英の[共通CCSファイル](../frontmatter/ccs.tex)で定義する。

## 本文と末尾

`main.tex`から番号付き`sec/`を読み込む。
`00_abstract`、`01_intro`、`02_related_work`、`03_problem_definition`、`04_proposed_method`、
`05_experiments`、`06_conclusion`、`07_credits`、`08_references`、`09_appendix`の順。

通常アルゴリズムの説明と定義・補題・定理・証明を残し、EX-1〜5とPOERMHの実測を反映した。
短縮版は疑似コード1件、図2点、表4点、引用17文献。詳細稿は`archive/expanded-20261130/`に保存した。
謝辞・開示の仮表示を削除し、未確認の資金提供や開示内容は記載していない。
参考文献はACMのBibTeXスタイル、付録は参考文献の後へ変更した。

会議名・日付は[venue.tex](../frontmatter/venue.tex)に集約する。
DOI・ISBN・権利許諾は未割当として扱い、採択・出版済みとは主張しない。

## ビルド

各言語ディレクトリで`latexmk main.tex`を実行する。英語はpdfLaTeX、日本語はXeLaTeX。
PDFはそれぞれ`out/main.pdf`。日英の短縮稿はともに10ページ。公式WordもLibreOffice出力で10ページ。
Word変換の記録は[word_build.md](word_build.md)に保持する。
最新の照合結果は[experiment_build_checks.json](experiment_build_checks.json)，
書式移行時の記録は[migration_checks.json](migration_checks.json)に保持する。
