# ICCDE 2027 投稿準備

確認日：2026-11-30。投稿先をTAIMMAから **2027 13th International Conference on Computing and Data Engineering（ICCDE 2027）** に変更するための要件・テンプレート。
対象は [ICCDE公式サイト](https://www.iccde.org/) の会議である。
**投稿区分はFull Paper（論文集掲載を目指す）に決定。ユーザー確認：2026-11-30。**

**最新の改訂（2026-12-05）：3配置へ統一した英語TeXをWordへ同期した。**

- [更新したWord原稿](submission/iccde2027_full_paper.docx)と[LibreOffice確認PDF](submission/iccde2027_full_paper.pdf)。
  EX-1〜3の本文・図・数値、要旨・結論を反映した。[同期・確認記録](doc/word_build.md)を参照。
- 公式スタイルと余白を維持。LibreOffice確認PDFは11ページ。
  その後、ユーザーのWord出力 [Lagged Apriori.pdf](<submission/Lagged Apriori.pdf>) を全ページ確認し、
  10ページ・約1.10 MBで3配置の最新版を反映済みと確認した。[検証](doc/user_word_pdf_20261205_checks.json)を参照。
  ユーザー保存のDOCX・PDFはこちらでは変更していない。

直前の改訂（2026-12-05）：EX-1・EX-2・EX-3を3配置へ統一し、日本語の確認後に英語TeXへ反映した。

- 掲載する配置は「局所集中・短期反復・集中期間の不一致」。全域頻出の元データは保持する。
  EX-1は15入力、EX-2は12条件・240試行、EX-3は15条件・300試行を、完了済みの測定から選択した。
- 本文・図・要旨・結論を更新し、日英とも10ページでコンパイル済み。
  [掲載値・図の再現手順](doc/three_profiles_20261205.md)と[検証記録](doc/three_profiles_20261205_checks.json)を参照。
- このTeX改訂時点ではWordを保持した。その後、冒頭の追加指示でWordにも3配置を反映した。

直前の改訂（2026-12-05）：当時の英語TeX原稿を公式テンプレートのWord版へ同期した。

- [Word原稿](submission/iccde2027_full_paper.docx)と[確認PDF](submission/iccde2027_full_paper.pdf)。
  本文・数式・疑似コード・証明・5図・8文献を同期し、詳細を[Word同期記録](doc/word_build.md)へ保存した。
- 日本語・英語TeXと実験データは編集していない。4配置EX-3は400試行と監査を完了したが、
  ユーザーの「まだ作成しないで」により論文への反映を保留中。Wordにも現在の英語稿の2配置EX-3を掲載する。

直前の改訂（2026-12-05）：実験の配置名を日英の本文・図で統一し、英語の実験節見出しを日本語へ同期した。

- 「局所集中・短期反復・集中期間の不一致・全域頻出」は英語で「Localized・Fragmented・Misaligned・Dense」とする。
  EX-1図の別名Short bursts・Globalを解消し、日本語図も本文と同じ日本語名にした。生成条件・数値は変更していない。
- 英語EX-1のPreliminary、EX-2・3の(Synthetic Data)を除き、結論の呼称も比較実験へ同期した。
  [確認記録](doc/profile_names_sync_20261205_checks.json)。Wordは更新せず、実行中のEX-3も継続する。

直前の改訂（2026-12-05）：Algorithm 1を維持し、英語稿を12ページから10ページへ圧縮した。

- ユーザーが採用した案1・3・4・5・6に従い、関連研究、要旨、提案手法の重複説明、実験節、問題定義を日英で短縮した。
  日本語稿は11ページから10ページとなった。
- 二つの疑似コード、2補題・1定理と各証明、定式化、図と大きさ、実験値、書式を維持した。
  EX-1の主張を共通記号列・今回の探索格子に限定し、結論のスケール結果を掲載中の2配置に対応させた。
- 日英コンパイル・数値・保持対象・PDFの確認は[今回の検証記録](doc/bilingual_compression_20261205_checks.json)を参照。
  この原稿圧縮時にはWordと実験を更新せず、4配置EX-3の中断を維持した。その後の再開状況は下記を参照。

直前の同期（2026-12-04）：当時の日本語稿を英語TeXへ反映した。

- EX-1を4配置・ラグ範囲[1,3]の20入力へ統一し、本文・横並びヒートマップ・要旨・結論を更新した。
- 実験章を5.1〜5.3へ整理し、短縮後の説明と図サイズも同期した。
  同期時点のEX-3は日本語稿に掲載されている従来の2配置である。
- 日英をコンパイルし、数式・参照・掲載値とPDFを照合した。
  [今回の日英同期・検証記録](doc/bilingual_sync_20261204_range_only_checks.json)を参照。
  英語12ページ、日本語11ページ。Wordは更新していない。

**EX-3の最新状態：全400試行・監査を完了し、そのうち3配置の300試行を日英TeXへ反映済み。**

- 保存済み130試行から再開し、残り270試行を同じ設定で完了した。出力不一致・カウンタ不整合は0件。
  [最終集計](../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/summary.md)を参照。
  [中断・再開の履歴](doc/ex3_four_profiles_results.md)、run内の`resume.json`と`resume_20261205.log`も保持する。
- 論文の3系列は、局所集中・短期反復も含めて同じ再測定runから選択する。全域頻出の100試行は保存する。

完了した追加実験の設計と今回の掲載範囲：

- 局所集中・短期反復・集中期間の不一致・全域頻出について、系列長1万〜100万の5段階を測定する。
  [実行時の設計](doc/ex3_four_profiles_design.md)に従い、20条件・100入力・400試行を実施した。
- [3配置の掲載設定](../../experiments/configs/iccde2027_ex3_three_profiles_paper.json)で、
  Fig. 4・5、実験章、要旨、結論を更新した。EX-1・EX-2も同じ3配置へ統一済み。Wordは更新していない。

以下は今回の同期以前の改訂履歴。「英語未反映」「同期待ち」は各改訂時点の状況を表す。

直前の改訂では、日本語稿のEX-1をラグ範囲[1,3]の20入力へ絞り、ヒートマップを横並びにした。

- 固定ラグ[1,1]を掲載から外し、F1・Jaccardと補助解析を同じ20入力で再集計した。
  [掲載値と再現手順](doc/ex1_range_only_results.md)、[原稿の検証](doc/ex1_range_only_paper_checks.json)を参照。
- 5.1のEX-1に生成方法を集約し、5.2のEX-2で変更条件、5.3のEX-3で系列長の変更を説明する。
  全40入力の測定記録は保存し、EX-2・EX-3の結果・図は維持した。実験の再実行、英語・Wordの更新は行っていない。

直前のEX-1差し替えでは、全40入力の結果を反映した。

- 局所集中・短期反復・集中期間の不一致・全域頻出の40入力を用いた本文・ヒートマップへ更新した。
  アブスト・結論も整合させ、[反映・検証記録](doc/ex1_four_profiles_paper_checks.json)を保存した。
- EX-1のコスト比較は掲載しない。EX-2・EX-3は維持し、実験は再実行していない。
  今回は日本語のみを更新し、英語TeX・Wordへの反映は次の明示指示まで保留する。

直前の改訂では、日英稿の証明を短縮し、小見出しを段落へ整理した。

- 旧補題4.3の還元等式を定義からの説明として本文へ統合し、独立した証明を2補題・1定理に整理した。
  他の証明も重複を圧縮し、スキップ両分岐・整数性・候補生成・枝刈り・終了性の根拠を保持した。
- 2.2の二つの小見出しとスキップ両分岐の小見出しを通常段落に替えた。
  日本語タイトルの改行は末尾1文字の孤立を防ぐため保持する。本文に不要な強制改行・改ページ指定はなかった。
  最新の確認は[証明短縮・段落整理の記録](doc/bilingual_compaction_20261204_checks.json)を参照。

以下は直前の同期時点と、それ以前の改訂履歴である。

- 3補題と列挙の定理の計4証明、AprioriJoinの生成規則と完全性の補足、整数性の一段を日英に反映した。
- 関連研究の抽出条件に基づく位置づけ、POERMH、EX-1のF1・時間被覆Jaccardとヒートマップを同期した。
  EX-1のコスト比較は日英とも非掲載。EX-2・EX-3は維持し、ラグ段階のみの時間を英語図にも反映した。
- Honda Bridge Projectの謝辞と、実装・合成データ生成プログラムへの生成AI利用を英語へ反映した。
- [最新の日英TeX同期・検証記録](doc/bilingual_sync_20261204_proofs_results_checks.json)を参照。
  Wordは今回更新していない。[Word同期の基準](doc/word_build_checks.json)は別に保持する。
  次の英語・Word更新には、それぞれ明示指示が必要。

追加のEX-1実験として、局所集中・短期反復・集中期間の不一致・全域頻出について、
旧EX-1の条件を保ち配置だけを変更した。`iccde-20261204-ex1-four-profiles-v1`で
40入力・88,000設定と監査が完了し、[結果・ヒートマップ](doc/ex1_four_profiles_results.md)を保存した。
追加のコスト比較は行っていない。その後の指示により、日本語本文の旧4配置をこの結果で置換した。

以下は今回の同期までの改訂履歴。「英語未反映」「設計稿を保持」は各改訂時点の状況を表す。

- 最新指示により、日本語EX-1のコスト比較の段落・表と結論の言及を削除した。
  関連研究も抽出条件と厳密性の比較へ整理した。EX-2・EX-3は維持する。
  測定記録と元の生成表は保存する。[変更・検証記録](doc/ex1_accuracy_only_checks.json)を参照。

- 新run `iccde-20261204-local-interval-cost-v1` は40入力・88,000設定・600計時試行を完了した。
  [結果・診断・再現手順](doc/ex1_interval_results.md)を参照。
  日本語へヒートマップ・考察を追加し、アブストと結論にも反映した。初回掲載のコスト表は現在非掲載。
  Fullは全出力が独立正解と一致した。一方、この小規模・自前実装比較ではFullが最速ではなかった。
  SSPMTWの自己遷移除外、G-LSPへの回数制約追加と確信度無効化の診断も記載した。
  英語・Wordの同期とEX-2・EX-3・EX-4の再実行は行っていない。

- 2.2は既存手法の期間の見つけ方、2.3は抽出条件の違いと本稿の定義に対する厳密性に整理した。
  SSPMTW・G-LSP・CP-growthとの関係を説明し、追加指示で日本語の2.1・2.3にはPOERMHのhead supportとの関係も記した。
  最新の2.3は、SSPMTWの初期分割、G-LSPの可変長期間・支持度・確信度との違いを示し、
  本稿の窓条件を満たす全パターン・全密集区間を列挙する保証を定理に結び付けて説明する。
  この修正は日本語のみで、英語・Wordには未反映。
- 実験章は5.1「実験設定」にEX-1用とEX-2・EX-3用の合成データ生成を分けて集約し、
  EX-2・EX-3の測定条件も同節に記載する。日本語5.2のEX-1には実測結果を掲載し、英語は設計稿を保持する。
  5.3のEX-2・5.4のEX-3は条件と主要結果を簡潔に記載する。
  小規模なEX-1は正解作成と比較手法の探索、大規模なEX-2・EX-3は高速化と計算費用の評価という、
  合成データを使い分ける理由も日英・Wordに明記した。
- 追加指示により、日本語のEX-2・EX-3の時間グラフは通常版前処理を除くラグ段階のみを表示する。
  各試行の全体時間から前処理時間を差し引き、入力ごとの3回平均と5入力間の標本標準偏差を再集計した。
  速度倍率は7.4〜17.6倍、100万時刻のラグ段階は平均4.83〜7.02秒。アブスト・実験章・結論も更新した。
  図のサイズ・文字サイズを維持し、ピークRSSはプロセス全体の指標とする。英語・Wordへの反映は次の同期時に行う。
  [390計時試行との照合記録](doc/lag_stage_timing_20261204_checks.json)を参照。再実験はしていない。
- EX-1の参照計算は中断済み。12入力完了・13入力目途中の記録を保存し、論文には採用しない。
  著者コード・計数規則の確認事項は[新設計](doc/ex1_local_protocol.md)に記す。
  その後の追加指示でEX-1の実行が明示許可され、同じ固定条件を新run
  `iccde-20261204-local-ex1-reference-v2` で40入力・73,920設定を完了した。
  続いてSSPMTW/G-LSPの候補区間生成を自前実装し、同じ40入力・70,400設定を
  `iccde-20261204-local-ex1-reimplementation-v1` で評価・監査を完了した。
  [結果一覧](../../experiments/reports/iccde-20261204-local-ex1-reimplementation-v1/summary.md)に
  計数解釈別のF1を保存した。360件の提案手法の全出力が独立正解と一致し、Pythonテスト464件が通過した。
  [再実装の仕様・仮定](doc/ex1_reimplementation.md)を参照。EX-2・EX-3・EX-4は再実行しない。
- 日英からEX-4本文・Fig. 5を外し、結論に実データでの検証、パラメータ設定支援、ストリーミング拡張を記した。
  既存の測定・図・再現資料は保持する。
- [最新の日英・Word検証記録](doc/word_build_checks.json)と[Word変換手順](doc/word_build.md)を参照。
  今後は再び日本語先行。次の英語・Word更新にはそれぞれ明示指示が必要。
  以下は過去の同期履歴であり、その時点の構成・ページ数を含む。

2026-11-30に、TAIMMAの日英草稿を **ACM投稿用の1段組** へ移行した。
現在の執筆先はこのフォルダの`eng/`と`jpn/`。移行時の詳細稿を保存したうえで、
後続の依頼に従い、EX-5・POERMH比較を追加して9〜10ページ向けの短縮稿を作成した。
**TeXを執筆・管理の正本とし、最終稿は会議公式Wordテンプレートへ移す**方針を確認済み。
このTeXは編集用の近似書式であり、LaTeX版をそのまま提出する前提にはしない。

**2026-12-04に、日本語の累積修正を英語TeXへ同期した。**
今後も日本語版を先に修正し、英語への反映を明示された時点で累積変更を同期する。
**Wordへの反映は最後にまとめて行い、別途指示があるまで保留する。**
この同期時点の記録は[圧縮・構成整理後の日英同期記録](doc/bilingual_sync_20261204_compression_checks.json)を参照。
[同日先行のEX-4・結論同期記録](doc/bilingual_sync_20261204_checks.json)と
[前日の同期・整理記録](doc/bilingual_sync_20261203_checks.json)も保持する。
[編集方針](AGENTS.md)と[用語点検・反映状況](doc/terminology_review_jpn.md)にも記録した。
日英とも、前件のみの窓内計数、窓幅とラグ範囲の独立性、密集区間と被覆区間の区別、
ストライド更新式2本、説明順・用語の整理を反映した。同期時点の関連研究は4小節、本文引用は19件。
Fig. 1の上部表記を削除し、W・θは図説明に記載、評価・再評価は同じ青色とした。
EX-2（4配置のアブレーション）とEX-3（系列長のスケール）を日英に掲載し、アブストに結果を要約した。
実験章の構成はDSAA、4構成のアブレーションはAROBを参考にした。
その後の指示によりEX-4のCASAS評価を実施し、日本語の実験章・アブスト・Fig. 5に反映した。
EX-4も2026-12-04に英語へ同期した。[結果・再現手順](doc/ex4_results.md)と[初回検証記録](doc/ex4_paper_checks.json)を参照。
2026-12-04にEX-4を基準条件・代表例・知見へ簡素化し、計算費用の段落を削除した。
Fig. 5は順方向・逆方向・同時共起の3曲線と順方向の密集区間に整理した。
測定記録は保持し、[簡素化後の検証記録](doc/ex4_simplification_checks.json)を追加した。
同日の同期後、日本語のみ導入の詳細定義を問題定義へ集約し、支持度の例、実験の重複数値、結論を短縮した。
さらにアブスト、アルゴリズム概要、関連研究の位置づけを圧縮し、導入の貢献を文章にまとめた。
結論には高速化の仕組みを戻し、実装上の特殊処理は実装文書へ移した。
疑似コード2本・数式・二つの補題とその証明を維持し、通常版疑似コードの位置固定による空白を解消した。
最新修正では導入を3段落に整理し、各章の予告文を省いた。
独立した4.3をなくし、列挙の正確性・候補生成の完全性を4.2末尾に、計算量の要点を対応する手順の説明に統合した。
これらの累積差分も同日の追加指示に基づいて英語へ反映した。
参考文献を含め日本語10ページ、英語11ページ（英語は同期前の13ページから短縮）。
[定義・実装・原稿の改訂記録](doc/antecedent_window_revision.md)を参照。
[関連研究の構成・出典確認](doc/related_work_expansion_jpn.md)も記録した。

**同日の追加指示で、日本語のみ関連研究を3小節へ再構成した。**
最新の構成は、2.1「全体支持度に基づくパターン抽出」、2.2「局所的なパターンと成立期間の抽出」、
2.3「関連手法に対する本手法の位置づけ」。Aprioriを起点に局所評価の必要性を述べ、
2.2では「局所支持度の直接評価（SSPMTW）」と「出現間隔に基づく方法（CP-growth）」を分ける。
2.3では全整数開始点の厳密列挙をScan Stride Skippingで効率化する点と、出現間隔閾値を介さず
窓幅・回数で局所頻度を直接指定する点を中心に比較する。
高橋らのarXiv論文を引用し、出現間隔の制約とパターン同定・区間再現の関係も記載した。
G-LSPはこの改訂時点で一旦保留したが、最新のEX-1指示により本文へ復帰した。
この段階の日本語本文引用は8件。最新の構成は冒頭の状態欄を参照。英語は4小節・19件の同期稿を保持する。
出典の確認範囲は[再調査](research/resurvey_20261204/literature_review.md)、
改訂の詳細は[関連研究の改訂記録](doc/related_work_expansion_jpn.md)を参照。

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
- 日本語はEX-1〜EX-3・結論を掲載し、5図・2アルゴリズムを含む。EX-1のコスト表は掲載しない。
  正確性は3補題・1定理と各証明で示す。最新状態は[掲載範囲変更の検証](doc/ex1_accuracy_only_checks.json)を参照。
  [EX-1初回反映の検証](doc/ex1_interval_paper_checks.json)は履歴として保持する。
  英語は前回の同期稿を保持する。以下のFig. 2〜4はEX-1追加前の番号で、日本語ではFig. 3〜5となる。
  EX-2の比較構成表は削除して本文で説明する。日英ともFig. 2は本文幅64%、Fig. 3・4は各32%で横並びに配置する。
  2026-12-04に縮小前の80%へ調整し、英語へ同期した。
  棒は青から水色の4色で輪郭線・棒上の速度倍率は表示しない。
  描画枠は四辺表示、背景グリッドと対数軸の補助目盛りは非表示とする。
  EX-2の凡例は枠内左上の2列×2行。EX-3は時間をFig. 3、メモリをFig. 4とし、青・水色の折れ線で示す。
  [日本語改訂時の掲載範囲・ビルド検証](doc/ex23_length_only_checks.json)、[前回の図修正](doc/ex23_figure_revision_checks.json)、
  [当初の実験章・数値照合](doc/ex23_paper_checks.json)、
  [前回の日本語改訂検証](doc/jpn_revision_checks.json)、
  [前回の日英同期記録](doc/bilingual_sync_checks.json)を参照。
- [公式Word稿](submission/iccde2027_full_paper.docx)／[Wordからの確認PDF](submission/iccde2027_full_paper.pdf)：
  2026-12-04の明示指示に基づき、現在の英語TeX全体を公式テンプレートへ同期した。
  確認PDFはLibreOfficeで出力。現在のページ数・検証範囲は[変換・確認記録](doc/word_build.md)を参照。
- [最終内容点検](doc/final_content_review.md)：同期基準時までの定義・枝刈り・実験説明・再現性の修正を日英に反映。
  [投稿条件の再確認](doc/submission_conditions_review.md)：匿名化・提出拡張子・締切時刻の3点は未確定。
  公式出典と未送信の問い合わせ案を記録した。
- 詳細な日英稿は[保存先](archive/expanded-20261130/README.md)を参照。
  `eng/expanded.tex`と`jpn/expanded.tex`で再コンパイルできる。
- 旧定義のEX-1〜5・POERMH結果は保存稿と凍結記録に残す。現行の日英稿では旧性能値や
  旧出力件数を新定義の結果として掲載しない。現行定義のEX-2・EX-3は下記の別runで再実行済み。旧日英の実験章は
  [保存先](archive/both-endpoints-20261201/README.md)に保持した。[EX-1/2の結果](doc/ex12_results.md)，
  [EX-3/4の結果](doc/ex34_results.md)，[ビルド・数値照合](doc/experiment_build_checks.json)を参照。
- 日英とも未定義参照・欠字・はみ出しはない。既存の配置由来のUnderfull通知と，
  書誌データの住所・プレプリント巻号等に関するBibTeX通知は記録に残す。

英語版は`\documentclass[manuscript,screen]{acmart}`を使い、ページ番号を表示する。会議指定にない赤い査読用行番号は表示しない。
日本語版も同じ設定を使い、見出しと定理名を日本語化した。
日本語フォントはmacOSのHiragino Mincho ProN／Hiragino Sans。別OSではフォント指定の変更が必要。
クラス・BibTeXスタイルは`.latexmkrc`が`style/`の固定版を読み込み、参考文献は`research/refs.bib`を共用する。
採用中のSSPMTW・G-LSPを含む本文の7文献は共用書誌で管理する。
`jpn/refs_additions.bib`には未引用の調査用文献を保持し、共用書誌との重複キーはない。
クラスとスタイルの原本は変更していない。詳細は[移行記録](doc/migration.md)。
参考文献の番号はACM標準の著者名アルファベット順で決まり、本文の初出順とは一致しない。
2026-12-03に順序を確認し、標準スタイルを維持した。
菅先生のメールは同日の依頼により`s.suga@kansai-u.ac.jp`へ変更した（日英共通の著者情報）。
今回のWord同期にもこの連絡先を反映した。Wordのタイトル・著者・所属・メール・キーワードはTeXから取得する。

各節は`sec/00_abstract.tex`、`01_intro.tex`〜`06_conclusion.tex`、`07_credits.tex`、
`08_references.tex`、`09_appendix.tex`に分け、`main.tex`から読み込む。
日英とも`05_experiments.tex`を読み込み、EX-1の設計とEX-2・EX-3の結果を掲載する。
`06_conclusion.tex`は提案手法と合成データの結果をまとめ、実データの検証を今後の課題とする。
両言語の`09_appendix.tex`は現在コメントのみで、改訂履歴の付録は表示しない。
定義変更・旧実験の保存先は[改訂記録](doc/antecedent_window_revision.md)で管理する。
ACMに合わせ、アブスト・CCS・キーワードを`\maketitle`の前、参考文献を付録の前へ配置した。
著者・所属・メール、会議情報、CCSは`frontmatter/`で日英共用。匿名化の指定は未確定なので、確認済みの著者情報を表示する。
DOI・ISBN・権利情報は未割当として空欄／`none`にしている。ACM Reference Formatは草稿のメタデータによる自動表示で、採択・出版済みを意味しない。

提案手法は、通常Apriori-WindowとLagged Apriori-Windowのそれぞれを、アルゴリズムの概要、
Apriori Interval Pruning、Scan Stride Skippingの3小節で説明する。
日英とも正確性を4.2末尾の段落に統合し、計算量の要点を候補生成・出現位置列構築の説明に添える。
図1はAROBを参考にした、通常版の密集・非密集時の窓移動を示す。
`jpn/fig/ordinary_stride.pdf`と`eng/fig/ordinary_stride.pdf`に同じ例の日英図を置く。
以前のLagged説明図（旧Fig. 2）は本文から削除し、系列AABA--から前件の位置列(1,2)を得る短い例を文章で残した。
日英の現在の図2〜4は、EX-2・EX-3の測定結果図である。
未使用のLagged説明図と中間スケール図は整理時に削除した。保存稿から参照される旧図は保持する。
現行の日本語Fig. 1の再生成（実験ではない）はリポジトリルートで実行する。
日本語ラベルにはYuGothicを使用する。英語図は次の明示的な同期指示まで再生成しない。

```sh
python3 tools/scripts/gen_figs.py --iccde-ordinary-jpn
```

履歴用の旧Fig. 2まで再生成する旧モードは`--iccde-stride`、英語図の生成モードは`--iccde-ordinary-en`。

旧定義の実験表とEX-4の図は測定報告から再生成できる。現行稿には読み込まない。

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
| アブストの語数 | 会議ページには指定なし。LNCSの150〜250語をICCDEの規定とは扱わない |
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

- [現行定義の実験設計](doc/experiment_design.md)を2026-12-03に4実験構成へ整理した。
  EX-1は正解との完全一致・既存手法の標準出力との構造の違い、EX-2はアブレーション、
  EX-3は系列長のスケール（N=24固定）、EX-4はCASAS実データとした。
  現行のEX-1は[ヒートマップ・コスト設計](doc/ex1_heatmap_cost_design.md)に基づいて完了し、
  [監査済み結果](doc/ex1_interval_results.md)を日本語に掲載した。英語は設計稿を保持する。
  EX-4は`iccde-20261203-ex4-v2`で完了したが、現行稿から削除し、測定記録を保持する。
- EX-2と旧2配置EX-3の測定元は[iccde-20261203-review-ex23-v1](../../experiments/reports/iccde-20261203-review-ex23-v1/summary.md)。
  全980試行のうち、[掲載条件](../../experiments/configs/iccde2027_ex23_paper.json)に一致する26条件・520試行を用いた。
  EX-2は時刻シャッフルを除く4配置×4構成、EX-3は系列長5規模×2配置。
  前処理を含む旧集計のFullのNaive比は7.3〜16.0倍。最新の日本語稿では、ラグ段階のみで7.4〜17.6倍となる。
  過去に測定した時刻シャッフル・N軸・W・閾値・ラグの感度は元の記録に保持し、現行稿には掲載しない。
  以前の2軸設定 `iccde2027_ex23_tn.json` は履歴用に保持する。未使用の中間図は削除した。
  現行のEX-3図は日英それぞれの `fig/ex3_runtime_T.pdf` と `fig/ex3_memory_T.pdf`。
  同じ生成処理を日英で共用し、5入力seedの平均と標本標準偏差を表示する（各seedを3回計時してから集約）。
  旧2配置の再生成：`python3 tools/scripts/gen_figs.py --iccde-ex23-report experiments/reports/iccde-20261203-review-ex23-v1/report.json`
  （リポジトリルートから実行、日本語のみ。新しい4配置EX-3図を上書きするため、旧稿の再現時は別の`--output-dir`を指定する）。
  4配置EX-3の再生成方法は[追加設計](doc/ex3_four_profiles_design.md)を参照。英語の生成には明示的な同期指示が必要。
  上記は旧稿の再現手順。現在の3配置の生成は[最新の再現手順](doc/three_profiles_20261205.md)を使う。
  数値・出典ハッシュは各言語の`fig/ex2_measurement_source.json`と`fig/ex3_measurement_source.json`に保存する。
- EX-4は[iccde-20261203-ex4-v2](../../experiments/reports/iccde-20261203-ex4-v2/summary.md)。
  2住宅×9条件×5回の90試行がすべて完了した。事前選択の12事例の順逆方向も独立計数と照合済み。
  [EX-4の結果](doc/ex4_results.md)は過去に日英へ反映したが、現行稿には掲載しない。保存図の再生成は
  `python3 tools/scripts/gen_figs.py --iccde-ex4-report experiments/reports/iccde-20261203-ex4-v2/report.json`。
  既定は日本語のみ。英語への同期指示時には`--language eng`を追加する。
- 移行元の [TAIMMA2027](../TAIMMA2027/README.md) は履歴として保管し、以降の執筆はこのフォルダで行う。
- 通常Apriori-Windowを提案全体に含め、二つの高速化手法を時間差を伴うイベントパターンへ適用する論調を維持する。
- 以下の測定はすべて、前件・後件を同じ窓に要求した旧定義の記録であり、上記の現行測定と区別する。
- 旧定義のEX-3・EX-4は完了。[結果の解釈](doc/ex34_results.md)、[全測定](../../experiments/reports/taimma-20261129-ex34-v1/summary.md)、[監査](../../experiments/reports/taimma-20261129-ex34-v1/audit.json)を保持する。
- EX-1は49,318条件で不一致0。EX-2は21条件・315試行がすべて成功し，40群で完全出力が一致した。
  [確定条件](doc/ex12_protocol.md)，[結果の解釈](doc/ex12_results.md)，
  [全測定](../../experiments/reports/iccde-20261130-ex2-v1/summary.md)を参照。
- 投稿先変更後も凍結済みのrun ID、入力、バイナリ、計測条件を保持する。名前に`taimma`が残っていても、測定の対象は同じアルゴリズムである。

旧稿への実験章・結論・付録の反映は完了していたが、現在は保存稿に分離した。
EX-5は80試行・16群一致で完了し、12事例を独立に照合した。
[EX-5結果](doc/ex5_results.md)と[プロトコル](doc/ex5_protocol.md)を参照。
POERMHは49,318条件で候補欠落0、局所化98,636比較で不一致0。
採用v2の150試行も25群で一致した。[比較結果](doc/poermh_results.md)と
[原実装の仕様照合](research/poermh_audit.md)を参照。
これらの数値、表、事例を現行定義の結果として転記しない。
旧Word稿とその確認PDFはGit履歴で参照できる。現行Wordには旧定義の実験結果を転記していない。
