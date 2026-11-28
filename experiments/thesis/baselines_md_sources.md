# 多次元比較手法の実装・出力変換

確認日: 2026-11-19。修論の再実験では `baselines_md.py` を使用する。
既存の測定値は本実装の結果として再利用しない。

## テンソル手法

MZoom、M-Biz、D-Cube は `experiments/third_party/` の公式 Java jar、
CatchCore は同ディレクトリの公式 Python API を使用する。
入力は `(時間, 空間座標..., アイテム, 出現件数)`。
トランザクション内の同一アイテム重複は1件、別トランザクションの出現は別件とする。
同一座標・アイテムの件数を加算するため、テンソルから元のバスケット境界は復元できない。
これは提案手法との問題設定の差であり、GT を使ったバスケット補正は行わない。

ブロックのアイテム集合から空集合以外の全部分集合を予測パターンとし、
各座標軸の集合の直積を予測領域とする。同一パターンの領域は全ブロックの和集合。
`_compact_output=True` はこの出力の厳密な圧縮表現であり、パターンの打切りではない。
アイテム集合が40個でも全てを保持し、採点側で部分集合の和集合の濃度を計算する。
`top_k`、階層数は比較手法固有の探索パラメータとして記録する。

CatchCore の配布 CLI は `etas` を読み込むが `HierTen.setting` へ渡していなかった。
ラッパーは公式 API に `etas` を明示的に渡す。
整数の集約件数列を値として読み込み、乱数 seed は42。
Python 3/NumPy 互換エイリアスは子プロセスに限定し、公式ソースを改変しない。

## Colocation

Shekhar and Huang (2001), “Discovering Spatial Co-location Patterns:
A Summary of Results,” SSTD/LNCS 2121, pp.236–256 の
feature instance / clique table instance / participation index を独自実装する。
時間軸を射影して除き、空間軸のユークリッド距離 `radius` で近傍関係を定める。
各 feature の全出現件数に対する、clique に参加する出現件数の比を求め、
その最小値を participation index とする。
空間座標が同じ出現は同一の近傍関係を持つため重み付きでまとめるが、
分子・分母には元の出現件数を使用する。パターン長は制限しない。
固有の領域出力を持たないため、パターン再現だけを評価する。
旧 `run_ex1_v2.py` の同一セル共起の近似とは異なる。

`_compact_output=True` の場合、全featureが出現する共通空間座標の集合を先に調べる。
各共通座標では距離0で全featureのcliqueが成立するので、その座標にある各featureの
全出現が参加する。各featureの「共通座標での出現件数/全出現件数」の最小値は、
最大feature集合のparticipation indexの厳密な下界となる。
この下界が `min_pi` 以上なら、最大feature集合がprevalentであり、
participation indexの反単調性によって空集合以外の全部分集合も成立する。
その場合に限り `{'pattern_sets': [全feature集合]}` という圧縮表現を返す。
この判定は一般の近傍cliqueも認める元の定義に対する十分条件であり、
不成立時には元の空間clique列挙をそのまま実行する。

時間方向に集約したデータでは全40featureが多くの同一空間座標に出現し、
予測集合が `2^40-1` 個となる場合がある。この場合もパターンを削減せず、
採点側で非空部分集合族の和集合の濃度を厳密計算する。
領域出力は追加しない。閾値境界・出現重複・一般経路へのフォールバックと、
小入力の全展開との一致、40feature時の全件数をテストする。

## ST-DBSCAN と LISA

これらは既知パターンの領域再現だけを評価する。
各パターンを含む元トランザクションを入力し、パターン発見性能は採点しない。

- ST-DBSCAN: 時間差 `eps_time` と空間ユークリッド距離 `eps_space` を別々に適用。
  自分自身・重複した別出現も `min_pts` に数え、標準的な core/border expansion を行う。
  領域はクラスタに所属した座標の集合であり、包絡矩形やウィンドウ幅による膨張は行わない。
- LISA: `esda.Moran_Local` の high-high (`q=1`) かつ `p_sim <= alpha` の空間セル。
  出現0のセルを含む空間格子で集計し、rook/queen は格子の近傍として構築する。
  空間だけの出力を、ゼロ起点から入力の最大時刻まで（空時刻を含む）展開する。
  `spatial_shape` 未指定時は各空間軸の観測最大座標+1を用いる。
  既定は999回の置換、seed42、alpha0.05、補正なしの局所p値。
  検証環境は `esda==2.9.0`, `libpysal==4.14.1`。
  現行の directed conditional randomization の仕様を使うためバージョンを固定する。

## STCP-Miner の入手状況

原著は Feng Qian, Liang Yin, Qinming He, Jiangfeng He (2009),
“Mining spatio-temporal co-location patterns with weighted sliding window,”
ICICISYS, vol.3, pp.181–185。
DOI: <https://doi.org/10.1109/ICICISYS.2009.5358192>。
Crossref と OpenAlex の書誌・アブストラクトで、重み付きスライディング窓を導入し、
時間差を interest measure に反映する手法であることを確認した。

2026-11-19 に以下を確認したが、重み・窓・スコアの定義を検証できる本文または公式コードを取得できなかった。

- IEEE の PDF URL は HTTP 418 で取得できなかった。
- [OpenAlex](https://api.openalex.org/works/https://doi.org/10.1109/ICICISYS.2009.5358192)
  は `closed`, `any_repository_has_fulltext=false`, PDF URLなし。
- [Semantic Scholar](https://www.semanticscholar.org/paper/a02ea6c6ff322c23d5ececc638076ca2afb7adec)
  は `CLOSED`, open-access PDF URLなし。
- 浙江大学の著者ページは閲覧確認画面となり、本文を確認できなかった。
  検索エンジンからも検証可能な本文リンクを取得できなかった。
- Gitの全ブランチの履歴には既存の非重複・無重み時間スライス近似のみ。
  原著の本文、別の STCP 実装、公式コードは見つからなかった。

したがって `BaselineUnavailable`（`status=unavailable`）として記録し、
近似結果を STCP-Miner の測定値として報告しない。
原著に適合する実装の入手・検証は未完了であり、本文または公式コードが入手できれば再開できる。
旧スライス近似は再現性確認用の私有関数として残すが、実験経路から呼び出さない。

2026-11-20の再確認でも本文・公式コードは取得できていない。
GitHubのSTCP-Miner名と関連語のリポジトリ検索は該当0件、Internet Archiveの原著題目検索も0件だった。
OpenAlexの引用文献24件から後続研究の公開先も調べたが、原著の重み・窓・スコアを検証できる資料は未取得。
IEEEの取得結果は空、検索サイトや機関リポジトリの一部は閲覧確認ページであり、PDFや検索成功として数えない。
引用文献に含まれる2015年の後続論文について，REROの公開PDF先もHTTP 410で取得できなかった。
この再確認は実装未入手の解消を意味せず、STCP-Minerの比較値は引き続き未評価とする。

2026-11-25には、著者自身の2本を含む関連論文8本の本文PDFを取得して確認した。
2021年のサーベイは原著のobjective spatiotemporal participation ratio/indexと
重み付きスライディングモデルに言及するが、具体的な計算式は再掲していない。
他の7本からも、原著の重み関数・参加率の分母・窓の集約規則・出力仕様を確定できなかった。
同著者のSPCOZ-Minerや2012年のweighted prevalence measureは別手法であり、
これらをSTCP-Minerの実装として採用しない。

OpenAIREも原著の書誌とアブストラクトのみで、本文先はDOI以外にない。
IEEEのdirect PDFとgetPDFはサンドボックス外で再試行してもHTTP 418。
原著本文または公式実装の入手は引き続き未完了で、新しい比較値は生成していない。
取得資料・URL・PDFの確認箇所・SHA-256・再開に必要な定義を
[11月25日の調査記録](../reports/stcp-source-audit-20261125/report.md)へ保存した。
