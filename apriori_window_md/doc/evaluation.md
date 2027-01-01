# 修論の定義と実験A〜Eの計測

## 窓と評価領域

- 論文の幅Wは閉区間 `[s,s+W]`。1D APIもWを受け取る。
- MD APIの `window_bins` と既存 `--window` はB=W+1ビン。
  新 `window::bins_from_spans` とバッチ・ストリーミングの `--window-span` はW指定を変換する。
  例：論文のW=(4,3,3)は `--window-span 4,3,3` または `--window 5,4,4`。
- 開始点は非負。観測のないセルは空。被覆を観測領域で切らない。
- 区間交差は被覆 `[a,e]` を開始点 `[a,e-W]` へ戻してから行う。
  1D・MDとも全(k−1)部分集合を交差する。FullとPruning-onlyは同じ候補範囲を使う。
- `python/evaluation.py` は小規模検証用のセル展開・評価規約参照実装。
  上限なしの独立GTは `python/exact_reference.py`、最良パラメータ選択とブロック出力変換は `python/evaluation.py` を用いる。
- F1はGT・予測とも空なら1、片方だけ空なら0。正解パターンがない条件の
  mean JaccardはNAとし、平均から除外した条件数を報告。未検出GTパターンはJaccard=0。
  領域Jaccardと成分単位の完全一致は別検査。

## 最大パターン長

修論A〜E、`md_stream` CLI、下記実験Cランナーは上限なし。
既存 `MdNDParams.max_length` / `Md3DParams.max_length` と `md_pipeline --max-length` は
互換用に残り、省略値はNone。1Dの既存APIは `usize::MAX` を渡すことで打切りを無効にする。
`run_ex1_v2.py`、`run_ex2_extended.py`、`run_ex2_scalability_v4.py` の長さ制限を撤去した。
ST-DBSCAN/LISAの既知パターン診断も上位50件に限定せず、全パターン・全構成アイテムを使う。
CASAS探索用スクリプトなど、今回の修論比較経路以外の設定は変更していない。

## 実験Cランナー

以下は実験Cだけを個別に再現する手順。A〜Eの正式な統合実行は末尾のランナーを用いる。

```sh
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked --bin ablation_worker
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked --bin ablation_worker --features window-metrics --target-dir apriori_window_1d/target/metrics
python3 experiments/run/thesis_ablation.py \
  --binary apriori_window_1d/target/release/ablation_worker \
  --count-binary apriori_window_1d/target/metrics/release/ablation_worker \
  --length 100000 --items 48 --window-span 120 --threshold 50 --seed 42
```

`--input baskets.json` で同じJSON形式の入力を固定して再利用できる。
空バスケットも1時刻として配列に残す。最大長のオプションはない。
合成入力は既存ablationのLCG・高出現期間の生成規則を再現する。

各バリアントを個別プロセスで実行し、計時用と計数用の全区間を照合した後、
Naiveの全区間とも照合する。比較は順序の正規化のみであり、重複や成分の分断を隠さない。
不一致や計測失敗はエラーとする。

- `elapsed_ms`: 読込後〜抽出終了。JSON整形・起動・入力生成を含まない。
- `window_evaluations`: 頻度の上下界を実際に求めた回数。省略開始点は含めず、再計算は数える。
  Rayon全スレッドをAtomicカウンタで集計。計時ビルドには計数処理がない。
  Fullの単一アイテムの区間は一度だけ計算し、出力と候補枝刈りに共用する。
- `peak_rss_bytes`: macOSの `/usr/bin/time -l`、Linuxの `time -v` で各計時プロセスを測定。
  読込・抽出・出力整形を含むプロセス全体のピークで、アルゴリズムだけの増分ではない。
  macOSはbytes、LinuxはKiBからbytesに変換。制限環境でOS計測が拒否された場合は失敗する。
- `patterns` は異なるアイテムセット数、`intervals` は区間総数。
- `exact_match`、Naive比の `speedup`、`evaluation_reduction` を記録。

従来 `ablation` の引数互換性は維持し、表示のPatterns/Intervalsと出力一致検査を修正した。
ピークRSS・窓評価回数の正式な計測には上記の分離ランナーを用いる。

## 小規模テスト

```sh
cargo test --manifest-path apriori_window_1d/Cargo.toml --locked
cargo test --manifest-path apriori_window_md/Cargo.toml --locked
cargo test --manifest-path apriori_window_md/Cargo.toml --locked --features window-metrics candidate_path_no_stride_evaluates_every_start
cargo build --manifest-path apriori_window_1d/Cargo.toml --locked --bin ablation_worker
cargo build --manifest-path apriori_window_1d/Cargo.toml --locked --bin ablation_worker --features window-metrics --target-dir apriori_window_1d/target/metrics
python3 -m pytest apriori_window_md/python/tests -q --tb=short
```

## 上限なしの独立正解計算

`python/exact_reference.py` は提案手法の出力やRust区間計算を利用しない。

1. 単一アイテムごとの出現トランザクションID集合を構築する。
2. 辞書順の深さ優先探索でID集合を交差し、共起パターンを列挙する。
3. 全入力での出現数がθ未満なら、そのパターンとすべての拡張を省く。
4. 残るパターンの各出現を含む全非負開始点に直接1を足し、窓頻度を得る。
5. 密集開始点を空間開始点ごとの時間成分へ変換し、必要なら被覆セルの和集合へ展開する。

局所頻度は全入力の出現数以下なので、手順3で正解は失われない。
同じ座標でも別トランザクションは別ID。同一行の重複アイテムは一度だけ数える。
40アイテム全体の2^40個を先に生成することはない。ただし実際に大きな集合が頻出する
場合は出力自体が指数的になり得る。上限なしであって、任意規模での短時間完了を保証するものではない。
処理中の1パターン分の開始点頻度を保持し、CLI出力はパターンごとにJSONLで流す。

```sh
python3 -m apriori_window_md.python.exact_reference \
  --input events.json --window-span 20,5 --threshold 30
```

`events.json` は `[[[t,x,...],[item,...]], ...]` の整数ビン形式。
出力はpattern、spatial_start、start、end（被覆区間）のJSONL。
小規模では従来の全べき集合×全開始点の参照実装と比較し、Rustの各構成・ストリーミングにも照合する。

`run_ex1_v2.py` もGTパターンを提案手法から取得せず、この独立計算から構築して
提案手法のパターン集合を照合するよう変更した。旧ランナーの領域指標は引き続き
密集開始点集合に対するJaccardであり、出力に `region_metric_domain` を明記する。
修論の被覆セルに対するJaccardとは混同しない。修論の正式な比較には、独立した `experiments/thesis/` の統合経路を使う。

## パターン再現と区間・領域再現のパラメータ選択

`evaluation.select_best_reconstruction(trials, truth)` は宣言済みのグリッドに対して
F1最大と平均Jaccard最大を別々に選択し、全候補のスコアと両方の採用設定を返す。
同点時は宣言順の先頭。選択前の丸めはしない。各試行の設定は全評価パターンに共通。
GTなしの領域評価・設定選択はNA。

- `patterns` は比較手法自身の出力から作る。GTを予測へ混ぜない。
- `regions` は各パターンの被覆セル集合。未検出GTパターンは空集合として0点。
- 既知パターンの出現を入力する手法は `regions` だけを渡し、パターンF1は付けない。
- `block_reconstruction` はテンソルブロックのアイテム軸の全非空部分集合をパターンとし、
  そのブロックの座標セルを領域に割り当てる。GTによる絞込み、長さ制限、セルの間引きはしない。

これは同じGTに対する最良再現力の比較であり、未知データへの汎化性能評価ではない。
探索範囲と採用設定を併記する。旧ランナーのパターンF1計算からもGT単一アイテムの
予測への自動追加とGTアイテムによるフィルタを撤去した。

## 統合した新規実験

`experiments/thesis/run.py` はA〜Eの生成・独立GT・比較・分離計測をまとめる。
`config.py` にパラメータ候補、乱数シード、3反復と1回のwarmup、スレッド数、
時間・メモリ上限を固定する。正常終了、時間切れ、メモリ上限、実装未入手を分ける。
大規模比較の独立GTは `experiments/thesis/reference.py` の累積和計算、
圧縮パターン集合の厳密採点は `scoring.py` を用いる。全べき集合への展開テストと
小入力での参照計算に照合する。外部手法の出典と変換仕様は同ディレクトリの
`baselines_1d_sources.md` と `baselines_md_sources.md` に記録する。

```sh
python3 -m experiments.thesis.run --out runs/thesis-new --stages ABCDE
python3 -m experiments.thesis.report --run-dir runs/thesis-new
```

バイナリ3本の準備、依存関係、各出力の説明は
[修論README](../../paper/5_修士論文/README.md)を参照する。
初回の新規実験は `runs/thesis-20261119-fresh/` に記録済み。
ステージ終了と全試行成功は別であり、集約は `records.json` の各終了状態を使う。

実データEの再計測は `--real-timeout-seconds 3600 --real-memory-gib 32` で
1試行1時間・32 GiBを指定し、超過はタイムアウトとする。A〜Dの上限には影響しない。入力・窓幅・閾値・
最大パターン長無制限・計時区間・warmupと反復数は変更せず、新しいrunへ保存する。
`--after-run-dir <先行run>` を指定すると全ステージの終了を待ってから開始する。
先行runが中断・不正な状態の場合は開始しない。待機状態を `queue.json` に記録する。
資源制限による打切り時の `wall_seconds` を採掘完了の `algorithm_seconds` と混同しない。

集計は `experiments.thesis.report --run-dir <初回run> --real-run-dir <E再計測run>`。
E全体を指定された再計測へ置換し、旧Eの成功試行による補完は行わない。
入力ハッシュ、窓幅・閾値、計測バイナリ、反復数、計測規約、ハードウェアを照合し、
E専用の時間・メモリ上限と各ステージの出典を保存する。
実行中に上限を変更した場合は `resource_policy_changes.json` と元の設定を保存する。
変更前に完了し新上限以内だった試行は元の測定値を保持する。変更時点ですでに
新上限を超えていた試行はタイムアウトとし、実際の経過時間を新上限の秒数で上書きしない。

Dの `emitted_at` は出力を確定させたwatermark値である。CLIは後続ビン到着から
過去の受信完了を確認するため、実際の通知到着時刻や壁時計時刻を表さない。
通常確定の追加遅延とEOF出力割合を別に報告する。
