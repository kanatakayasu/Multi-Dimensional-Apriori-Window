# 日本語Related Workの拡充と簡潔化（2026-12-01）

## 最新改訂：説明の平易化・ストライドスキップへの集約と英語同期（2026-12-04）

2.2は、区間内の出現数を調べる方法（SSPMTW・G-LSP）と、繰返し出現の間隔から期間を決める方法（CP-growth）に整理した。
前者の候補・区間制限やLP-treeによる効率化も説明し、既存法が全時刻を無条件に走査するとは記述しない。
後者は、間隔閾値を小さくすると分割・取りこぼし、大きくすると非密集部分の結合が起こり得るという説明にした。
高橋らのarXivにおけるLPFIM・LPPM・RPMの評価を根拠とし、CP-growthの実験結果とは扱わない。
2.3は局所頻度の直接評価という共通方針を先に述べ、期間・計数の定義の違いを短く明示する。
最後はScan Stride Skippingが全密集区間を保ちながら個別の窓評価を減らす点を主張する。
「原法と完全に同じ問題を解いてより高速」「SSPMTW・G-LSPへの速度優越を検証済み」とはしていない。

実験章も5.1に合成データ生成・測定条件を集約し、EX-2・EX-3の重複を削減した。
EX-1も合成データを用いることを明示し、5.1にEX-1用とEX-2・EX-3用の生成方法を分けて記した。
これらとアブスト・EX-4削除・結論の今後の課題を英語へ同期した。SSPMTW・G-LSPの書誌は共用refs.bibへ移した。
実験再実行・Word更新は行っていない。最新の検証は[bilingual_sync_20261204_clarity_checks.json](bilingual_sync_20261204_clarity_checks.json)。

## 直前の改訂：2.3の整理・アブスト対応・実データ節の削除（2026-12-04）

- 2.1・2.3からPOERMHの説明を除き、局所支持度の直接評価と出現間隔による期間抽出への比較に集中した。
- 明示的なEX-1比較指示によりG-LSPの保留を解除し、2.2に可変長区間と記号列の説明を追加した。
- 2.3は、一定幅の窓の全整数開始点に対する密集性、初期分割に依存しない区間、
  二つの高速化、出現間隔閾値を介さない密度指定、範囲ラグの役割を整理した。
- アブストも同じ位置づけへ合わせ、実データの結果を除いた。
- EX-4の本文・図を原稿から外し、結論に実データでの検証、パラメータ設定支援、ストリーミング拡張を追加した。
  測定記録と図ファイルは保存する。日本語のみを変更し、英語・Word・共用書誌は保持する。
- EX-1は[新プロトコル](ex1_local_protocol.md)に従う設計を日本語本文に追加する。
  再実行はユーザーの追加指示で中断済み。途中結果は論文へ反映しない。

以下は過去の採否・引用数・ページ数を含む履歴であり、現行の指示ではない。

## 直前の改訂：局所支持度の直接評価と出現間隔の2系統（2026-12-04、日本語のみ）

ユーザーが採用した論調に沿い、2.1の全体支持度を起点とする説明を維持し、2.2と2.3を再構成した。

- 2.2の段落見出しを「局所支持度を直接評価する方法」「出現間隔に基づく方法」とした。
  前者はSSPMTWの窓内支持度・信頼度と窓の分割・結合、後者はCP-growthの出現群と反復期間を説明する。
- CP-growthでは出現間隔の閾値が群の分割・結合を通じて区間境界とパターンの採否の双方に関与することを明記した。
- 高橋らの[arXiv:2604.24122v1](https://arxiv.org/abs/2604.24122)を取得し、
  Abstract、§1、§2.3、§5.1・Table 6・Figure 1を照合した。AROBで引用する論文と同一である。
  LPFIM・LPPM・RPMについて、窓内頻度に基づく密集パターン・区間を基準とした比較で報告された
  パターン同定と区間再現のトレードオフを引用した。今回のCP-growthで検証済みとは書いていない。
- 2.3は、直接評価における窓評価回数の削減と、出現間隔閾値を介さない局所頻度の指定を中心とする。
  Scan Stride Skippingが、密集・非密集を保証できる連続開始点の窓評価を省き、
  全開始点を逐一評価せずに全密集区間を列挙できることを具体的に説明した。
- ラグ範囲Gは前件と後件の対応条件であり、パターンの隣接出現同士の間隔とは役割が異なることも明記した。
  W・θ・Gは残るため、「パラメータ感度を解消」「パラメータに依存しない」とは述べていない。

SSPMTWの候補・区間制限やCP-growthの出現位置列走査を記述し、既存法が空白の全時刻を走査するとは主張しない。
外部手法との速度優越は未確認であり、窓評価省略の仕組みと既存のアブレーションを区別して扱う。
G-LSPは保留を維持する。通常Apriori-Windowを提案枠組みに含める方針も維持する。
日本語のみを更新し、引用文献の集合は8件のまま。英語・Word・共用書誌は保持する。
原論文取得記録は`runs/iccde-gap-argument-20261204/`、
今回のビルド・検証記録は`runs/iccde-related-two-approaches-20261204/`に保存する。

## 直前の改訂：全体支持度から局所期間へ進む構成（2026-12-04、日本語のみ）

ユーザーの指示によりG-LSPを本文・掲載参考文献から外して保留し、関連研究章を再執筆した。
調査資料と`jpn/refs_additions.bib`の未引用エントリは残す。次の英語同期で自動的に再採用しない。

1. **全体支持度に基づくパターン抽出**：Aprioriの支持度・反単調性を中心に、ECLAT、FITI、POERMHを整理。
   全体の閾値に達しない局所的な集中を捉えるため、局所評価が必要となる流れにした。
2. **局所的なパターンと成立期間の抽出**：Zhouらの問題意識を引用し、SSPMTWの分割・結合と期間探索を説明。
   CP-growthは固定相対時刻のパターンと、出現間隔・群内支持度・群数に基づく反復期間を説明する。
3. **関連手法に対する本手法の位置づけ**：全整数開始点の評価、範囲ラグ、局所的な前件計数、
   全パターン・全密集区間の厳密列挙と高速化を、比較対象との違いとして示す。

「既存法はどれも柔軟性に欠ける」「SSPMTWは境界を正しく判定できない」とは書かず、
SSPMTWの境界は初期分割の粒度に依存し、CP-growthの相対時刻はパターン内で固定されると記述した。
SSPMTWの窓の結合と時間窓を用いた候補制限、POERMHのhead支持度の先行性を残している。
CP-growthが厳密な等間隔周期や複数回の再発を必須とする、または区間出力がこの2手法に限られるとは主張しない。
G-LSPを保留したことを根拠に、ラグ付き規則と局所期間の発見自体を世界初とは書かない。
通常Apriori-Windowを提案枠組みに含める論調は導入・提案手法で維持する。

構成を絞るためGLFMiner・LPPMの短い説明を省き、論文全体の引用は11件から8件になった。
関連研究のTeXは直前の1,686文字から1,638文字となり、文量を増やさずに再構成した。
日本語を`latexmk main.tex`でコンパイルし、参考文献を含め10ページ。
未解決参照・欠字・はみ出しがないことと、関連研究のPDF表示を確認した。
既存のUnderfull通知、書誌の住所・arXivの巻号／ページに関するBibTeX通知は残る。
記録は`runs/iccde-related-local-focus-20261204/`に保存する。
英語TeX・Word・共用書誌は保持し、実験やアルゴリズムは変更していない。

## 直前の改訂：近接手法を中心とした再構成（2026-12-04、日本語のみ）

ユーザーが採用した構成に従い、`jpn/sec/02_related_work.tex`を次の3小節に変更した。

1. 頻出パターンマイニング：Aprioriの反単調性、ECLATの出現リスト、GLFMiner・LPPMの局所期間。
2. 時間的パターンと成立期間の抽出：SSPMTW、G-LSP、CP-growth、POERMHの定義と出力を比較。
3. 関連手法に対する本手法の位置づけ：主要4手法と比べた、窓開始位置・計数条件・期間の意味・
   ラグ範囲の違いと、分析上の利点を整理。

同日の追加指示で2.3の焦点を、通常Apriori-Windowからの拡張説明から外部の関連手法との比較へ変更した。
SSPMTWに対しては分割境界に依存しない全開始位置の評価と後件単独の頻出性を要求しない計数、
G-LSP・CP-growthに対しては固定幅窓の回数条件による期間の意味、CP-growthに対しては範囲ラグ、
POERMHに対しては局所窓における評価と全密集区間の出力を示す。
末尾でApriori Interval PruningとScan Stride Skippingによる効率化を説明するが、外部手法への速度優越は主張しない。
比較の重複を避けるため2.2は既存手法の説明へ絞り、FITIの一文を2.1へ移した。
通常版を提案枠組みに含める方針は、導入・提案手法で維持する。

再構成前の2.2の局所頻出・周期的パターンの独立小節、GSP・PrefixSpan等の一般的な解説を省いた。
通常版の位置付けに必要なGLFMiner・LPPMは2.1へ集約し、FITIは二段階探索の先行研究として一文で残す。
引用は関連研究18→10件、論文全体19→11件。参考文献を増やすこと自体は目的にしない。

G-LSPとSSPMTWの書誌を`jpn/refs_additions.bib`に追加した。一次資料と確認範囲は
[再調査](../research/resurvey_20261204/literature_review.md)の§3に記録している。
G-LSPは本文§1–2、SSPMTWはDefinition 9・§3.1–3.3・Figures 5–6・Table 5を根拠とする。
SSPMTWの境界が分割単位に依存する点を述べるが、分割後に結合しない方式とは記述しない。
G-LSPの対応数の解釈やSSPMTWの重複計数は未確定のため、今回と同じ／異なると断定する材料にしない。
CP-growthは固定間隔の周期や複数回の再発を必須とする方式とは説明しない。
POERMHのhead支持度と、時間区間を使う探索制限の先行性も認める。
定義の違いを一般的な性能優越・再現不能の主張に置き換えていない。

英語TeX・Word・共用書誌は保持する。次の英語同期では現行日本語の3小節と追加書誌2件を反映し、
削除した一般論を復元しない。以下の記述はそれぞれの日付時点の履歴である。

日本語を`latexmk main.tex`でコンパイルし、PDFは参考文献を含め10ページ。
本文引用11件と参考文献一覧の一致、未解決参照・欠字・はみ出しがないこと、関連研究のPDF表示を確認した。
英語・Word・共用書誌はハッシュで変更がないことを確認した。
既存のUnderfull通知と、書誌の住所・arXivの巻号／ページに関するBibTeX通知は残る。
実験・アルゴリズムは変更せず、再実行していない。ビルドログと確認記録は
`runs/iccde-related-restructure-20261204/`に保持する。
2.3の追加改訂の確認記録は`runs/iccde-related-positioning-20261204/`に保持する。

## 以前の改訂履歴

**追記（2026-12-02）：** 現在の4小節を英語TeXへ反映済み（同期基準`cae36ac`）。
実験章の一時除外により、日英の本文引用は18件。ECLATとPrefixSpanの書誌を共用`research/refs.bib`へ移した。
以下は文献調査・簡潔化を行った時点の履歴であり、最新の確認は[bilingual_sync_checks.json](bilingual_sync_checks.json)を参照。
Wordへの反映はユーザーの別指示まで保留する。

**簡潔化時の稿：後続のユーザー指示により小節統合済み。** 本文を約半分へ短縮した後、
系列パターン・トランザクション間パターン・エピソード規則を「時間的関係を扱うパターンマイニング」にまとめ、4小節とした。
関連研究の引用は29→18件、CASASを含む論文全体は30→19件。日本語PDFは11→9ページ。
FITI・CP-growth・POERMHとの比較を残し、極大・閉・上位順位パターンなどの周辺的な説明を外した。
下記の拡充時の構成表と出典確認は調査履歴として保持する。英語へ反映する本文・引用の採否は現行日本語版に従う。

対象：`jpn/sec/02_related_work.tex`。基準コミット：`42cf8f3`。
ユーザーの指示に従い、小節を分け、各手法の説明と本稿との関係を増補した。
本文の定義は **antecedent-window-v2** に合わせる。当時の英語同期基準は `8a423bc`。

## 拡充時の構成と比較の観点

| 小節 | 引用文献 | 説明する内容と本稿との違い |
|---|---|---|
| 2.1 頻出アイテム集合と出現位置列 | Apriori、FP-Growth、ECLAT、LunaらのFIMサーベイ | 全体支持度、反単調性、木・縦型リスト。位置列の積集合そのものを新規性としない |
| 2.2 局所頻出・周期的パターン | LPFIM、GLFMiner、SIM、LPPM、RP-growth、TaLPPM | 局所相対支持度・時間間隔・継続時間・周期性と、本稿の固定W・絶対数θによる全区間出力の違い |
| 2.3 系列パターンと時間制約 | GSP、SPADE、PrefixSpan、時間注釈付き系列 | 系列数による支持度と、一系列の各窓に含まれる条件付き前件時刻の数を区別 |
| 2.4 トランザクション間パターン | Luら、FITI、NL-ITP-Miner、nMITP-Miner、Top-Rank-k、閉Top-Rank-k、CP-growth | 相対位置、前処理、出力圧縮、反復する期間。FITIのfirst-intra-then-interと本稿の密集区間の再利用を区別 |
| 2.5 エピソードと規則 | Mannilaら、Ouaremらのサーベイ、EMMA、precise-positioning rules、MaxFEM、POERM、POERMH | 頻度の計数単位、同時性、時間幅、確信度。特にhead支持度との共通点と、局所区間出力の違い |
| 2.6 本手法の位置づけ | 通常Apriori-Windowの予備研究 | 通常AWを提案の構成要素とし、前件・部分パターンによるApriori Interval Pruningと、ラグ成立位置列へのScan Stride Skippingを説明 |

関連研究のユニーク引用は **16→29件**。論文全体はCASASの出典を含め **17→30件**。
追加した本文引用13件のうち、8件は既存の共用BibTeXに収録済み、5件は新規書誌。
すべて本文の具体的な説明に対応し、`\nocite{*}`等による文献の水増しは行っていない。
2024–2026年の引用は、TaLPPM、nMITP-Miner、二つのTop-Rank論文、episode survey、AW予備研究の6件。
ICCDEの既刊論文を件数のためだけに追加してはいない。本改訂は既存調査の拡充であり、網羅的レビューではない。

## 新規書誌5件の確認

新規エントリは `jpn/refs_additions.bib` に保持し、共用 `research/refs.bib` は変更しない。
日本語の `08_references.tex` だけが両方を参照する。BibTeXが`out/`から実行されても解決できるよう、
日本語 `.latexmkrc` のBIBINPUTSに日本語ディレクトリを加えた。

| キー | 書誌 | 確認範囲・一次資料 |
|---|---|---|
| `zaki2000eclat` | Mohammed J. Zaki, *Scalable Algorithms for Association Mining*, TKDE 12(3), 372–390, 2000 | [DOI](https://doi.org/10.1109/69.846291)のCrossref書誌と[著者公開PDF](https://www.cs.rpi.edu/~zaki/PaperDir/TKDE00.pdf)。導入・縦型tid-listと積集合の説明、Eclatの対応を確認 |
| `zaki2001spade` | Mohammed J. Zaki, *SPADE: An Efficient Algorithm for Mining Frequent Sequences*, Machine Learning 42(1–2), 31–60, 2001 | [出版社](https://link.springer.com/article/10.1023/A:1007652502315)・Crossref書誌・[出版社PDF](https://link.springer.com/content/pdf/10.1023/A%3A1007652502315.pdf)。導入とid-listの(sid,eid)、時間結合の説明を確認 |
| `pei2001prefixspan` | Jian Peiほか, *PrefixSpan: Mining Sequential Patterns Efficiently by Prefix-Projected Pattern Growth*, ICDE 2001, 215–224 | [DOI](https://doi.org/10.1109/ICDE.2001.914830)のCrossref書誌と[著者公開PDF](https://hanj.cs.illinois.edu/pdf/span01.pdf)。著者名・要旨・導入・第2節の問題定義を確認 |
| `luna2019fim` | José María Luna, Philippe Fournier-Viger, Sebastián Ventura, *Frequent Itemset Mining: A 25 Years Review*, WIREs DMKD 9(6), e1329, 2019 | [DOI](https://doi.org/10.1002/widm.1329)のCrossref書誌・要旨。FIMの探索方式を整理するサーベイとして引用。AROB既存書誌とも照合 |
| `saleh2011sim` | Bashar Saleh, Florent Masseglia, *Discovering Frequent Behaviors: Time Is an Essential Element of the Context*, KAIS 28(2), 311–331, 2011 | [出版社](https://link.springer.com/article/10.1007/s10115-010-0361-5)の書誌・要旨とCrossref。特定期間のsolid itemsetsという説明の範囲で引用 |

SIMはオンライン公開2010年、巻号2011年。参考文献では巻号年を用いる。
二つのTop-Rank論文も既存調査どおり、オンライン公開2025年11月9日と巻号年2026年を区別する。
PrefixSpanのCrossrefタイトルに含まれる余分な句読点は、著者公開稿の表題に合わせて整えた。

## 既存資料の利用と主張の範囲

- 基盤の整理は[AROBの関連研究訂正記録](../../AROB2027/doc/related_work_corrections.md)と
  [DSAAの関連研究](../../DSAA/jpn/sec/02_related_work.tex)を参照した。
  DSAAの包括的な不可能性・近似性の表現はそのまま引き継がない。
- LPFIMは既確認の本文第3–4節に基づき、出現ギャップ、区間内の相対支持度、最小継続時間を説明する。
- GLFMinerとSIMは出版社要旨までの確認に合わせる。「区間を出さない」「固定粒度のみ」
  「最適な単一区間しか出さない」といった、本文で未確認の制限を加えていない。
- LPPMは既確認の[著者公開稿](https://philippe-fournier-viger.com/2020_LOCAL_PERIODIC_PATTERNS.pdf)の
  定義6–11、RP-growthは[会議公開稿](https://openproceedings.org/2015/conf/edbt/paper-23.pdf)の
  第1・3・4節に基づく。周期性の独自の定義を、本稿のW・θと同一視しない。
- トランザクション間パターン、GSP、時間注釈付き系列、TaLPPMの説明は、既存の
  [文献レビュー](../research/literature_review.md)と[sources.json](../research/sources.json)の確認範囲に従う。
  NL-ITP-Miner、nMITP-Miner、Top-Rank論文は、既確認の要旨にあるデータ構造と出力目的までにとどめる。
  今回nMITP-MinerとTop-Rank-kの書誌をCrossrefで再照合した。
- CP-growthは既確認の本文定義6–11（pp.405–406）の、per・minPS・minRecに基づく。
  [出版社](https://www.fujipress.jp/jaciii/jc/jacii002300030402/)から参照できる。
  時間差のあるパターンと局所区間の両方を扱うことを明記し、区間出力がないとは主張しない。
- エピソードの頻度は既確認の[サーベイ](https://philippe-fournier-viger.com/Survey_Episode_mining.pdf)、
  EMMAは[著者稿](https://philippe-fournier-viger.com/spmf/MINEPI_plus_EMMA.pdf)、
  MaxFEMは[著者稿](https://philippe-fournier-viger.com/spmf/MAXEPM_maximal_episodes.pdf)の確認記録を利用する。
- POERMは[著者稿](https://philippe-fournier-viger.com/2021_POERM_episode_rules.pdf)の第2節、
  POERMHは[著者稿](https://philippe-fournier-viger.com/DEXA__Episode_Rules__head_support.pdf)の定義1・3–4、
  第3節と[実装照合記録](../research/poermh_audit.md)を基礎とする。
  開始時刻ごとの重複排除が既知であることを示し、同時性・ラグ・局所計数・区間出力の違いを説明する。

**既存の研究資料には旧定義の比較が残る。** `literature_review.md`の固定ラグ初版や
`positioning_range.md`の両端窓内版は調査履歴であり、本稿の現行仕様の根拠にはしない。
今回の本文では、後件は観測系列内でラグ条件を満たせばよく、前件だけを窓内に要求する。
W−gへの窓幅の縮小や、後件の窓内包含に依存した評価手順は記載していない。
通常Apriori-Windowを外部の比較手法として扱わず、Lagged Apriori-Windowの構成要素として記載する。

## 拡充時の検証・英語への持越し

日本語版をコンパイルし、引用の解決、全参考文献の本文使用、書誌キーの重複、
参照・欠字・はみ出し、PDFの表示を点検した。11ページで、未解決の引用・欠字・はみ出しはない。
全ページの配置と、関連研究・参考文献の表示を確認した。
書誌の出版社所在地の空欄とarXivの巻号・ページ未指定、配置に伴うUnderfull通知は非致命的なものとして記録した。
実施結果は[jpn_revision_checks.json](jpn_revision_checks.json)に記録した。
本文だけの改訂のため、アルゴリズムのテストや実験は再実行しない。

英語反映の指示時には、簡潔化・統合した現行の4小節と引用文献を、
`8a423bc`以降の累積修正と併せて移す。現在、追加書誌5件のうち引用するのはECLATとPrefixSpanの2件である。
使用する書誌を共用BibTeXへ統合し、重複キーを作らない。拡充時に追加して今回外した説明や引用は復元しない。
現在の英語・Wordの参考文献数は17件のままであり、日本語最新版と同期済みとは扱わない。

## 簡潔化の検証

基準コミットは `58dda63`。引用文献は各系統の基礎と、本稿の計数・区間探索に近い研究を優先して選んだ。
追加の文献調査や書誌変更は行っていない。本文で引用する19件のみを参考文献一覧へ出力する。
日本語版のコンパイル、引用の解決、表示と保留中の英語成果物を確認した。
未解決の引用・欠字・はみ出しはなく、最新の結果を [jpn_revision_checks.json](jpn_revision_checks.json) に記録した。

## 時間的関係を扱う研究の統合

基準コミットは `5bf1b30`。旧2.3〜2.5を新2.3へ統合し、系列パターン、相対位置を持つパターン、
エピソードと規則の順に段落を配置した。支持度・時間表現の違いを残し、本手法との比較を新2.4へ集約した。
現行構成は2.1「頻出アイテム集合マイニングと出現位置列」、2.2「局所頻出・周期的パターンと区間の抽出」、
2.3「時間的関係を扱うパターンマイニング」、2.4「本手法の位置づけ」。引用文献19件は変更していない。
