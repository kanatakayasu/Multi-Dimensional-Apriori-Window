# STCP-Miner 原著・実装の取得調査（2026-11-25）

**原著の本文・公式実装は未取得。実装と比較実験は未完了。**
関連論文8本のPDFを取得し、STCP-Minerへの言及と定義を確認したが、
原著の重み・窓・参加率を再現できる仕様は得られなかった。
既存の12入力の `unavailable` を維持し、新しい比較値は生成していない。

## 対象と確認できた範囲

Feng Qian, Liang Yin, Qinming He, Jiangfeng He (2009),
“Mining spatio-temporal co-location patterns with weighted sliding window,”
ICICISYS, vol. 3, pp. 181–185。
DOI: <https://doi.org/10.1109/ICICISYS.2009.5358192>。

Crossref、OpenAlex、OpenAIREで書誌情報を照合した。
OpenAlexとOpenAIREのアブストラクトは、時間差をinterest measureへ反映する
WSW-Modelと、アルゴリズム名STCP-Minerを明記している。
名称と引用論文の対応は確認できたが、アブストラクトに定義式はない。

## 原著・コードの探索

| 参照先 | 確認結果 |
|---|---|
| IEEEのPDF配布先、stamp、getPDF、Crossrefに登録されたPDF先 | HTTP 418。direct PDFとgetPDFはサンドボックス外で再試行しても同じ結果。 |
| OpenAlex / Semantic Scholar | 閉鎖アクセス扱いで公開PDF先なし。OpenAlexの `any_repository_has_fulltext` もfalse。 |
| OpenAIRE | DOI一致の1件を取得。書誌・アブストラクトはあるが、本文先はDOIのみ。 |
| Northumbria | 旧リポジトリはDNSエラー。現行ポータルで著者の2012年論文の書誌を確認し、その本文はSpringerから取得。 |
| ZORA | 閲覧確認画面。論文の本文として扱わない。目的の後続論文はSpringerから取得。 |
| 著者情報 | 同著者論文から得たZJUページ候補は404。ORCIDには公開研究者URLなし。索引間のORCID対応が一致しないため、人物同定の根拠にしない。 |
| GitHubのリポジトリ検索 | `"STCP-Miner"`、`STCP miner`、`"co-location" "Qian"`はいずれも0件。公式実装が存在しないと断定する結果ではない。 |

## 取得できた関連論文

すべてPDF署名と本文の抽出を確認した。ページ番号はPDF内のページ順。
原著の検索で見つかった別手法を、そのままSTCP-Minerの実装仕様として使わない。

| 論文 | 確認箇所・内容 | 実装に不足する点 |
|---|---|---|
| Qian et al., [Spatial co-location pattern discovery without thresholds](https://doi.org/10.1007/s10115-012-0506-9) | pp. 3–4で著者自身が時間差による重み付けを説明。 | STCP-Minerの式は再掲されない。この論文のweighted prevalence measureは別手法の式。 |
| Qian et al., [Mining Spread Patterns of Spatio-temporal Co-occurrences over Zones](https://doi.org/10.1007/978-3-642-02457-3_57) | 同著者の2009年論文。定義と擬似コードを確認。 | アルゴリズムはSPCOZ-Minerであり、対象原著とは別。 |
| Akbari et al., [A generic regional spatio-temporal co-occurrence pattern mining model](https://doi.org/10.1007/s10109-015-0216-4) | pp. 2–4、26。原著への引用と関連研究の説明。 | 原著の重み・参加率の式はなし。提案手法はRST-CoM。 |
| Chen et al., [Discovering Spatio-Temporal Co-Occurrence Patterns of Crimes with Uncertain Occurrence Time](https://doi.org/10.3390/ijgi11080454) | p. 3。時間分割が隣接時間帯の近傍関係を切断する問題として原著[21]を引用。 | STCP-Minerの定義・擬似コードはなし。 |
| Andrzejewski and Boiński, [Maximal Mixed-Drove Co-occurrence Patterns](https://doi.org/10.1007/s10796-022-10344-8) | pp. 1–3、23。原著への引用を確認。 | 本文の定義はMaxMDCOP/MDCOP用。 |
| Sharmiladevi et al., [A Survey on Spatiotemporal Co-occurrence Pattern Mining Techniques](https://doi.org/10.1007/978-981-33-4604-8_18) | p. 9。原著[31]のobjective spatiotemporal participation ratio/indexと重み付き窓を概説。 | 指標名と概要だけで、分子・分母や重み関数は特定できない。 |
| Yang and Wang, [Mining traffic congestion propagation patterns based on spatio-temporal co-location patterns](https://doi.org/10.1007/s12065-019-00332-4) | p. 2。原著[21]の時間差を考慮した重み付き窓を説明。 | STCP-Minerの定義式はなし。交通伝播の別定義を使う。 |
| Yousaf et al., [Identification and Visualization of Spatial and Temporal Trends in Textile Industry](https://doi.org/10.32604/cmc.2023.026607) | p. 5。WSW-ModelとSTCP-Minerの名称を記載。 | 概要のみ。本文の引用番号と文献番号、出版年にもずれがあり、原著仕様の根拠にしない。 |

## 再開に必要な定義

次の事項を原著本文または対応する公式コードで確定する必要がある。
これらは原著に存在すると確認したパラメータ一覧ではなく、実装前の未確認事項である。

1. 時間差から重みを求める関数、パラメータと正規化。
2. 窓幅、移動位置、端点、入力の端と空窓の扱い。
3. 時空間参加率・参加指数の分子・分母・集約方法と判定閾値。
4. 近傍関係、同時刻・同座標の別出現、単一featureの扱い。
5. 候補生成・枝刈り・停止条件と原著の検証例。
6. 固有の出力がパターンのみか、区間・領域も含むか。

定義が確定した後、実装と独立検証、12入力でのパラメータ探索を行う。
パターンF1と領域Jaccardの最良設定は別々に選び、固有の領域出力がない場合は領域評価を加えない。
各試行は1時間を上限とする。追実験は別runに保存し、入力・設定・実装の出典を検査して集計する。
現行の集計はEだけを置換するため、STCP-Minerの追実験を統合する処理もこの段階で追加する。
実験Bの次元比較設計は保留のまま。

## 保存と検証

- [機械可読の調査記録](audit.json)：URL、取得結果、未確認事項、SHA-256。
- [保存資料の検証](artifact_validation.json)：32ファイルのサイズ・SHA-256と7件のローカルリンクを照合済み。
- [取得資料](../../../runs/stcp-source-audit-20261125/)：関連論文8本、抽出テキスト、書誌・検索応答16件。`runs/`はGit管理対象外。
- [比較手法の実装・出力規約](../../thesis/baselines_md_sources.md#stcp-miner-の入手状況)。

この調査では採掘コード・パラメータ・実験結果・論文PDFを変更していない。
既存のSTCP-Miner利用不可処理と旧近似を原著名で報告しない処理のテスト2件は成功した。
実行コマンドは `python3 -m pytest experiments/thesis/tests/test_baselines_md.py -q -k 'stcp_is_explicitly_unavailable or legacy_runner_does_not_label'`。
これは原著への適合検証や比較実験の完了を意味しない。
