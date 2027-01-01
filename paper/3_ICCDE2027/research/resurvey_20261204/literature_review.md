# 時間差イベントパターンと局所期間の再調査

調査日：2026-12-04。対象は**前件だけを観測窓に要求する現行の Lagged Apriori-Window**。
この調査は原稿改訂の判断資料であり、原稿・実験条件・既存の測定結果は変更していない。

## 1. 結論

**「時間差イベントパターンと期間を出す既存手法は CP-growth だけ」という説明は採用できない。**
今回、新たに本文まで確認した重要な研究は次の二つである。

- **G-LSP（Jin et al., 2003）**：ある部分系列で「A が起これば T 時間内に B が起こる」という規則と、その部分系列を求める。期間を伴う時間的規則という発想そのものの明確な先行研究。
- **SSPMTW / TW-Apriori（Zhou et al., 2021）**：状態アイテム集合の系列と、その系列が頻出する複数の時間窓を求める。頻出集合の局所窓を先に求め、窓の共通部分を用いて探索する点も近い。

加えて、CP-growth の前段階に当たる **inter-transaction recurring patterns（2016）**、
**asynchronous periodic patterns（2003）**、局所的な時間規則の分布を扱う **Distribution Discovery（2002）** がある。
GLFMiner の本文も新たに取得し、「区間を出力する」ことと「時間差を扱う」ことを区別して確認した。

したがって、関連研究では「期間出力の有無」だけで線引きせず、
**パターンの表現、出現の計数、期間の成立条件、期間の列挙範囲**を比較する。
定義の差は直ちに優劣を意味しない。計算性能の優越も、現時点では外部手法との公平な測定で確認したものではない。

## 2. 調査範囲・証拠

### 検索と選別

5 系統を対象とした。

1. local sequential patterns / local temporal rules
2. inter-transaction recurring patterns / asynchronous periodic patterns
3. locally frequent / locally periodic itemsets
4. episodes / head support / precise-positioning rules
5. periodic sequential rules / pattern-dependent segmentation / recent extensions

OpenAlex の通常検索・タイトル検索、6 起点の被引用検索と参考文献追跡、Crossref、出版社、著者公開稿を利用した。
起点は CP-growth、LPPM、GLFMiner、EMMA、episode mining survey、検索中に見つかった G-LSP。
検索・引用メタデータは OpenAlex ID で重複除去すると **635 件**だった。
これは無関係な検索ヒット・別版を含む取得件数であり、635 論文を精読した意味ではない。
タイトルと要旨で関連候補を選別し、以下の **30 文献**を比較対象として整理した。同一系譜の会議版・拡張版も含む。
取得候補は `screened_candidates.tsv`、採録文献の出典・確認水準は `sources.json`、書誌は `refs.bib` に保存する。

全文確認には、問題定義・アルゴリズム・出力例などの関連箇所の確認を含む。全ページを精読したという意味ではない。
本文未取得の論文について、要旨に記載がない機能を「不可能」とは判断しない。

### 限界

- OpenAlex の EMMA 被引用検索は先頭 100 件まで。索引の網羅性、引用リンクの欠落、同名・別版の重複がある。
- Bing は検索語と無関係な結果、Google はリダイレクト画面を返したため、調査の根拠に使っていない。Semantic Scholar はレート制限。Crossref の一部 429 は出版社・一次 PDF・既存検証書誌で補った。
- Springer の一部 PDF リンクは要旨ページへリダイレクトした。HTTP 200 を全文取得とはみなしていない。
- ICCDE の会議名を含む検索では本課題に直結する論文を確認できなかった。投稿先の引用を形式的に増やしていない。「ICCDE に関連論文が存在しない」という結論ではない。
- 2024–2026 年の文献も含めたが、今回の重要な先行研究は 2002–2003 年にも存在する。新しさだけで選別しない。
- この調査で現行仕様全体と一致する先行手法を確認したわけではない。ただし、その不存在や世界初を証明したわけでもない。

## 3. 局所的な系列規則と成立期間

### 01. Jin, Lu, Shi (2003) — G-LSP

**Discovery of Generalized Local Sequential Patterns**, Journal of Software 14(5), 970–975。
[出版社 PDF](https://www.jos.org.cn/1000-9825/14/970.pdf)。`jin2003glsp`。
**確認：本文 §1–2、pp.971–974。今回の最重要追加。**

- 出力は `A(T)→B(S[sp,ep])`。A と B は同時アイテム集合ではなく、記号列中の連続部分系列。長さ 1 なら単一イベント間の関係になる。
- 局所支持度 `Lf/|s|` と局所 confidence の閾値で、規則とその成立部分系列を求める。固定長の全スライディング窓を出力する定義ではない。
- LP-tree（suffix tree に出現位置の leaf chain を付けたもの）で局所出現を数え、後件側の局所頻出候補から前方を探索する。
- **計数上の留保**：§1 の `Lf(A(T)→B,s)` は「対応する A が存在する B の位置 `pb`」を集合で数える。一方、§2.3 の計算式は各 B の前方領域での A の出現数の和になっており、複数対応時の扱いに読み合わせ上の不整合がある。これを現行法の「前件時刻ごとに一度」と同一視しない。数値比較の参照実装を作る前に解消が必要。
- **影響**：「ラグを許す規則と局所期間を同時に発見すること」自体の新規性は主張できない。今回との差は同時集合、計数方向、独立したラグ範囲と密度窓、全密集開始点区間の出力で説明する。

### 02. Jin, Lu, Shi (2002) — Distribution Discovery

**Distribution Discovery: Local Analysis of Temporal Rules**, PAKDD, 469–480。
[DOI](https://doi.org/10.1007/3-540-47887-6_47)。`jin2002distribution`。
**確認：出版社要旨、書誌、G-LSP の引用関係。本文未取得。**

- 時間規則が成立する部分系列・期間の分布を扱う。4 種類の online dividing strategy と rule-set の incremental measurement を提案する。
- G-LSP と同じ研究系譜。規則と時間的局所性を結び付ける研究の見落としを防ぐため重要。
- 区間の最適性・出現の重複計数・現行定義への還元可能性は本文確認が必要。

### 03. Jin, Wang, Lu, Shi (2002) — local sequential patterns

**Indexing and Mining of the Local Patterns in Sequence Database**, IDEAL, 68–73。
[DOI](https://doi.org/10.1007/3-540-45675-9_12)。`jin2002indexing`。
**確認：出版社要旨・書誌、G-LSP §1。本文未取得。**

- パターンと temporal features の二次元探索を掲げ、suffix-tree 型の索引で局所的な系列パターンを探索する。
- 2003 年版の前段階。独立した三つの方式として過大に数えず、この系譜の代表は G-LSP とする。

### 04. Zhou et al. (2021) — SSPMTW / TW-Apriori

**Status Set Sequential Pattern Mining Considering Time Windows and Periodic Analysis of Patterns**, Entropy 23(6), 738。
[DOI](https://doi.org/10.3390/e23060738)。[一次全文 XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8230706/fullTextXML)。`zhou2021sspmtw`。
**確認：本文 §2.1、§3.1–3.3、Table 5。今回の最重要追加。**

- 出力は状態集合の順序パターンと、それが頻出する時間窓集合。Table 5 は集合→集合のパターン、TW、support、confidence、coverage を実際に示す。
- Definition 9 は前件・後件とも局所頻出であること、局所 support/confidence、最小窓長を要求し、`X∩Y=∅` とする。現行法は後件単独の密集性を要求せず、左右の共有アイテムも許す。
- §3.1 は `minwin` ごとに系列を区切り、隣接窓を結合する。取得窓はその分割単位に依存する。今回の全整数開始点の固定幅窓と、それらの極大連続区間とは異なる。
- Table 1・問題定義には今回の独立した `[gmin,gmax]` に相当する指定は見当たらない。出現数の全組合せ／重複除去の詳細は、本文だけで今回と同一とは確定しない。
- **高速化の先行性**：§3.2.1 は先に局所頻出集合を求め、その窓の交差で候補の評価を制限する。この一般的な発想を新規とは書かない。現行法の前件基準・役割を保った部分パターンの包含関係・ストライド式を具体的に区別する。

## 4. 時間をまたぐ反復パターン・周期的エピソード

### 05. Suwanwiwat, Kamonsantiroj, Pipanmaekaporn (2016)

**Mining inter-transaction recurring patterns in time series**, ICKEA, 23–28。
[DOI](https://doi.org/10.1109/ICKEA.2016.7802986)。`suwanwiwat2016recurring`。
**確認：索引要旨・書誌、CP-growth 本文 §2 の説明。原論文本文未取得。**

- transaction 間へ変換して、複数時刻にまたがる recurring patterns とその時間的反復を扱う。
- CP-growth の参考文献 [30]。同じ著者を一部含む前段階の研究であり、CP-growth と無関係な独立候補として水増ししない。
- 原論文の計数・区間端点は未確定。最初の実装比較候補は定義を確認できた 2019 年版。

### 06. Lorpunmanee, Kamonsantiroj (2019) — CP-growth

**Efficient Mining Recurring Patterns of Inter-Transaction in Time Series**, JACIII 23(3), 402–413。
[DOI](https://doi.org/10.20965/jaciii.2019.p0402)。`lorpunmanee2019cpgrowth`。
**確認：本文 Definitions 6–11、§4.1–4.2。既知候補を再確認。**

- 相対時刻付きアイテム、例えば `{A(0),C(0),B(2)}` と、反復期間・期間内支持度等を出力する。
- 連続する出現間隔が `per` 以下の群を作り、群の出現数 `minPS`、採択群数 `minRec` を判定する。
- **一定間隔の周期だけを要求する方法ではない**。また `minRec=1` を許せば一度だけの局所的反復も対象になり得る。
- 固定した相対時刻を持つパターンと、範囲内の後件を存在判定して前件を一度だけ数える本研究とは異なる。複数オフセットの結果を統合するなどの改造可能性は否定しない。
- 区間は出現間隔で区切る反復期間であり、すべての固定幅窓に対する局所計数の閾値超過集合とは異なる。

### 07. Yang, Wang, Yu (2003) — asynchronous periodic patterns

**Mining asynchronous periodic patterns in time series data**, TKDE 15(3), 613–628。
[DOI](https://doi.org/10.1109/TKDE.2003.1198394)。[著者公開稿](https://web.cs.ucla.edu/~weiwang/paper/TKDE03.ps)。`yang2003asynchronous`。
**確認：著者稿、モデル定義・segment と longest valid subsequence の説明。**

- ワイルドカードを含む記号列の周期的反復を探索し、連続反復を妨げる disturbance と位相ずれを許す。
- `min_rep` 回以上の連続反復 segment と、segment 間の `max_dis` 制約に基づく最長の有効部分系列を求める。
- 時間パターンと成立範囲を併せて扱う先行研究。任意のラグ範囲に対する前件 head count や、全密集窓の出力とは異なる。

### 08. Li, Deogun (2005) — partial periodic sequential rules

**Discovering Partial Periodic Sequential Association Rules with Time Lag in Multiple Sequences for Prediction**, ISMIS, 332–341。
[DOI](https://doi.org/10.1007/11425274_35)。`li2005partialrules`。
**確認：出版社要旨・書誌。本文未取得。**

- 前件・後件を分け、その間に time lag を許す partial periodic association rules。episode 内のイベント順序は固定しない。
- event-based / window-based linked list による二つのアルゴリズムを提案。
- 「順序関係＋ラグ＋周期的局所性」に近い追加候補。ただし要旨から、全密集期間の列挙や区間出力の正確な形式は確定できない。区間ありと断定した比較表には入れない。

### 09. Soulas, Lenca (2015) — periodic episodes

**Periodic Episode Discovery Over Event Streams**, EPIA, 547–559。
[DOI](https://doi.org/10.1007/978-3-319-23485-4_54)。`soulas2015periodicepisodes`。
**確認：出版社要旨・Crossref。HAL リンクでは本文取得できず。**

- event stream 中の頻出・周期的 episode を求め、振る舞いの変化を update procedure で扱う。
- 更新に対応することだけでは、成立したすべての局所区間を出力する証拠にはならない。局所密集区間の比較には追加確認が必要。

### 10. Krzywicki, Mahidadia, Bain (2022)

**Discovering Periodicity in Locally Repeating Patterns**, DSAA。
[DOI](https://doi.org/10.1109/DSAA54385.2022.10032435)。`krzywicki2022localperiodicity`。
**確認：書誌・索引要旨。本文未取得。**

- 周期をユーザーが事前指定せず、局所的に反復するパターンの期間と周期／出現頻度を求める、と要旨で明示する。
- 期間出力研究の重要な追加候補。ただし pattern 内の順序・同時集合、出現の許容誤差、列挙完全性は本文確認前に分類を確定しない。
- 当リポジトリの DSAA 原稿とは別の、2022 年の既存研究。

### 11. Gu, Dong (2009) — LFPMiner

**Efficient mining of local frequent periodic patterns in time series database**, ICMLC。
[DOI](https://doi.org/10.1109/ICMLC.2009.5212535)。`gu2009lfpminer`。
**確認：索引要旨・Crossref。**

- character locality に基づく可変長 segment で局所的な partial periodic patterns を求める。
- 「局所」「可変長区間」の近さはあるが、現行の時間差集合パターンとの同等性は確認できない。

### 12. Galbrun et al. (2018) — MDL periodic patterns

**Mining Periodic Patterns with a MDL Criterion**。
[確認した著者稿](https://arxiv.org/abs/1807.01706)。`galbrun2018mdl`。
**確認：arXiv 本文の目的・パターン表現。書誌は取得したプレプリント版を明記。**

- event log の周期的な反復を、開始時刻・反復・時間ずれ等を持つパターンで符号化する。
- 目的は MDL による圧縮・代表集合の選択。局所回数条件を満たす全パターン・全開始点成分の列挙ではない。

## 5. 同時共起パターンと局所期間

### 13. Yin et al. (2014) — GLFMiner

**Association Rule Mining Considering Local Frequent Patterns with Temporal Intervals**, Applied Mathematics & Information Sciences 8(4), 1879–1890。
[DOI](https://doi.org/10.12785/amis/080446)。[出版社 PDF](https://www.naturalspublishing.com/files/published/4d87259l6x9wvn.pdf)。`local2014`。
**確認：本文 §2.1、Definitions 1–10、§3.2。今回、要旨止まりだった状態を解消。**

- 出力は同じ transaction 内で共存する itemset と `TidSegmentSet`。矢印は通常の association rule で、時間順序を表す矢印ではない。
- TID の区間内相対支持度、`MinLen`、連続 TidSegment の結合に基づき局所期間を作る。時間単位も実時刻ではなく transaction の順序。
- Definition 9–10 は区間の交差と bitmap の AND を利用する。時間区間による候補制限にも先行性がある。
- 本研究の G と W を独立に指定する時間差探索、前件のみの窓計数、全密集開始点成分とは異なる。

### 14. Mahanta et al. (2005) — local / periodic frequent sets

**Finding Locally and Periodically Frequent Sets and Periodic Association Rules**。
[DOI](https://doi.org/10.1007/11590316_91)。`mahanta2005local`。
**確認：既存調査の出版社要旨・書誌、関連研究資料。本文未取得。**

- 局所・周期的に頻出する同時集合と規則を扱う系譜。以前の調査での gap/期間条件の記述を、原文確認済みの事実として格上げしない。
- 局所期間が付くことの先行研究として重要。時間差集合パターンへの直接の適用は別途必要。

### 15. Kiran et al. (2015) — RP-growth

**Discovering Recurring Patterns in Time Series**, EDBT。
[DOI](https://doi.org/10.5441/002/edbt.2015.10)。`kiran2015recurring`。
**確認：本文、既存取得 PDF。**

- 同時集合の出現列を、最大出現間隔・部分支持度・反復回数で評価し、反復する期間を求める。
- CP-growth の基礎となる recurring patterns の定義。周期の厳密な等間隔性を仮定する、と誤って説明しない。
- 時間をまたぐ itemset の関係は native の探索対象ではない。

### 16. Fournier-Viger et al. (2021) — LPPM / LPP-Growth

**Mining local periodic patterns in a discrete sequence**, Information Sciences。
[DOI](https://doi.org/10.1016/j.ins.2020.09.044)。`fournier2021lppm`。
**確認：本文 §3、Definition 10、手法。巻の年は 2021、online は 2020。**

- 同時集合ごとに局所的な周期性が続く時間区間を出力する。最大周期、spillover の蓄積、最小継続時間を用いる。
- 今回の window count と判定原理が異なる。通常 Apriori-Window の位置付けには重要だが、そのまま時間差版の近接比較手法とはしない。

## 6. 時間差パターンの出現計数に近い手法

### 17. Mannila, Toivonen, Verkamo (1997)

**Discovery of Frequent Episodes in Event Sequences**, Data Mining and Knowledge Discovery。
[DOI](https://doi.org/10.1023/A:1009748302351)。`mannila1997episodes`。
**確認：出版社要旨、episode survey。**

- 時間順序・部分順序を持つ episode の基礎研究。episode の一出現を含む窓や minimal occurrence と、複数出現が集中する期間を区別する。
- 「窓」を使うことだけで、今回と同じ局所密度評価とは言えない。

### 18. Huang, Chang (2008) — EMMA / MINEPI+

**Efficient mining of frequent episodes from complex sequences**, Information Systems。
[DOI](https://doi.org/10.1016/j.is.2007.07.003)。`huang2008emma`。
**確認：本文 Definition 3.4、Lemma 4.1、EX-1 の取得実装監査。**

- 同時刻の複数アイテムを許す complex sequence 上の episode。異なる出現開始点を数える head frequency が近い。
- 成分 itemset の頻出性にも依存する。最大出現時間幅の制約は、今回の密度窓とは別の役割。
- native のパターン・頻度出力を、全密集開始点区間の出力と同一視しない。

### 19. Fournier-Viger et al. (2021) — POERM

**Mining Partially-Ordered Episode Rules in an Event Sequence**, ACIIDS。
[DOI](https://doi.org/10.1007/978-3-030-73280-6_1)。`fournier2021poerm`。
**確認：本文、EX-1 の取得実装監査。**

- 集合間の順序規則と非重複頻度・confidence。各側の要素は許容時間内で任意順序に出現できる。
- 同時集合への制約化は比較用の対応付けになり得るが、非重複計数は今回の共有後件を許す head count と異なる。

### 20. Chen et al. (2021) — POERMH

**Mining Partially-Ordered Episode Rules with the Head Support**, DEXA。
[DOI](https://doi.org/10.1007/978-3-030-86534-4_26)。`chen2021poermh`。
**確認：本文、SPMF 実装、既存 `poermh_audit.md`。**

- head support により条件を満たす前件側の始点を数える。現行計数に非常に近い先行研究。
- 問題は全体での頻度・confidence に基づく規則抽出であり、native の出力は今回の全密集開始点区間ではない。
- **局所計数器を追加する改造は十分考えられる**。区間なしを理由に「再現不能」と主張しない。

### 21. Tung et al. (2003) — FITI

**Efficient mining of intertransaction association rules**, TKDE。
[DOI](https://doi.org/10.1109/TKDE.2003.1161581)。`tung2003fiti`。
**確認：取得本文・EX-1 の定義監査。**

- 相対位置付き itemset による intertransaction rules。まず transaction 内の頻出集合を求め、その後に時刻をまたぐ探索を行う。
- 二段階の候補生成自体は先行する。全体頻度と固定相対位置による出現を、範囲ラグと局所 head count に対応させるには追加処理が必要。

### 22. Ao et al. (2018) — precise-positioning episode rules

**Mining Precise-Positioning Episode Rules from Event Sequences**, TKDE。
[DOI](https://doi.org/10.1109/TKDE.2017.2773493)。`ao2018precise`。
**確認：書誌・要旨、取得 MIPER 実装の EX-1 監査。原論文全体の定義確認とは区別。**

- 固定間隔を持つ episode から、後続時刻まで指定する規則を求める。
- 今回の範囲ラグ・各側の同時集合とは表現が異なる。取得コードでの制約を、研究一般の表現能力の限界と混同しない。

## 7. 2024–2026 年の追跡

### 23. Targeted Mining of Local Periodic Patterns (2024)

[DOI](https://doi.org/10.1145/3688574.3688593)。`target2024lpp`。
**確認：書誌・要旨、既存調査。**
関心を指定して local periodic itemsets を探索する系譜。期間を扱うが、二時点の同時集合間の時間差パターンとは区別する。

### 24. Targeted Mining Precise-Positioning Episode Rules (2024) — TaMIPER

[DOI](https://doi.org/10.1109/TETCI.2024.3424492)。[著者稿](https://arxiv.org/abs/2406.05070)。`tamiper2024`。
**確認：著者稿の問題定義・出力、書誌。**
ユーザー指定の query episode を含む precise-positioning rules を探索する。固定間隔・対象指定の効率化が中心で、局所密集開始点区間の列挙ではない。

### 25. Milenković, Delibašić (2025) — PISRuleGrowth

**PISRuleGrowth: mining periodic intra-sequential rules common to multiple sequences**, Knowledge and Information Systems。
[DOI](https://doi.org/10.1007/s10115-025-02401-w)。`milenkovic2025pisrulegrowth`。
**確認：出版社要旨・書誌。本文定義は未確認。**
複数系列に共通する周期的 intra-sequential rules を求める。複数顧客の共通周期と、1 系列の全局所密集区間は目的が異なる。要旨から区間出力の有無は断定しない。

### 26. Nguyen (2024) — nMITP-Miner

[DOI](https://doi.org/10.1007/978-3-031-70816-9_27)。`nguyen2024nmitp`。
**確認：出版社要旨・書誌。**
極大な intertransaction patterns の探索を効率化する。全パターンと期間を求める現行法との出力条件が異なる。

### 27. An Efficient Approach for Maintaining and Mining Frequent Episodes (2024)

[DOI](https://doi.org/10.1109/ICAIIC60209.2024.10463199)。`episodes2024maintain`。
**確認：書誌・要旨、既存調査。**
episode の更新・維持の系譜。stream の現在窓で結果を維持することを、過去を含む全密集期間の列挙と混同しない。

### 28. Nguyen (2026) — top-rank-k intertransaction patterns

**Mining Top-Rank-K Frequent Inter-Transaction Patterns**。
[DOI](https://doi.org/10.1007/978-3-032-09318-9_27)。`nguyen2026toprank`。
**確認：出版社要旨・書誌、既存調査。**
tidset/diffset による top-rank-k 探索。出現リストや相対時刻表現の効率化にも関連研究があることを示す。局所期間の有無は要旨だけで断定しない。

### 29. Nguyen (2026) — closed top-rank-k intertransaction patterns

**Efficient Algorithms for Mining Top-Rank-k Frequent Closed Inter-transaction Patterns**。
[DOI](https://doi.org/10.1007/978-3-032-09318-9_26)。`nguyen2026toprankclosed`。
**確認：出版社要旨・書誌、既存調査。**
上記と同じ近年の系譜で、閉性を追加する。すべての局所頻出パターンの列挙とは出力が異なる。代表的な一件を引用すればよく、本文で両方を増やす必要はない。

### 30. Ouarem et al. (2024) — episode mining survey

**A survey of episode mining**, WIREs Data Mining and Knowledge Discovery。
[DOI](https://doi.org/10.1002/widm.1524)。`ouarem2024survey`。
**確認：本文。巻の年 2024、online 2023。**
episode の表現・出現計数・探索方法を整理するための起点。surveyor が区間出力を主目的に整理していないことを、当該研究がない証拠には使わない。

## 8. 比較の要約

「区間あり」は何らかの時間範囲の出力を確認した意味であり、本研究と同じ密集区間を意味しない。

| 系譜 | 時間をまたぐパターン | 期間の出力・扱い | 本研究と比較する主要点 |
|---|---|---|---|
| G-LSP / Distribution Discovery | あり | 成立部分系列／規則の分布 | 局所支持度・confidence、連続記号列、計数の読み合わせ |
| SSPMTW | 状態集合の系列 | 頻出時間窓の集合、本文・表で確認 | 分割・結合窓、両側頻出性、support/confidence |
| recurring intertransaction / CP-growth | 相対時刻付き集合 | 反復期間と期間内の回数 | 出現間隔による区切り、固定オフセット |
| asynchronous periodic patterns | ワイルドカード付き記号列 | 最長の有効部分系列 | 周期反復数・disturbance、全区間列挙ではない |
| locally repeating patterns (DSAA 2022) | 詳細未確認 | 要旨で期間＋周期を明示 | 本文精査待ち |
| partial periodic rules / periodic episodes | あり | 周期・更新を扱う。期間一覧の形式は未確認 | 時間差と周期の両立、原文確認待ち |
| GLFMiner / LPFIM | 同時集合 | 局所頻出期間 | 相対支持度、期間結合／局所条件 |
| RP-growth / LPPM | 同時集合 | 反復／局所周期区間 | 出現間隔・spillover・継続時間 |
| EMMA / POERMH | あり | native は episode／rule と頻度等 | head count、局所計数を追加できる可能性 |
| POERM | あり | native は rule と非重複頻度等 | 非重複出現の計数 |
| FITI / MIPER / TaMIPER | あり | 相対位置付きパターン／予測規則 | 固定時間差、全体頻度／対象指定 |
| PISRuleGrowth | あり | 複数系列間の周期規則。区間形式未確認 | 複数系列共通性、周期条件 |
| Lagged Apriori-Window | 同時集合間、範囲ラグ | **全密集窓開始点の極大連続区間** | 前件時刻を一度だけ計数、G と W の独立性 |

## 9. 原稿に優先して反映する候補

1. **G-LSP と SSPMTW を近接研究として追加する。** いずれも本文で規則＋時間範囲を確認した。
2. CP-growth は維持する。2016 年版は系譜説明に留め、ページ数が厳しければ代表の 2019 年版だけを引用する。
3. GLFMiner / LPPM は通常 Apriori-Window の位置付けを支える代表として残す。
4. POERMH / EMMA は head count と時間差表現を支える代表として残す。
5. 新たな 30 文献をすべて原稿に引用しない。重要な追加と既存の重複引用の交換で、ユーザー希望の 20 件以下を目指す。

実験への追加は別の判断である。本文比較に必須な研究でも、計数の不明点が残る G-LSP を即座に数値ベースラインにするべきではない。
SSPMTW も範囲ラグ・重複計数・窓集合の評価対応を先に定める必要がある。
既存 EX-1 の高い F1 を弱めるために、比較手法・パラメータ・データを選び直さない。

EX-4 の圧縮と今回の位置付けの提案は [gap_analysis.md](gap_analysis.md) を参照。
