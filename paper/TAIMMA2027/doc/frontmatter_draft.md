# TAIMMA 2027：タイトル・著者・アブスト初稿

作成日：2026-11-28。英語原稿は [`../eng/main.tex`](../eng/main.tex)、
アブスト本文は [`../eng/sec/00_abstract.tex`](../eng/sec/00_abstract.tex)。
対象は現在の範囲ラグ・左辺密集区間枝刈り版であり、固定ラグのタグ変換版ではない。

論調は、Apriori-Windowによる「どのパターンが、いつ密集するかの同時・厳密列挙」を
基盤に据え、それを時間的な関係へ拡張し、密集区間の再利用で探索を強化するものとする。
AROBの「いつ密集するか」、DSAAの「パターンと密集領域を同時に求める」という説明を
参考にしている。元の手法の貢献を引き継ぐことと、今回追加する貢献を区別する。

## タイトル

**Lagged Apriori-Window: Exact Mining of Dense Intervals for Directed Itemset Pairs**

日本語訳：**Lagged Apriori-Window：有向アイテム集合ペアの密集区間の厳密抽出**

手法名を `Lagged Apriori-Window` として、Apriori-Windowのラグ付き拡張であること、
探索対象が有向の集合ペアと密集区間であることを示す。タイトルと手法名は初稿案。

## 著者・所属

ユーザー確認（2026-11-28）：既存原稿から変更なし。
著者順・大学名・都市はAROB/DSAA原稿、メールアドレスはDSAA原稿から引き継いだ。

| 順序 | 著者 | 所属 | メール |
|---|---|---|---|
| 1 | Kanata Takayasu | Keio University, Yokohama, Japan | kanata1222@keio.jp |
| 2 | Taihei Takahashi | Keio University, Yokohama, Japan | taihei-t@keio.jp |
| 3 | Satoshi Suga | Kansai University, Osaka, Japan | stssg526@gmail.com |
| 4 | Satoshi Kurihara | Keio University, Yokohama, Japan | satoshi@keio.jp |

初稿ではKanata Takayasuを責任著者として表示する。部局名・番地を含む所属住所・ORCIDは
既存原稿に記載がないため補っていない。投稿用の完全な機関住所は、所属先の正式表記を
確認した段階で追記する。大学の代表住所を所属キャンパスの住所とみなして記載しない。

## アブストの日本語訳

どのイベントの組合せが局所的に頻出し、その出現がいつ集中するかを特定することは、
時間的な振る舞いの理解に重要である。Apriori-Windowは、スライディングウィンドウ内の
頻度閾値に基づいてアイテム集合とその全ての密集区間を同時に列挙し、支持度の反単調性を
用いて候補とその探索区間を枝刈りすることで、この課題に取り組む。
本研究では、この厳密列挙を同時共起からアイテム集合間の有向関係へ拡張することで、
Apriori-Windowの枠組みを強化する。提案拡張であるLagged Apriori-Windowは、
関係そのものと、その関係が局所的に集中する期間の両方を特定する。
支持度は、指定したラグ範囲内に後件を持つ異なる前件の出現時刻の数とし、
両方の出現が観測窓内にあることを要求する。
手法の中心は、通常のApriori-Windowで得られた密集区間を、拡張された探索を制約するために
再利用する仕組みである。有向パターンの支持度は前件の局所支持度を超えないため、
前件の密集区間を用いて、時刻間の対応を調べる前に取りこぼしなく枝刈りできる。
さらに、小さい有向パターンの密集区間との共通部分によって、候補の評価範囲を絞り込む。
条件を満たす最初の後件に基づく端点走査により、各窓を個別に評価することなく、
密集する窓開始位置の極大な連続範囲を全て復元する。ラグ範囲が0のみの場合は
通常の共起に一致する。小規模系列の網羅的な比較と乱数生成系列の検証により、
直接列挙との一致を確認した。この拡張は、局所的な頻出パターンとその密集区間を
同時かつ厳密に列挙するという原則を維持しながら、Apriori-Windowが発見できる
時間的な関係の範囲を広げる。

## キーワード

分野全体で検索に使われる一般的な用語を採用し、英日原稿で対応させる。

| 英語 | 日本語 |
|---|---|
| Data mining | データマイニング |
| Frequent pattern mining | 頻出パターンマイニング |
| Temporal pattern mining | 時間的パターンマイニング |
| Sliding windows | スライディングウィンドウ |

## 初稿の主張と根拠

- 英文は空白区切りで **230語**。公式テンプレートの150〜250語に収めた。
- 説明の順序は「パターンと密集期間を同時に知る必要性 → Apriori-Windowの厳密列挙と
  枝刈り → その枠組みを強化する今回の拡張」。ラグは拡張した出現条件として簡潔に定義する。
- 二段階探索・支持度・境界判定は [`apriori_window_pair/doc/design.md`](../../../apriori_window_pair/doc/design.md)
  と対応させた。集合ペアの各側は同時共起で、3時点以上の連鎖ではない。
- 最後の検証文は既存の独立総当たり・乱数照合に基づく。
  実装記録は [`apriori_window_pair/doc/impl_log.md`](../../../apriori_window_pair/doc/impl_log.md)。
- 速度改善の数値、実データでの有用性、既存研究に対する優位性は、未実施のため記載していない。
  矢印を因果効果や高い条件付き確率として解釈する主張も置いていない。
- 元のApriori-Windowからの拡張として記述し、既存の枝刈りや開始点単位の計数を
  初めて提案したとは主張しない。近接研究との比較は本文執筆時に現在の定義へ更新する。

## 本文のファイル構成

1. `01_intro.tex`：Apriori-Windowの同時・厳密列挙を基盤に、時間的な関係へ対象を広げる意義と貢献。
2. `02_related_work.tex`：intertransaction mining、episode mining、局所頻度・区間抽出。
3. `03_problem_definition.tex`：0/1バスケット、非空の左右集合、閉ラグ範囲、開始時刻単位の支持度。
4. `04_proposed_method.tex`：通常AWの前処理、左辺・部分パターンの区間交差、最初の終了時刻と端点走査。
5. `05_experiments.tex`：正確性、前処理を含む計算性能、枝刈りの効果、実データの知見。
6. `06_conclusion.tex`：得られた結果と適用範囲。
7. `07_credits.tex`：謝辞・利益相反。記載内容の確認後にDraft表記を置き換える。
8. `08_appendix.tex`：必要な補足証明・実験条件・追加結果。参考文献の前に置く。
9. `09_references.tex`：公式BibTeXスタイルで `research/refs.bib` から文献一覧を生成する。

各ファイルは `eng/sec/` に置き、`main.tex` から順番に読み込む。
現PDFはタイトル・著者・所属・アブスト・キーワード、Introduction、Problem Definition、
Proposed Method、第2・5・6章と付録の見出し、謝辞・利益相反の記載欄、
本文で引用した参考文献6件を含む。
Introductionの日本語訳と根拠は [`introduction_draft.md`](introduction_draft.md) を参照。
問題定義と提案手法の日本語説明・証明・図の根拠は [`formalization.md`](formalization.md) を参照。
Related Work・Experiments・Conclusion・付録、謝辞・利益相反の具体的な記載は今後追加する。
提出用の完成原稿ではない。

参考文献は、IntroductionからApriori-Window、FITI、EMMA、POERMH、
局所頻度区間の研究、CP-growthを引用し、`\nocite{...}` による仮表示を外した。
付録は任意だが、参考文献と利益相反の記載欄は原稿の末尾構成として用意している。
紙面上では本文6章の後の章番号を付けない。

## ビルド確認

2026-11-28に `eng/` で `latexmk main.tex` を実行し、1ページのPDFを生成した。
タイトル・著者・所属・アブストを描画して確認し、文字のはみ出しはない。
LaTeX形式チェックは `main.tex`・アブストともにPASS。
公式テンプレート原本とコピーしたクラス・BibTeXスタイルの一致も確認した。
使用環境ではLNCSとnewtxmathの組合せで数式アクセント `\vec` の警告が1件出るが、
現原稿では使用しておらず、ビルドは正常終了している。

同日のセクション分割後も再ビルドし、アブストと本文6章の読み込みを確認した。
この時点では本文が見出しのみのため2ページで、空の章に伴う `Underfull \vbox` 警告が出た。
`main.tex` と番号付きの全7ファイルは形式チェックPASS。この時点ではアブスト本文228語を維持した。

末尾構成の追加後は、BibTeXから暫定文献6件を生成し、2ページのPDFを再確認した。
共有文献データベースの検索パスを `.latexmkrc` に設定し、DOI中のアンダースコアを
扱えるURL出力を追加した。付録・参考文献の順序、文献番号、未定義引用がないことを確認。
`main.tex` と追加した07〜09の各ファイルも形式チェックPASS。

同日のアブスト改訂では、Apriori-Windowの貢献を基盤にその枠組みを強化する論調へ変更した。
英文は230語。日本語訳・キーワード・Introductionの執筆方針を同期し、PDFの再生成と
本文抽出・表示を確認した。アブストとIntroductionファイルの形式チェックもPASS。

Introduction執筆後は、基盤Apriori-Window論文を含む本文引用6件で再ビルドし、
全4ページのPDFを確認した。未定義の引用・相互参照や文字のはみ出しはない。
本文と日本語訳、引用元・実装との対応は `introduction_draft.md` に記録した。

Problem DefinitionとProposed Methodの追加後は全11ページとなった。
通常版と拡張版の疑似コード各1件、説明図2点、補題・定理・計算量を組み込み、
PDFの再生成、参照の解決、図中の数値と表示を確認した。詳細は `formalization.md` に記録した。
