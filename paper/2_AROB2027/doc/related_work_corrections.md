# AROB 2027：関連手法と引用先の訂正

確認・修正日：2026-11-28。
対象は英日版のRelated Work、文献一覧、それらと同じ比較を記載したアブスト・研究計画。

## 手法名と文献の対応

| 手法 | 修正前の引用先 | 修正後の引用先・キー |
|---|---|---|
| LPFIM | Yin et al. 2014（GLFMiner） | Mahanta et al. 2005、`mahanta2005lpfim` |
| LPPM | Saleh and Masseglia 2011（SIM） | Fournier-Viger et al. 2021、`fournierviger2021lppm` |
| recurring pattern mining | Kiran et al. 2017（partial periodic-frequent patternsの別研究） | 手法名をRP-growthにそろえ、Kiran et al. 2015、`kiran2015recurring` |
| GLFMiner | Fournier-Viger et al. 2021（LPPM） | Yin et al. 2014、`yin2014glfminer` |
| SIM | Kiran et al. 2015（RP-growth） | Saleh and Masseglia 2011、`saleh2011sim` |

LPPMやSIMの元の文献は、他の手法の説明に誤って割り当てられていた。
SIM自体を削除する必要はなく、出版社の要旨で確認できるsolid itemsetsの抽出法として記載した。
Kiran et al. 2017の文献は、今回説明しているrecurring patternの出典ではないため文献一覧から外した。

## 確認した一次資料

### LPFIM：Mahanta et al. (2005)

- 論文：*Finding Locally and Periodically Frequent Sets and Periodic Association Rules*。
- PReMI 2005、LNCS 3776、576–582ページ。
- [出版社ページ](https://link.springer.com/chapter/10.1007/11590316_91)
  ／ [出版社PDF](https://link.springer.com/content/pdf/10.1007/11590316_91.pdf)。
- **確認範囲：本文第3–4節と書誌。** 第3節の区間内支持度は相対頻度。
  第4節はminthd1による出現ギャップの分割、局所支持度、minthd2による最小区間長を記載する。
  原稿ではその範囲で手順を説明した。

### LPPM：Fournier-Viger et al. (2021)

- 論文：*Mining Local Periodic Patterns in a Discrete Sequence*。
- Information Sciences 544、519–548ページ。
- [DOI](https://doi.org/10.1016/j.ins.2020.09.044)
  ／ [著者公開稿](https://philippe-fournier-viger.com/2020_LOCAL_PERIODIC_PATTERNS.pdf)。
- **確認範囲：著者稿の定義6–11、アルゴリズム名、既存調査で確認済みの巻号書誌。**
  surplus、spillover、maxPer、maxSoPer、minDurにより局所的な周期性の区間を定義する。
  LPPMbreadth、LPPMdepth、LPP-Growthを提案しており、GLFMinerの論文ではない。
  2020年の先行オンライン年と2021年の巻号年を区別し、参考文献は2021年とした。

### RP-growth：Kiran et al. (2015)

- 論文：*Discovering Recurring Patterns in Time Series*。
- EDBT 2015、97–108ページ。
- [DOI](https://doi.org/10.5441/002/edbt.2015.10)
  ／ [会議公開PDF](https://openproceedings.org/2015/conf/edbt/paper-23.pdf)。
- **確認範囲：本文第1・3・4節。** periodic-support、periodic-interval、recurrenceを定義し、
  アルゴリズム名をrecurring pattern-growth（RP-growth）としている。
  複数のperiodic intervalsを扱うため、この論文をSIMの「単一区間」の出典には使えない。

### GLFMiner：Yin et al. (2014)

- 論文：*Association Rule Mining Considering Local Frequent Patterns with Temporal Intervals*。
- Applied Mathematics & Information Sciences 8(4)、1879–1890ページ。
- [DOI](https://doi.org/10.12785/amis/080446)
  ／ [出版社ページ](https://www.naturalspublishing.com/Article.asp?ArtcID=5693)。
- **確認範囲：出版社要旨と書誌。** GLFMinerの名前、global/local frequent patternsと
  temporal intervalsの抽出、事前のdomain knowledgeなしでの区間生成を明記する。
  今回は「固定粒度のみ」という制約を本文定義で確認できていないため、その断定を外した。

### SIM：Saleh and Masseglia (2011)

- 論文：*Discovering Frequent Behaviors: Time Is an Essential Element of the Context*。
- Knowledge and Information Systems 28(2)、311–331ページ。
- [出版社ページ・DOI](https://link.springer.com/article/10.1007/s10115-010-0361-5)。
- **確認範囲：出版社要旨と書誌。** 要旨は「solid itemsets」と、それを抽出する「Sim」を明記し、
  特定期間におけるcoherent and compact behaviorsとして説明している。
  公開PDFリンクは購読案内へ戻ったため、本文の最適期間・出力区間数の定義は今回未確認。
  「最適な単一区間のみ」という比較は本文から外し、確認済みの目的を記載した。
  公開日は2010年11月20日、巻号は2011年8月なので参考文献は2011年とした。

## 本文・アブストで合わせて修正したこと

- 誤った引用キーを廃止し、手法・年と対応するキーへ変更した。
- 支持度・区間定義が異なることを明記し、他の課題を解く手法を一括して
  「近似手法」「ストリーミング非対応」と断定する説明を外した。
- 「パラメータ感度を原理的に解消」は、追加の出現ギャップ閾値を必要としないという説明に変更した。
  W・θへの依存は残ることを明記した。
- 英日main.texのアブスト、`abstract_draft.md`の長短両版、`research_plan.md`の比較表を同期した。
- `abstract_draft.md`のスキャン間隔をΔ、variant名をNaive / Stride-only / Pruning-only / Fullへ
  そろえ、実際の語数を長版534語・短版188語として再計数した。

## 基盤Apriori-Windowの自己引用

`takayasu2025arxiv`は参照キーを維持し、書誌を次の一次情報に合わせた。

- 正式タイトル：*Exact Mining of Dense Patterns via Direct Evaluation of Local Interval Frequency Using a Sliding Window*。
- 著者順：Taihei Takahashi、Kanata Takayasu、Satoshi Suga、Satoshi Kurihara。
- 年：2026、arXiv:2604.24122。
- [arXiv](https://arxiv.org/abs/2604.24122)
  ／ [PDF](https://arxiv.org/pdf/2604.24122)。表紙の著者・タイトルと2026年4月27日のv1表記を確認した。

キーに含まれる2025は既存の参照名であり、文献に表示する発表年ではない。

## 作業範囲

変更した原稿・資料は英日Related Work、英日main.tex、`abstract_draft.md`、
`research_plan.md`と本記録。既存ファイルのLF/CRLFを維持した。
アルゴリズム・実験のコードおよびTAIMMA原稿は今回の修正対象に含めていない。

## 検証結果

- 英日版とも`latexmk -xelatex`によるビルドが成功した。生成した`main.pdf`は英語版6ページ、日本語版7ページ。
- 両版の参考文献20件はすべて本文から参照され、未解決の引用はない。
- 両版の1–2ページを画像化し、変更したアブスト・Related Workの表示を確認した。
- 独立した整合性レビューで、今回の修正範囲に追加の問題がないことを確認した。
- 変更箇所以外に既存のフォント置換・overfull警告が残るが、変更した節に新たなoverfull警告はない。
- 原稿のみの修正のため、アルゴリズムのコードテストは再実行していない。
