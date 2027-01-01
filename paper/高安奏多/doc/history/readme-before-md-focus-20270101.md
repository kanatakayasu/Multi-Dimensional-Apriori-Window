# 高安奏多 修士論文

Apriori-Windowによる密集アイテムセット領域の厳密抽出を扱う修士論文の原稿です。多次元バッチ処理を基本設定とし，時間順に入力が到着するストリーミング処理を特殊ケースとして実験Dで評価します。書式は高橋泰平氏の修論テンプレートを基にしています。

## 章立てと評価方針

実験方法・結果はA，B，C，D，Eの順に対応させます。

| 実験 | 問い |
|---|---|
| A | 既存手法はウィンドウ定義の厳密解をどこまで復元できるか。パターンF1と区間・領域Jaccardを分け，宣言したパラメータ探索内でそれぞれ最良の設定を選ぶ。 |
| B | 入力規模，アイテム数，次元を含む条件変更に対する計算時間・メモリ。次元間を公平に比べる設計の変更は保留であり，次元だけの因果的な効果とは解釈しない。 |
| C | Naive / Stride-only / Pruning-only / Fullの出力一致と高速化機構の寄与。計時と窓評価回数の計数は別ビルドで行う。 |
| D | ストリーミングの特殊ケース。バッチとの全区間一致，更新間隔，出力遅延，EOF出力を評価する。 |
| E | 多次元実データへの適用。TSVの実数・ハッシュを固定し，過去の計測結果は流用しない。 |

修論経路に最大パターン長は設けません。論文の窓幅は閉区間 `[s,s+W]` の `W` であり，多次元APIの `window_bins` は `B=W+1` です。非空セル数と元イベント数，ゼロ起点の軸長と観測範囲幅を区別します。

## 構成

- `main.tex`: 表紙，和英要旨，目次，章の読み込み
- `sec/`: 序論，関連研究，提案手法，実験方法，結果と考察，結論，謝辞，研究業績，付録
- `master.sty`, `.latexmkrc`: 書式とpLaTeXビルド設定
- `master.bib`: 参考文献。確認根拠は [doc/bibliography_verification.md](doc/bibliography_verification.md)
- `images/`: 手法説明図と新規実験A〜Eの結果図
- `table/`: 前処理済みTSVの統計表，実験A〜Eの結果表，シード別採用パラメータ表
- [experiments/thesis](../../experiments/thesis): 新規実験の設定，実行，評価，比較手法
- [apriori_window_md/doc/streaming.md](../../apriori_window_md/doc/streaming.md): 多次元ストリーミングのAPIと確定規則
- [apriori_window_md/doc/evaluation.md](../../apriori_window_md/doc/evaluation.md): 窓・指標・計測の定義

## 原稿のビルド

TeX LiveのpLaTeX，pBibTeX，dvipdfmx，latexmkと日本語文献スタイル `junsrt.bst` を使います。

```sh
cd paper/高安奏多
latexmk -interaction=nonstopmode -halt-on-error main.tex
```

PDFは `out/main.pdf` です。`.latexmkrc` は `kpsewhich -progname=pbibtex junsrt.bst` で日本語文献スタイルの検索先を解決します。古い `.bbl` が残っていることをビルド成功の前提にしません。別の空ディレクトリで検証するには `-outdir=/tmp/<新規ディレクトリ>` を追加します。

## データ統計の再生成

リポジトリルートで実行します。データは変更せず，TSV全行から数え直します。

```sh
python3 experiments/thesis/metadata.py
```

生成先は [experiments/reports/thesis_metadata.json](../../experiments/reports/thesis_metadata.json)，[同Markdown](../../experiments/reports/thesis_metadata.md)，`table/dataset_metadata.tex` です。入力・元メタデータのSHA-256，軸ごとの最小・最大，重複座標，空バスケット，アイテム数を記録します。

NYC 311は時間座標104–260の157週を含み，ゼロ起点の軸長は261です。NYPDとNYC 311の経度軸長は57，USGSの深度軸長は3です。元メタデータの設定値（経度58，深度20）と混同しません。同一セルのカテゴリを集合化した入力なので，密集性は元イベント数ではなくセル内共存を基に評価します。

## 新規実験の再現

リポジトリルートでバイナリを準備し，新規の出力先を指定します。

```sh
cargo build --manifest-path apriori_window_md/Cargo.toml --release --locked --bin thesis_worker
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked --bin ablation_worker
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked --bin ablation_worker --features window-metrics --target-dir apriori_window_1d/target/metrics
python3 -m experiments.thesis.run --out runs/thesis-new --stages ABCDE
```

比較手法の依存関係を準備してから実験Aを実行します。1D比較は [原論文定義と実装の対応](../../experiments/thesis/baselines_1d_sources.md) を参照してください。LPFIM・LPPM・RPMは原論文の出力定義を独立実装した品質評価用であり，その処理時間を元の最適化済みアルゴリズムの速度とみなしません。

宣言済みパラメータは [config.py](../../experiments/thesis/config.py)，各試行の入力・設定・終了状態・出力は指定した `runs/` 配下に保存します。同一ディレクトリの再開は保存済み設定と一致する場合に限ります。比較手法の取得失敗，時間切れ，メモリ制限，未定義指標は成功や0点と置き換えず，実行記録の状態に従って扱います。

## 実データの長時間再計測（2026-11-20開始）

実験Eは，2026-11-22の指示により**1試行1時間（3,600秒）を上限**とし，超過はタイムアウトとして記録します。入力・窓幅・閾値・最大パターン長無制限・計測バイナリ・1 warmup＋3反復は維持します。メモリ上限は32 GiBです。

時間上限だけを延ばした `runs/thesis-20261120-extended-real` では，Chicago・NYPD・NYC 311のwarmupが6 GiBのプロセス木メモリ上限に達しました。32 GiBでの再計測ではChicagoの全3反復が完了し，平均採掘時間は1,285.045秒，標本SDは2.272秒，最大RSSは11.493 GiBでした。すべて1時間以内に終了しているため測定値を保持します。NYPDは上限変更時点ですでに1時間を超えていたため終了し，タイムアウトとして記録しました。NYC 311は3,600.12秒でタイムアウト，USGSは全3反復が完了して平均採掘時間26.319 msでした。変更記録と元の設定はrun内に保存しています。

```sh
python3 -m experiments.thesis.run \
  --out runs/thesis-20261120-real-32g --stages E \
  --real-timeout-seconds 3600 --real-memory-gib 32
```

`--after-run-dir` は先行runの全ステージ終了を待ち，性能計測の重複を避けます。先行runが中断されていれば開始せずエラーにします。待機状況は `queue.json`，開始後は `stages.json` と `records.json` に保存します。先行runがない通常の再計測ではこの引数を省略します。

再計測の完了後は，今回新規に実施したA〜Dと再計測Eを次の手順で集約します。Eは再計測runの全試行で置換し，初回の成功値を混ぜて失敗を埋めません。両runの入力ハッシュ・採掘パラメータ・バイナリ・計測規約の一致を検査し，各ステージの出典を記録します。実行中の上限変更は `resource_policy_changes.json` に保存し，実際の経過時間を3,600秒へ書き換えません。

```sh
python3 -m experiments.thesis.report \
  --run-dir runs/thesis-20261119-fresh \
  --real-run-dir runs/thesis-20261120-real-32g \
  --wait-for-completion --build-paper
```

後処理は2026-11-22 01:26（日本時間）に完了しました。結果章・和英要旨・結論のEの数値は `table/thesis_results_E_text.tex` と `thesis_results_E_summary.tex` を通じて図表と同じ結果から生成済みです。86ページのPDFをビルドし，未解決の引用・参照やoverfull boxがないことを `paper_validation.json` に記録しました。11月25日にPDF・全生成図表のハッシュ一致を確認しています。実行ログは `runs/thesis-20261120-real-32g/report-pipeline-1hour.log` です。

以下は初回結果の記録です。最新の結果は [再計測レポート](../../experiments/reports/thesis-20261120-real-32g/report.md)，対応状況は [再計測の進捗](../../experiments/reports/thesis-20261120-real-32g/progress.md) を参照してください。

STCP-Minerは11月25日に関連論文8本の本文まで追加確認しましたが，原著の重み・窓・参加率の定義を確定できず，12入力が引き続き未評価です。取得資料と再開に必要な定義は [原著・実装の調査記録](../../experiments/reports/stcp-source-audit-20261125/report.md) に保存しています。原著本文または対応する公式実装の入手後に比較実験を再開します。

## 初回実行の結果（再計測前の記録）

新規実行 `runs/thesis-20261119-fresh` は2026-11-20 02:36（日本時間）にA〜Eの実行を終了しました。実行記録1,818件の内訳は成功1,803件，利用不可12件，時間切れ3件です。これは生成・参照計算・比較・warmup・計時・計数を含む記録数であり，独立したデータ条件数ではありません。既存のDSAA・AROB結果は転記していません。

| 実験 | 新規実行の結果 |
|---|---|
| A | 提案手法は15条件・45反復で独立正解の全区間に一致。実行可能な比較手法の全1,551設定が完了。STCP-Minerは12入力で利用不可。 |
| B | 15条件すべてで3反復完了。次元比較の設計変更は引き続き保留。 |
| C | 四構成・計時/計数の全出力が一致。FullはNaiveに対して約128.2倍の観測速度。 |
| D | 12ストリーミング設定・36反復すべてでバッチの全区間に一致。バッチ3条件も各3反復完了。 |
| E | USGSは3反復完了し，31パターン・14,818区間成分。都市データ3件はwarmupが180秒で時間切れとなり，規定どおり後続反復を中止。 |

集計は [実験レポート](../../experiments/reports/thesis-20261119-fresh/report.md)，全設定と実測値は [report.json](../../experiments/reports/thesis-20261119-fresh/report.json)，実験台帳は [experiments.csv](../../experiments/registry/experiments.csv) に保存しています。結果章・和英要旨・結論・付録はこの実行に合わせて更新しました。STCP-Minerの未評価と都市データの時間切れを解消したとは扱っていません。

初回反映時の原稿は84ページでした。再計測対応後の動作確認では85ページの [PDF](out/main.pdf) を生成し，引用・相互参照の未解決と余白へのはみ出しがないことを確認しました。初回の検証は [validation.md](../../experiments/reports/thesis-20261119-fresh/validation.md)，今回の検証は [再計測対応の検証](../../experiments/reports/thesis-20261120-initial-regenerated/validation.md) に記録しています。

図表の再生成は採掘を実行せず，指定したrunの保存出力だけを読みます。

```sh
python3 -m experiments.thesis.report --run-dir runs/thesis-20261119-fresh
```

2026-11-20の再計測対応後の検証では，Python 271件，Rust 43件（1D 14件，MD 29件，doc testを含む）が成功しました。Rustは `--all-features` で計数経路も検証しています。Pythonの外部依存esdaから将来の検定既定値変更に関する警告2件が出ますが，本実験はesda 2.9.0のdirected規約に固定しています。

```sh
cargo test --manifest-path apriori_window_1d/Cargo.toml --locked --all-features
cargo test --manifest-path apriori_window_md/Cargo.toml --locked --all-features
python3 -m pytest apriori_window_md/python/tests experiments/thesis/tests -q
```

題目と計算量の説明は合意済みの内容を維持します。学位情報は `main.tex` に記入済みです。
