# 日本語Related Workの拡充と簡潔化（2026-12-01）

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
