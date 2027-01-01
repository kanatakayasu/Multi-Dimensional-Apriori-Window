# 参考文献の確認・訂正（2026-12-21）

同日の再点検・外部レビューへの回答・再コンパイル結果は、[追加記録](bibliography_recheck_20261221.md)を参照。[2]の題名表記は再点検で書誌索引に合わせて追記した。以下は初回確認時の記録。

対象は、指定PDF `eng/AROB2027_187_CameraReady.pdf` から復元した英日原稿の参考文献20件と本文の引用先。復元後の原稿を退避してから修正した。

## 今回の変更範囲

- 英日 `main.tex` の参考文献欄を訂正した。
- 英日 `sec/related.tex` は5箇所の引用キーだけを訂正した。説明文自体は変更していない。
- 参考文献は訂正後も20件。説明している手法ごとの引用番号を維持した。
- アブストラクト・本文の文章・アルゴリズム・実験数値・グラフ・フォント・段組みの設定は変更していない。
- 原論文と合わない比較説明は、ユーザー指定の「参考文献のみ」という範囲に合わせ、今回の本文変更には含めず、下記に記録した。

## 訂正した書誌情報

| 番号 | 誤り | 訂正 |
|---|---|---|
| [1] 自己引用 | 筆頭著者がK. Takayasu、題名が別表記、年が2025 | arXivの正式情報に従い、T. Takahashi, K. Takayasu, S. Suga, S. Kurihara、*Exact Mining of Dense Patterns via Direct Evaluation of Local Interval Frequency Using a Sliding Window*、2026へ訂正 |
| [3] ECLAT | pp. 283–296 | AAAI公開の4ページの原論文に従い、pp. 283–286へ訂正 |
| [3] 日本語版の会議名 | 1997年会議を「3rd ACM SIGKDD International Conference」と表記 | 当時の会議名に合わせ「3rd International Conference on Knowledge Discovery and Data Mining」へ訂正。原論文の出版元はAAAI |
| [13] 2019年サーベイ | 英語版の論文番号e1320 | DOI登録情報に従いe1329へ訂正 |
| [14] 2022年概説 | 英語版のpp. 3–19、日本語版の著者H. D. Van | pp. 34–49、H. Duongへ訂正 |

自己引用のキー `takayasu2025arxiv` は既存参照との互換性のため維持した。キー内の年と、参考文献として表示する刊行年2026は別である。

## 訂正した手法と引用先の対応

| 番号・本文の手法 | 復元版の引用先 | 正しい引用先 | 修正後のキー |
|---|---|---|---|
| [6] LPFIM | Yin et al. 2014（GLFMinerの論文） | Mahanta et al. 2005、PReMI、576–582 | `mahanta2005lpfim` |
| [7] LPPM | Saleh and Masseglia 2011（SIMの論文） | Fournier-Viger et al. 2021、Information Sciences 544、519–548 | `fournierviger2021lppm` |
| [8] RPM | Kiran et al. 2017（partial periodic-frequent patternsの別研究） | Kiran et al. 2015、EDBT、97–108。提案アルゴリズム名はRP-growth | `kiran2015recurring` |
| [9] GLFMiner | Fournier-Viger et al. 2021（LPPMの論文） | Yin et al. 2014、Applied Mathematics & Information Sciences 8(4)、1879–1890 | `yin2014glfminer` |
| [10] SIM | Kiran et al. 2015（RP-growthの論文） | Saleh and Masseglia 2011、Knowledge and Information Systems 28(2)、311–331 | `saleh2011sim` |

Mahanta et al. 2005を追加し、この本文のRPMの出典ではないKiran et al. 2017を外した。2017年論文自体は実在し、DOIも確認できている。削除理由は論文の不存在ではなく、引用している手法との不一致である。

## 20件の照合記録

「書誌照合」は著者・題名・刊行年・掲載先・巻号・ページ／論文番号を、その資料に掲載されている範囲で照合したことを意味する。全論文の全主張・証明を再検証したという意味ではない。

| 番号 | 文献・正しい出版情報 | 根拠と確認範囲 |
|---|---|---|
| [1] | Takahashi et al.; *Exact Mining of Dense Patterns via Direct Evaluation of Local Interval Frequency Using a Sliding Window*; arXiv:2604.24122, 2026 | [arXiv公式](https://arxiv.org/abs/2604.24122)の題名、4著者の順序、公開日2026-04-27、要旨を確認 |
| [2] | Agrawal and Srikant; *Fast Algorithms for Mining Association Rules*; VLDB 1994, 487–499 | [VLDBの原論文URL](https://www.vldb.org/conf/1994/P487.PDF)は取得制限。LPPM原論文の参考文献[2]とGLFMiner原論文の参考文献[1]で書誌を照合。後者の著者名には誤植があるため、著者名は前者を採用。原稿の訂正不要 |
| [3] | Zaki, Parthasarathy, Ogihara, Li; *New Algorithms for Fast Discovery of Association Rules*; KDD 1997, 283–286 | [AAAI公開PDF](https://cdn.aaai.org/KDD/1997/KDD97-060.pdf)。表紙・各ページの印刷ページ番号・vertical database layoutの説明を確認 |
| [4] | Han, Pei, Yin; *Mining Frequent Patterns Without Candidate Generation*; ACM SIGMOD Record 29(2), 1–12, 2000 | [DOI](https://doi.org/10.1145/335191.335372)登録情報と照合。SIGMOD Record掲載として現在の書誌は正しい |
| [5] | Fournier-Viger et al.; *A Survey of Itemset Mining*; WIREs Data Mining and Knowledge Discovery 7(4), e1207, 2017 | [DOI](https://doi.org/10.1002/widm.1207)。6著者・書誌・登録された要旨を確認 |
| [6] | A. K. Mahanta, F. A. Mazarbhuiya, H. K. Baruah; *Finding Locally and Periodically Frequent Sets and Periodic Association Rules*; PReMI 2005, LNCS 3776, 576–582 | [DOI・出版社](https://doi.org/10.1007/11590316_91)、出版社PDF。第3節の局所支持度、第4節のギャップ・支持度・最小区間長による抽出を確認 |
| [7] | Fournier-Viger, Yang, Kiran, Ventura, Luna; *Mining Local Periodic Patterns in a Discrete Sequence*; Information Sciences 544, 519–548, 2021 | [DOI](https://doi.org/10.1016/j.ins.2020.09.044)と[著者公開稿](https://philippe-fournier-viger.com/2020_LOCAL_PERIODIC_PATTERNS.pdf)。spillover等の定義と提案手法を確認 |
| [8] | Kiran, Shang, Toyoda, Kitsuregawa; *Discovering Recurring Patterns in Time Series*; EDBT 2015, 97–108 | [DOI](https://doi.org/10.5441/002/edbt.2015.10)、DataCite、[会議公開PDF](https://openproceedings.org/2015/conf/edbt/paper-23.pdf)。periodic interval、recurrence、RP-growthを確認 |
| [9] | Yin, Hsieh, Yang, Hung; *Association Rule Mining Considering Local Frequent Patterns with Temporal Intervals*; Applied Mathematics & Information Sciences 8(4), 1879–1890, 2014 | [DOI](https://doi.org/10.12785/amis/080446)、[出版社ページ](https://www.naturalspublishing.com/Article.asp?ArtcID=5693)、そこから取得した[全文PDF](https://www.naturalspublishing.com/files/published/4d87259l6x9wvn.pdf)。GLFMinerと区間の定義・結合規則を確認 |
| [10] | Saleh and Masseglia; *Discovering Frequent Behaviors: Time Is an Essential Element of the Context*; Knowledge and Information Systems 28(2), 311–331, 2011 | [DOI・出版社](https://doi.org/10.1007/s10115-010-0361-5)、[HAL著者稿](https://inria.hal.science/hal-00640213/document)。SIM、solid itemsets、定義5–6・第4節を確認。オンライン公開2010年と巻号年2011年を区別 |
| [11] | Lee, Lin, Chen; *Sliding-window Filtering: An Efficient Algorithm for Incremental Mining*; CIKM 2001, 263–270 | [DOI](https://doi.org/10.1145/502585.502630)登録情報と照合。今回、更新処理の詳細を全文から再検証したものではない |
| [12] | Leung and Khan; *DSTree: A Tree Structure for the Mining of Frequent Sets from Data Streams*; ICDM 2006, 928–932 | [DOI](https://doi.org/10.1109/ICDM.2006.62)登録情報と照合。今回、更新処理の詳細を全文から再検証したものではない |
| [13] | Luna, Fournier-Viger, Ventura; *Frequent Itemset Mining: A 25 Years Review*; WIREs Data Mining and Knowledge Discovery 9(6), e1329, 2019 | [DOI](https://doi.org/10.1002/widm.1329)登録情報と照合 |
| [14] | Fournier-Viger, Gan, Wu, Nouioua, Song, Truong, Duong; *Pattern Mining: Current Challenges and Opportunities*; DASFAA 2022 Workshops, LNCS 13248, 34–49 | [DOI](https://doi.org/10.1007/978-3-031-11217-1_3)登録情報と照合。著者はHai Duong |
| [15] | Liu, Hsu, Ma; *Mining Association Rules with Multiple Minimum Supports*; KDD 1999, 337–341 | [DOI](https://doi.org/10.1145/312129.312274)登録情報と照合 |
| [16] | Tanbeer, Ahmed, Jeong, Lee; *Discovering Periodic-frequent Patterns in Transactional Databases*; PAKDD 2009, LNCS 5476, 242–253 | [DOI](https://doi.org/10.1007/978-3-642-01307-2_24)登録情報と照合 |
| [17] | Kleinberg; *Bursty and Hierarchical Structure in Streams*; Data Mining and Knowledge Discovery 7(4), 373–397, 2003 | [DOI](https://doi.org/10.1023/A:1024940629314)登録情報と照合。2002年会議版と混同せず、原稿は2003年誌面版を参照 |
| [18] | Zhong, Yan, Li, Tan, Yang, Cui; *BurstSketch: Finding Bursts in Data Streams*; SIGMOD 2021, 2375–2383 | [DOI](https://doi.org/10.1145/3448016.3452775)登録情報と照合。筆頭著者Z. Zhongは正しい。キー`yang2021burstsketch`は表示上の著者ではない |
| [19] | Cook, Crandall, Thomas, Krishnan; *CASAS: A Smart Home in a Box*; Computer 46(7), 62–69, 2013 | [DOI](https://doi.org/10.1109/MC.2012.328)登録情報と照合。DOIに2012を含むが、巻号年は2013 |
| [20] | Anthropic; *Claude* | [既存URL](https://www.anthropic.com/claude)から公式製品ページへのリダイレクトを確認。謝辞でのツール参照。原稿にあった閲覧日2026-10-28は履歴として維持し、今回の確認日とは区別 |

## 本文修正の段階で扱う事項（今回は未変更）

1. **GLFMinerを「固定時間粒度の区間しか扱えない」とする説明。** 原論文第3節はTidSegment、相対支持度、MinLen、区間の結合規則を定義し、異なる長さの区間を扱う。「固定粒度のみ」という制約をこの引用で裏づけることはできない。Related Workの該当文とPositioning内のまとめを直す必要がある。
2. **SIMを「各アイテムセットにつき最適な単一区間のみ」とする説明。** HAL著者稿の定義5–6、第4.1節の複数kernelと集合`T_x`、第4.2節は、solid itemsetsと対応する期間の集合を抽出する。単一区間への限定という比較は不適切。Related Work、英日アブストラクト、および同じ比較を繰り返す資料を本文修正時にそろえる必要がある。
3. **LPFIM等を一括して「ギャップだけによる密度推定・近似」とする説明。** Mahanta et al.は区間内の支持度と最小区間長も判定する。他手法の定義と本稿の固定窓頻度の定義が異なることと、他手法が自分自身の問題に対して近似解を返すことは別である。区間生成条件と支持度定義の違いに基づいて説明する必要がある。
4. **「いずれもストリーミング非対応」等の包括的な断定。** 今回の書誌訂正だけでは、派生研究も含めた不存在までは保証できない。次の本文修正では、今回引用した手法と本稿の確定出力・スキャン間隔の条件を明示した比較にする。

これらは「正しい文献を引用すれば説明も自動的に正しくなる」という問題ではない。今回の完了範囲は書誌と引用先の訂正であり、本文全体・投稿要件の確認完了を意味しない。

## 検証と保存先

- 英日XeLaTeXビルド成功。英語6ページ、日本語7ページを維持。
- 両版20件すべてに本文からの引用があり、未定義・重複キー・未使用文献なし。引用番号も英日で一致。
- 参考文献以外の`main.tex`はバイト単位で不変。`related.tex`も引用キーを除いて不変。既存のLF/CRLFを維持。
- 英語PDFの1–4ページは、復元直後のPDFとの100 dpi画像比較で完全一致。アブストラクトと掲載グラフを含む。
- フォントの種類・埋め込み状態は不変。既存のoverfull警告（英語3件、日本語1件）は数・幅とも不変で、新たな警告はない。
- 参考文献の文字量が変わったため、参考文献を含むページの改行・配置は復元直後のPDFと異なる。
- `eng/main.pdf`、`eng/out/main.pdf`、日本語版の同名PDFを今回のビルド結果に更新。元の`eng/AROB2027_187_CameraReady.pdf`は変更していない。
- 退避先: `runs/arob-bibliography-20261221/before/paper/AROB2027/`
- 今回だけの原稿差分: `runs/arob-bibliography-20261221/reference_only.diff`
- 取得資料・DOI情報・検証画像: `runs/arob-bibliography-20261221/`
- 機械可読の確認記録: `bibliography_review_20261221_evidence.json`
