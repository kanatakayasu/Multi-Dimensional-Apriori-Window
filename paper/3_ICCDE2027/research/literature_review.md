# 固定ラグ・2時点集合ペアの関連研究

> **現行仕様の再調査（2026-12-04）**は [resurvey_20261204/literature_review.md](resurvey_20261204/literature_review.md) を参照。
> 本文は固定ラグ初版の歴史的記録。[positioning_range.md](positioning_range.md) も、両端を窓内に要求した旧仕様を含む。
> 前件のみを窓内で計数する現在の定義との比較には、新しい調査を用いる。

調査日：2026-11-28。対象実装：`apriori_window_pair/`。

本レビューの比較対象は固定ラグ初版。同日の後続作業で、共通の範囲内にある後続出現を
開始時刻ごとに1回へ統合する範囲ラグ版を追加した。現在の仕様は
[設計書](../../../apriori_window_pair/doc/design.md)を参照。
文献に対する以下の比較記述は固定ラグ版についての調査記録であり、範囲版の差分評価は別途必要。

## 結論

近い研究は存在する。特にintertransaction pattern mining、fixed-gap episode、Head Support、recurring intertransaction patternsが重要。矢印、時刻タグ付き集合への変換、開始位置ごとの0/1カウント、部分パターンによる枝刈りを、それぞれ新しい概念として主張する根拠はない。

今回の仕様の組合せと全密集区間の計算方法には比較の余地があるが、未踏の問題と確認できたわけではない。既存のApriori-Windowへの還元だけで独立した手法論文の新規性が十分かは未確定。[比較と評価案](gap_analysis.md)を参照。

## 調査の範囲と証拠

- 4分野・29文献を整理。ICDE/TKDE版など同じ研究系譜の重複を含むので、29個の独立手法という意味ではない。
- 初回は9文献で著者公開稿を含む本文の関連箇所を確認し、今回CP-growthを追加して10文献となった。他は要旨・書誌、または明記した後続文献の説明に基づく。全文未取得の手法に、未対応機能を断定していない。
- OpenAlexの検索・参考文献・被引用文献、Crossref、DataCite、出版社、著者公開PDFを利用。候補のタイトル確認記録は [candidates.tsv](candidates.tsv)、採録資料のURLと証拠段階は [sources.json](sources.json)。網羅性を保証する調査ではない。
- 発行巻の年で2024–2026年の文献は8本。先行オンライン公開年とは区別した。初回調査時の投稿先はTAIMMAだったため、その会議の過去論文を対象にしていない。2026-11-30にICCDEへ移行したが、ICCDE既刊論文の追加調査は今回の書式移行には含めていない。
- 文献中の「窓」は、1回のepisodeの許容時間幅を表す場合と、複数出現の密度を測る観測窓を表す場合がある。今回のgとWを混同しない。

## 優先して読む順

1. Lu et al. (2000)、FITI (2003)、NL-ITP-Miner (2020)：集合の時刻タグ化とintertransaction patternの基本定義。
2. EMMA (2008)、Precise-Positioning Episode Rules (2018)、POERMH (2021)：同時集合、固定ラグ、開始点単位の数え方。
3. CP-growth (2019)、GLFMiner (2014)、LPPM (2021)：局所区間も含めた近さを判断する。CP-growthは今回本文を確認済み。GLFMinerの本文定義の確認は引き続き必要。

## 1. Intertransaction pattern mining：最も近い系譜

### Beyond intratransaction association analysis: mining multidimensional intertransaction association rules (2000)

- **出典**：Lu, Hongjun and Feng, Ling and Han, Jiawei。ACM Transactions on Information Systems。[DOI](https://doi.org/10.1145/358108.358114)。
- **確認範囲**：要旨・書誌。
- **手法**：異なるトランザクションに属するアイテムの関係を、時間・空間などの相対位置を含めて定式化し、Aprioriを拡張する。
- **今回との関係**：今回の2時点の集合ペアを位置づける最重要の系譜。原論文の分母・末尾処理の詳細は未確認。
- **引用キー**：`lu2000inter`。

### Efficient mining of intertransaction association rules (2003)

- **出典**：Tung, A.K.H. and Hongjun Lu and Jiawei Han and Ling Feng。IEEE Transactions on Knowledge and Data Engineering。[DOI](https://doi.org/10.1109/TKDE.2003.1161581)。
- **確認範囲**：要旨・書誌。
- **手法**：FITI（first intra then inter）は、トランザクション内の頻出集合を利用して、トランザクション間の頻出集合を探索する。
- **今回との関係**：左右の集合を拡張し、部分パターンから枝刈りする発想に近い。枝刈り自体を今回の新規性とはしにくい。
- **引用キー**：`tung2003fiti`。

### A template model for multidimensional inter-transactional association rules (2002)

- **出典**：Feng, Ling and Yu, Jeffrey Xu and Lu, Hongjun and Han, Jiawei。The VLDB Journal The International Journal on Very Large Data Bases。[DOI](https://doi.org/10.1007/s00778-002-0069-6)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：ユーザーがテンプレートで関心のある多次元intertransaction rulesを指定し、joining/converging/speedingで探索を最適化する。
- **今回との関係**：「2時点だけ」「固定ラグだけ」の制約付き探索を論じる際に重要。今回の制約をそのまま指定できるかは本文確認が必要。
- **引用キー**：`feng2002template`。

### An efficient algorithm for mining frequent inter-transaction patterns (2007)

- **出典**：Lee, Anthony J.T. and Wang, Chun-Sheng。Information Sciences。[DOI](https://doi.org/10.1016/j.ins.2007.03.007)。
- **確認範囲**：書誌・後続論文の説明。
- **手法**：ITP-Minerの論文。ITHUIMの関連研究節で、頻出intertransaction pattern miningを効率化する研究として説明されている。
- **今回との関係**：比較候補だが、本文・要旨を取得できていないため支持度や枝刈りの詳細は保留。
- **引用キー**：`lee2007inter`。

### An N-List-Based Approach for Mining Frequent Inter-Transaction Patterns (2020)

- **出典**：Nguyen, Thanh-Ngo and Nguyen, Loan T. T. and Vo, Bay and Nguyen, Ngoc-Thanh and Nguyen, Trinh D. D.。IEEE Access。[DOI](https://doi.org/10.1109/ACCESS.2020.3004530)。
- **確認範囲**：要旨・書誌。
- **手法**：NL-ITP-MinerはIT-PPC-treeとN-listを利用し、頻出intertransaction patternsを列挙する。1-patternの除去と探索の枝刈りを行う。
- **今回との関係**：全頻出パターンを出す近年の比較候補。今回のような全密集開始点成分の出力、時刻単位、支持度の端点処理は本文確認が必要。
- **引用キー**：`nguyen2020nlist`。

### nMITP-Miner: An Efficient Method for Mining Frequent Maximal Inter-transaction Patterns (2024)

- **出典**：Nguyen, Thanh-Ngo。Computational Collective Intelligence。[DOI](https://doi.org/10.1007/978-3-031-70816-9_27)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：nMITP-MinerはITN-list、頻度に基づく枝刈り、DFSを用いて極大な頻出intertransaction patternsを求める。
- **今回との関係**：現役の研究系譜であることを示す。ただし極大パターンだけの出力なので、全パターンを出す今回との計時比較には出力条件の統一が必要。
- **引用キー**：`nguyen2024nmitp`。

### Mining Top-Rank-K Frequent Inter-Transaction Patterns (2026)

- **出典**：Nguyen, Thanh-Ngo。Computational Collective Intelligence。[DOI](https://doi.org/10.1007/978-3-032-09318-9_27)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：tidsetとdiffsetを用いた2つの方法でtop-rank-kの頻出intertransaction patternsを探索する。
- **今回との関係**：位置リスト型の探索との関係が深い。top-kという目的が異なるため、そのままの結果一致比較には使わない。
- **引用キー**：`nguyen2026toprank`。

### Efficient Algorithms for Mining Top-Rank-k Frequent Closed Inter-transaction Patterns (2026)

- **出典**：Nguyen, Thanh-Ngo。Computational Collective Intelligence。[DOI](https://doi.org/10.1007/978-3-032-09318-9_26)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：tTRK-CloITP/dTRK-CloITPはtidset/diffsetでtop-rank-kの閉intertransaction patternsを列挙し、mega-transaction全体の再走査を抑える。
- **今回との関係**：タグ変換後の再走査を減らす考え方も既存。閉性・top-kの有無を揃える必要がある。
- **引用キー**：`nguyen2026toprankclosed`。

### ITHUIM: An efficient algorithm for mining inter-transaction high utility itemsets (2026)

- **出典**：Vu, Vinh V. and Pham, Thiet T. and Vo, Bay。PLOS One。[DOI](https://doi.org/10.1371/journal.pone.0361061)。
- **確認範囲**：本文（定義6–8・手法）・書誌。
- **手法**：相対時刻を付けたextension-itemとmega-transactionを定義し、トランザクション間の高効用集合を探索する。
- **今回との関係**：定義7–8の時刻タグ付き和集合は今回の左右タグ変換との対応を直接確認できる。ただし目的は出現回数ではなく効用。変換を新規とは主張できない。
- **引用キー**：`ithuim2026`。
- **本文の参照先**：[公開PDF](https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0361061&type=printable)（定義6–8）。

## 2. Episode・episode rule mining：順序と出現数

### Discovery of Frequent Episodes in Event Sequences (1997)

- **出典**：Mannila, Heikki and Toivonen, Hannu and Inkeri Verkamo, A.。Data Mining and Knowledge Discovery。[DOI](https://doi.org/10.1023/A:1009748302351)。
- **確認範囲**：出版社要旨・サーベイ・書誌。
- **手法**：単一のイベント列で、近い時間に部分順序を満たして現れるepisodeを発見する基本研究。
- **今回との関係**：「長い1本の列から時間順序付きパターンを探す」という問題系の起点。今回の局所的な出現数と、episodeを含む窓の頻度は区別する。
- **引用キー**：`mannila1997episodes`。

### Efficient mining of frequent episodes from complex sequences (2008)

- **出典**：Huang, Kuo-Yu and Chang, Chia-Hui。Information Systems。[DOI](https://doi.org/10.1016/j.is.2007.07.003)。
- **確認範囲**：本文（定義3.4・補題4.1）・書誌。
- **手法**：1時刻に集合を許すcomplex sequenceを対象とし、MINEPI+とEMMAを提案する。出現リストの異なる開始点を数える。
- **今回との関係**：「同時刻の集合」「位置リストの結合」「開始点ごとに1回」は2008年の時点で近い形がある。episodeの最大長時間と、今回の密度測定窓Wは役割が異なる。
- **引用キー**：`huang2008emma`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/spmf/MINEPI_plus_EMMA.pdf)（定義3.4、補題4.1）。

### Mining Precise-Positioning Episode Rules from Event Sequences (2017)

- **出典**：Ao, Xiang and Luo, Ping and Wang, Jin and Zhuang, Fuzhen and He, Qing。2017 IEEE 33rd International Conference on Data Engineering (ICDE)。[DOI](https://doi.org/10.1109/ICDE.2017.45)。
- **確認範囲**：要旨・書誌。
- **手法**：隣接イベント間の経過時間が定数のfixed-gap episodeを定義し、後続イベントの時刻まで指定するルールをtrieと枝刈りで探索する。
- **今回との関係**：固定ラグそのものが既知である直接の根拠。下記TKDE版と同一研究系譜であり、独立した2つの貢献とは数えない。
- **引用キー**：`ao2017precise`。

### Mining Precise-Positioning Episode Rules from Event Sequences (2018)

- **出典**：Ao, Xiang and Luo, Ping and Wang, Jin and Zhuang, Fuzhen and He, Qing。IEEE Transactions on Knowledge and Data Engineering。[DOI](https://doi.org/10.1109/TKDE.2017.2773493)。
- **確認範囲**：要旨・書誌。
- **手法**：Precise-Positioning Episode RulesのTKDE版。固定したイベント間隔と、後続時刻を指定するルールを扱う。
- **今回との関係**：まず精読すべき論文。2つの時刻の各々で任意の同時集合を許すか、全局所密集区間を出すかは本文未取得のため未判定。
- **引用キー**：`ao2018precise`。

### Mining Partially-Ordered Episode Rules in an Event Sequence (2021)

- **出典**：Fournier-Viger, Philippe and Chen, Yangming and Nouioua, Farid and Lin, Jerry Chun-Wei。Intelligent Information and Database Systems。[DOI](https://doi.org/10.1007/978-3-030-73280-6_1)。
- **確認範囲**：本文（問題定義節）・書誌。
- **手法**：X→Yという集合間ルールを探索する。各側のイベントは時間幅の中で任意順序に出現でき、非重複出現に基づくsupportとconfidenceで選ぶ。
- **今回との関係**：表記は非常に近いが、同時集合という今回の条件より緩い。重なった出現を除く支持度も今回とは異なる。
- **引用キー**：`fournier2021poerm`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/2021_POERM_episode_rules.pdf)（第2節）。

### Mining Partially-Ordered Episode Rules with the Head Support (2021)

- **出典**：Chen, Yangming and Fournier-Viger, Philippe and Nouioua, Farid and Wu, Youxi。Big Data Analytics and Knowledge Discovery。[DOI](https://doi.org/10.1007/978-3-030-86534-4_26)。
- **確認範囲**：本文（定義1・3–4・手法節）・書誌。
- **手法**：POERMをHead Supportへ変更し、異なる開始点を持つ出現を1回ずつ数える。位置リストとbitmapのANDを使う。
- **今回との関係**：合意した0/1カウントに特に近い。各側の複数時刻を許す点、時間上限と固定ラグの違い、confidence条件を分けて比較する。
- **引用キー**：`chen2021poermh`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/DEXA__Episode_Rules__head_support.pdf)（定義1、3–4、第3節）。

### MARBLES: Mining association rules buried in long event sequences (2014)

- **出典**：Cule, Boris and Tatti, Nikolaj and Goethals, Bart。Statistical Analysis and Data Mining: The ASA Data Science Journal。[DOI](https://doi.org/10.1002/sam.11199)。
- **確認範囲**：要旨・書誌。
- **手法**：一般episode間の関連ルールを探索し、閉ルールやconfidence boostで冗長な出力を減らす。
- **今回との関係**：部分順序やルールの出力圧縮に関する周辺研究。今回はconfidenceを評価していないので、矢印を同じ意味で用いない。
- **引用キー**：`cule2014marbles`。

### MaxFEM: Mining Maximal Frequent Episodes in Complex Event Sequences (2022)

- **出典**：Fournier-Viger, Philippe and Nawaz, M. Saqib and He, Yulin and Wu, Youxi and Nouioua, Farid and Yun, Unil。Multi-disciplinary Trends in Artificial Intelligence。[DOI](https://doi.org/10.1007/978-3-031-20992-5_8)。
- **確認範囲**：著者公開稿（導入・問題設定）・書誌。
- **手法**：complex sequenceから極大な頻出episodeのみを求め、出力数と探索負担を減らすMaxFEMを提案する。
- **今回との関係**：全パターンと極大パターンの差を明示するために有用。2時点への制限や局所密度出力とは別の目的。
- **引用キー**：`fournier2022maxfem`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/spmf/MAXEPM_maximal_episodes.pdf)（導入・問題設定（著者公開稿））。

### An Efficient Approach for Maintaining and Mining Frequent Episodes (2024)

- **出典**：Yen, Show-Jane and Lee, Yue-Shi。2024 International Conference on Artificial Intelligence in Information and Communication (ICAIIC)。[DOI](https://doi.org/10.1109/ICAIIC60209.2024.10463199)。
- **確認範囲**：要旨・書誌。
- **手法**：追加データを使って既存の頻出episodeを更新するstream mining手法。元データの再走査と候補再探索を抑える。
- **今回との関係**：将来逐次入力に拡張する際の関連研究。現在のpair版はバッチ処理で、ストリーミング性能は比較対象外。
- **引用キー**：`episodes2024maintain`。

### Scalable Maximal Frequent Episode Mining with Desbordante (2026)

- **出典**：Ivanov, Maxim and Smirnov, Matvei and Strazdina, Alisa and Chernishev, George。2026 39th Conference of Open Innovations Association (FRUCT)。[DOI](https://doi.org/10.23919/FRUCT70069.2026.11506559)。
- **確認範囲**：公開本文（導入・手法）・書誌。
- **手法**：MaxFEMのC++実装と並列版ParMaxFEMをDesbordanteへ統合する。
- **今回との関係**：最近の実装・高速化研究。言語差・並列度・極大出力を揃えずに優劣を比較しない。今回の密集区間との一致は示されていない。
- **引用キー**：`parmaxfem2026`。
- **本文の参照先**：[公開PDF](https://arxiv.org/pdf/2607.03188)（導入・手法）。

### A survey of episode mining (2024)

- **出典**：Ouarem, Oualid and Nouioua, Farid and Fournier-Viger, Philippe。WIREs Data Mining and Knowledge Discovery。[DOI](https://doi.org/10.1002/widm.1524)。
- **確認範囲**：著者公開稿（分類・頻度定義）・書誌。
- **手法**：episode miningの研究を整理し、window frequency、head frequency、非重複出現など複数の頻度定義を比較する。
- **今回との関係**：最初に読む概観として有用。一般のhead frequencyで成立する枝刈りと、固定ラグ・共通アンカーで成立する枝刈りを混同しない。
- **引用キー**：`ouarem2024survey`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/Survey_Episode_mining.pdf)（頻度定義と分類）。

## 3. 局所頻度・周期性・繰り返し区間

### Finding Locally and Periodically Frequent Sets and Periodic Association Rules (2005)

- **出典**：Mahanta, A. Kakoti and Mazarbhuiya, F. A. and Baruah, H. K.。Pattern Recognition and Machine Intelligence。[DOI](https://doi.org/10.1007/11590316_91)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：全期間では頻出でなくても、特定期間で頻出になる集合を対象とし、Aprioriを変更して局所・周期的頻出集合を探索する。
- **今回との関係**：「全体では希少だが局所で頻出」という動機も既知。今回の固定W・絶対数θとの同値性は未確認。
- **引用キー**：`mahanta2005local`。

### GLFMiner: Global and local frequent pattern mining with temporal intervals (2010)

- **出典**：Kuo-Cheng Yin and Yuh-Long Hsieh and Don-Lin Yang。2010 5th IEEE Conference on Industrial Electronics and Applications。[DOI](https://doi.org/10.1109/ICIEA.2010.5515373)。
- **確認範囲**：要旨・書誌。
- **手法**：GLFMinerはglobal/local frequent patternsを扱い、事前の領域知識なしに時間区間を求める。
- **今回との関係**：密集する区間を出すという説明だけでは差別化できない。区間頻度の定義、可変長区間と固定窓の関係は精読が必要。
- **引用キー**：`glfminer2010`。

### Association Rule Mining Considering Local Frequent Patterns with Temporal Intervals (2014)

- **出典**：Yin, Kuo-Cheng and Hsieh, Yu-Lung and Yang, Don-Lin and Hung, Ming-Chuan。Applied Mathematics & Information Sciences。[DOI](https://doi.org/10.12785/amis/080446)。
- **確認範囲**：要旨・書誌。
- **手法**：GLFMinerでglobal/local frequent patternsとそれらの時間区間を抽出する研究。
- **今回との関係**：2010年論文と同じ系譜として扱う。区間を探索しない手法と誤って分類しない。
- **引用キー**：`local2014`。

### Discovering Recurring Patterns in Time Series (2015)

- **出典**：Kiran, R. Uday and Shang, Haichuan and Toyoda, Masashi and Kitsuregawa, Masaru。Proceedings of the 18th International Conference on Extending Database Technology (EDBT)。[DOI](https://doi.org/10.5441/002/edbt.2015.10)。
- **確認範囲**：本文（導入・問題設定）・DataCite書誌。
- **手法**：RP-growthは、ある期間だけ周期性を示し、一度止まって再開するrecurring patternsを求める。periodic-support、periodic-interval、recurrenceを使う。
- **今回との関係**：区間出力があっても条件は周期的出現であり、固定窓内の単純な出現数とは異なる。後述CP-growthの基礎として重要。
- **引用キー**：`kiran2015recurring`。
- **本文の参照先**：[公開PDF](https://openproceedings.org/2015/conf/edbt/paper-23.pdf)（第1–3節）。

### Efficient Mining Recurring Patterns of Inter-Transaction in Time Series (2019)

- **出典**：Lorpunmanee, Siriluck and Kamonsantiroj, Suwatchai。Journal of Advanced Computational Intelligence and Intelligent Informatics。[DOI](https://doi.org/10.20965/jaciii.2019.p0402)。
- **確認範囲**：本文（定義6–11、第4.1–4.2節、印刷pp.405–406）・出版社書誌。範囲版の位置づけを検討する際に確認を追加。
- **手法**：CP-growthは、トランザクションをまたぐrecurring patternsを探索し、特定期間に現れる周期的な関係を抽出する。
- **今回との関係**：時間差のあるパターンと局所期間の両方を扱う特に重要な比較対象。「既存研究はintertransaction patternの区間を扱わない」とは書けない。時刻差付き位置列を構成し、連続出現間隔per、区間内支持度minPS、区間数minRecで選別する。固定観測窓W内の前件数θ以上を求める範囲版との違いは [positioning_range.md](positioning_range.md) に整理。
- **引用キー**：`lorpunmanee2019cpgrowth`。

- **本文の参照先**：[出版社のPDFボタン](https://www.fujipress.jp/jaciii/jc/jacii002300030402/)。

### Mining local periodic patterns in a discrete sequence (2021)

- **出典**：Fournier-Viger, Philippe and Yang, Peng and Kiran, Rage Uday and Ventura, Sebastian and Luna, José María。Information Sciences。[DOI](https://doi.org/10.1016/j.ins.2020.09.044)。
- **確認範囲**：本文（定義6–11・枝刈り）・書誌。
- **手法**：LPPMはmaxPer、maxSoPer、minDurを用い、継続的な周期性がある可変長区間を抽出する。
- **今回との関係**：区間抽出・位置列・枝刈りも既存。今回との具体的差は、周期のspilloverと区間持続時間ではなく、幅Wの窓内の絶対出現数θで判定する点。
- **引用キー**：`fournier2021lppm`。
- **本文の参照先**：[公開PDF](https://philippe-fournier-viger.com/2020_LOCAL_PERIODIC_PATTERNS.pdf)（定義6–11）。

### Targeted Mining of Local Periodic Patterns (2024)

- **出典**：Song, Wei and Ren, Guibin and Gan, Wensheng。Proceedings of the 2024 6th International Conference on Big Data Engineering。[DOI](https://doi.org/10.1145/3688574.3688593)。
- **確認範囲**：要旨・書誌。
- **手法**：TaLPPMはユーザーの対象パターンを指定したlocal periodic pattern mining。縦型リスト、パターン照合、枝刈りを用いる。
- **今回との関係**：対象制約を入れた局所パターン探索の最近の研究。頻度ではなく周期性という違いを保つ必要がある。
- **引用キー**：`target2024lpp`。

## 4. 時間制約付き系列パターン

### Mining sequential patterns: Generalizations and performance improvements (1996)

- **出典**：Srikant, Ramakrishnan and Agrawal, Rakesh。Advances in Database Technology — EDBT '96。[DOI](https://doi.org/10.1007/BFb0014140)。
- **確認範囲**：出版社要旨・書誌。
- **手法**：GSPは系列データベースで、隣接要素間の最小・最大時間差、集合内の時間窓、分類階層を扱う。
- **今回との関係**：集合→集合や時間差制約は古くからある。ただし支持度は通常「含む系列の本数」であり、1本の列内の出現回数とは異なる。
- **引用キー**：`srikant1996gsp`。

### Efficient Mining of Temporally Annotated Sequences (2006)

- **出典**：Giannotti, Fosca and Nanni, Mirco and Pedreschi, Dino。Proceedings of the 2006 SIAM International Conference on Data Mining。[DOI](https://doi.org/10.1137/1.9781611972764.31)。
- **確認範囲**：要旨・書誌。
- **手法**：系列の各遷移に典型的な経過時間を注釈し、prefix projectionと時間注釈探索を組み合わせる。
- **今回との関係**：時間差も含めたパターンという広い関連研究。今回の固定ラグを事前に指定する設定や局所密度とは目的が異なる。
- **引用キー**：`giannotti2006tas`。

## 比較一覧

「未確認」は不対応という意味ではない。区間の有無と、その区間を定義する条件を分けて読む。

| 文献 | 年 | 出力・区間 | 数え方／窓の主な条件 | 確認範囲 |
|---|---:|---|---|---|
| [lu2000inter](https://doi.org/10.1145/358108.358114) | 2000 | 今回の定義は未確認 | 相対位置・support/confidence | 要旨・書誌 |
| [tung2003fiti](https://doi.org/10.1109/TKDE.2003.1161581) | 2003 | 今回の定義は未確認 | intertransaction support | 要旨・書誌 |
| [feng2002template](https://doi.org/10.1007/s00778-002-0069-6) | 2002 | 今回の定義は未確認 | テンプレートによる制約 | 出版社要旨・書誌 |
| [lee2007inter](https://doi.org/10.1016/j.ins.2007.03.007) | 2007 | 未確認 | 未確認 | 書誌・後続論文の説明 |
| [nguyen2020nlist](https://doi.org/10.1109/ACCESS.2020.3004530) | 2020 | 今回の定義は未確認 | N-list・全頻出パターン | 要旨・書誌 |
| [nguyen2024nmitp](https://doi.org/10.1007/978-3-031-70816-9_27) | 2024 | 今回の定義は未確認 | 極大パターン | 出版社要旨・書誌 |
| [nguyen2026toprank](https://doi.org/10.1007/978-3-032-09318-9_27) | 2026 | 今回の定義は未確認 | top-rank-k | 出版社要旨・書誌 |
| [nguyen2026toprankclosed](https://doi.org/10.1007/978-3-032-09318-9_26) | 2026 | 今回の定義は未確認 | 閉パターン・top-rank-k | 出版社要旨・書誌 |
| [ithuim2026](https://doi.org/10.1371/journal.pone.0361061) | 2026 | 高効用集合 | 効用・maxSpan | 本文（定義6–8・手法）・書誌 |
| [mannila1997episodes](https://doi.org/10.1023/A:1009748302351) | 1997 | 本文の詳細未確認 | episodeの近接性・順序 | 出版社要旨・サーベイ・書誌 |
| [huang2008emma](https://doi.org/10.1016/j.is.2007.07.003) | 2008 | 全体の頻出episode | 異なる開始点・maxwin | 本文（定義3.4・補題4.1）・書誌 |
| [ao2017precise](https://doi.org/10.1109/ICDE.2017.45) | 2017 | 今回の定義は未確認 | fixed-gap episode | 要旨・書誌 |
| [ao2018precise](https://doi.org/10.1109/TKDE.2017.2773493) | 2018 | 今回の定義は未確認 | fixed-gap episode | 要旨・書誌 |
| [fournier2021poerm](https://doi.org/10.1007/978-3-030-73280-6_1) | 2021 | support/confidenceを満たすルール | 各側の時間幅・非重複出現 | 本文（問題定義節）・書誌 |
| [chen2021poermh](https://doi.org/10.1007/978-3-030-86534-4_26) | 2021 | head support/confidenceを満たすルール | 異なる開始点・時間上限 | 本文（定義1・3–4・手法節）・書誌 |
| [cule2014marbles](https://doi.org/10.1002/sam.11199) | 2014 | 閉episodeルール | 複数のconfidence定義 | 要旨・書誌 |
| [fournier2022maxfem](https://doi.org/10.1007/978-3-031-20992-5_8) | 2022 | 極大頻出episode | complex sequence・極大性 | 著者公開稿（導入・問題設定）・書誌 |
| [episodes2024maintain](https://doi.org/10.1109/ICAIIC60209.2024.10463199) | 2024 | 更新した頻出episode | 追加データ・頻度更新 | 要旨・書誌 |
| [parmaxfem2026](https://doi.org/10.23919/FRUCT70069.2026.11506559) | 2026 | 極大頻出episode | MaxFEMと同じ問題系 | 公開本文（導入・手法）・書誌 |
| [ouarem2024survey](https://doi.org/10.1002/widm.1524) | 2024 | サーベイ | 頻度定義の比較 | 著者公開稿（分類・頻度定義）・書誌 |
| [mahanta2005local](https://doi.org/10.1007/11590316_91) | 2005 | 局所・周期的な頻出集合 | 具体的な支持度式は未確認 | 出版社要旨・書誌 |
| [glfminer2010](https://doi.org/10.1109/ICIEA.2010.5515373) | 2010 | 時間区間あり | 具体的な支持度式は未確認 | 要旨・書誌 |
| [local2014](https://doi.org/10.12785/amis/080446) | 2014 | 時間区間あり | 具体的な支持度式は未確認 | 要旨・書誌 |
| [kiran2015recurring](https://doi.org/10.5441/002/edbt.2015.10) | 2015 | 周期的出現区間 | periodic-support・recurrence | 本文（導入・問題設定）・DataCite書誌 |
| [lorpunmanee2019cpgrowth](https://doi.org/10.20965/jaciii.2019.p0402) | 2019 | 時刻差付きパターンの周期的区間 | per・minPS・minRec、相対時刻付き位置列 | 本文（定義6–11、第4.1–4.2節）・書誌 |
| [fournier2021lppm](https://doi.org/10.1016/j.ins.2020.09.044) | 2021 | 周期的区間を全列挙 | maxPer・maxSoPer・minDur | 本文（定義6–11・枝刈り）・書誌 |
| [target2024lpp](https://doi.org/10.1145/3688574.3688593) | 2024 | 対象に合う局所周期パターン | 対象制約・周期性 | 要旨・書誌 |
| [srikant1996gsp](https://doi.org/10.1007/BFb0014140) | 1996 | 頻出系列 | 系列本数・min/max gap | 出版社要旨・書誌 |
| [giannotti2006tas](https://doi.org/10.1137/1.9781611972764.31) | 2006 | 時間注釈付き系列 | 時間注釈・系列DB | 要旨・書誌 |

## 書誌上の注意

- Precise-PositioningのTKDE版は巻号上2018年。DOIに含まれる2017やOpenAlexのオンライン年だけで2017年論文としない。ICDE版は2017年。
- Episode Miningのサーベイは2023年11月オンライン公開、巻号は2024年14巻2号e1524。BibTeXでは2024年。
- Top-Rank-Kの2章は2025年11月9日オンライン公開、出版社の引用年・印刷巻は2026年。BibTeXでは2026年。
- MARBLESは2013年オンライン公開、巻号は2014年。LPPMは2020年オンライン公開、巻号は2021年。
- MaxFEMの確認PDFは投稿前稿。ParMaxFEMは会議書誌とarXiv稿を対応づけており、版間の全差分は検証していない。
- 自分たちのApriori-Windowは他者の先行研究29件には含めていない。今回の密集区間計算が既存実装に依存する事実は、投稿時に自分たちの既発表内容との差として別に説明する。
