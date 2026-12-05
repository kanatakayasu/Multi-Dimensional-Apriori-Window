# CLAUDE.md — apriori-window-C

## 0. リポジトリ概要

スライディングウィンドウを用いた密集アイテムセット区間の厳密列挙アルゴリズム群。
3つのクレートと，AROB・DSAA・修士論文の原稿、およびICCDE（旧投稿先TAIMMA）の投稿準備資料で構成される。

| クレート | 説明 | 対応論文 |
|---------|------|---------|
| `apriori_window_1d/` | 1次元（時系列）ストリーミング対応 | AROB 2027 |
| `apriori_window_md/` | 多次元（時空間）バッチ処理と時間順入力のストリーミング処理 | DSAA 2026・修士論文 |
| `apriori_window_pair/` | 固定ラグ・範囲ラグの2時点集合ペアと密集区間 | ICCDE 2027 検討用（旧TAIMMA） |

`apriori_window_md` と `apriori_window_pair` は `apriori_window_1d` をライブラリ依存として使用する。

---

## 1. ディレクトリ構成

```
apriori_window_1d/          ← 1D アルゴリズム（AROB 2027 用）
  src/
    lib.rs, apriori.rs, interval.rs, io.rs, util.rs
    metrics.rs              ← 計数専用featureの窓評価回数
    main.rs                 ← CLI エントリポイント
    bin/
      streaming_benchmark.rs  ← 状態保持型 Δ-Step Streaming ベンチマーク
      aw_stream.rs            ← 逐次入力・確定区間JSONL出力
      arob_worker.rs          ← AROB各条件の独立プロセス計測
      ablation_worker.rs      ← 個別プロセスでの実験C計測
  tests/                    ← 枝刈り・計数の検証

apriori_window_md/          ← 多次元アルゴリズム（DSAA・修論）
  src/
    lib.rs, grid_nd.rs, md_apriori.rs, util.rs
    streaming.rs, window.rs ← watermark処理・窓幅の変換
    bin/
      md_pipeline.rs        ← gen / run サブコマンド
      md_stream.rs          ← 逐次入力・確定区間JSONL出力
      thesis_worker.rs      ← 修論のバッチ/ストリーミング計測
  python/                   ← 独立GT・Pythonプロトタイプ・評価規約
  tests/, doc/              ← 検証・API/評価の説明

apriori_window_pair/        ← 固定ラグ・範囲ラグの2時点集合ペア
  src/                     ← ordinary.rsの通常AW前処理・range.rsの左辺枝刈り/出現列ストライドスキップ・CLI
  python/                  ← プロトタイプ・独立GT・CLI一致検証
  tests/, doc/, examples/  ← 正当性検証・仕様・サンプル入力

dataset/
  casas/                    ← CASAS スマートホームデータ（AROB 2027）
    preprocess_casas.py, hh113_*.txt, mv001_*.txt, settings_*.json
  chicago_crime/            ← シカゴ犯罪データ（DSAA 2026）
  nyc_311/                  ← NYC 311 データ（DSAA 2026）
  nyc_crime/                ← NYC 犯罪データ（DSAA 2026）
  usgs_earthquake/          ← USGS 地震データ（DSAA 2026）

experiments/                ← ICCDE・AROB・DSAA・修論の実験と記録（README.md参照）
  data/                     ← 前処理済み TSV データ
  figures/                  ← 論文図表・生成スクリプト
  preprocess/               ← 前処理スクリプト
  results/                  ← 実験結果（ex1_v2, ex2_extended, ex3 等）
  run/                      ← 実験実行スクリプト
  third_party/              ← 比較手法（catchcore, dcube, mzoom）
  iccde/, taimma/            ← ラグ実験・比較・監査・集計と継承基盤
  common.py                 ← ファイルハッシュ・JSON保存・標本統計
  archive/                  ← 現行稿では使わない旧自動更新処理
  thesis/                   ← 修論A〜Eの新規実験・比較手法・再計測
  reports/                  ← 再計測したデータ統計など

paper/
  AROB2027/                 ← AROB 2027（eng/・jpn/・doc/）
  DSAA/                     ← DSAA 2026（eng/・jpn/・Presentation/）
  TAIMMA2027/               ← 移行前のLNCS原稿・公式テンプレートの保管
  ICCDE2027/                ← 現行ACM形式の英日原稿・実験設計・投稿要件・公式テンプレート
  高安奏多/                 ← 修士論文（main.tex・sec/・master.bib）
  高橋/                     ← 高橋氏の修論資料・テンプレート元
  research/                 ← 文献調査・ギャップ分析

runs/                      ← 新規実験の試行ログ・出力（gitignored）
```

---

## 2. ビルド・テスト

```sh
# 以下はすべてリポジトリルートで実行
# 1D クレート
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked
cargo test --manifest-path apriori_window_1d/Cargo.toml --locked

# 多次元クレート
cargo build --manifest-path apriori_window_md/Cargo.toml --release --locked
cargo test --manifest-path apriori_window_md/Cargo.toml --locked

# 固定ラグ・範囲ラグの集合ペア
cargo test --manifest-path apriori_window_pair/Cargo.toml --locked
python3 -m pytest apriori_window_pair/python/tests -q

# 1D 逐次入力・確定区間JSONL（INPUT W THRESHOLD DELTA MAX_LENGTH）
cargo run --manifest-path apriori_window_1d/Cargo.toml --release --bin aw_stream -- \
  dataset/casas/hh113_0.25h.txt 24 14 24 4

# AROB再測定（26条件×5回）
python3 experiments/run/arob_remeasure.py --run-id arob-new-run

# 多次元パイプライン
apriori_window_md/target/release/md_pipeline run \
  --input experiments/data/<input.tsv> \
  --n-dims 3 --window-span 24,4,4 --threshold 15

# Python参照実装・修論評価を検証
python3 -m pytest apriori_window_md/python/tests experiments/thesis/tests -q
```

論文の閉区間幅 `W` とMD APIのビン数 `B=W+1` を区別する。
`--window-span` はW，既存の `--window` はBを指定する。

Pairは2026-12-01に「前件だけが窓内」の定義へ改訂し、ラグ条件を満たす前件の
出現位置列にScan Stride Skippingを適用する。固定・範囲ラグともWより長いラグを許す。
最新テストは `apriori_window_pair/doc/impl_log.md` を参照。
以前のICCDE EX-1〜5・POERMH測定は両時点窓内条件の凍結記録で、現行定義の結果ではない。
現行稿はEX-1〜3の3配置（局所集中・短期反復・集中期間の不一致）を日英・Wordに反映済み。
掲載範囲、元run、再現手順、提出用PDFの区別は `paper/ICCDE2027/README.md` を参照する。
全域頻出・EX-4実データの測定記録は保持し、現行稿には掲載しない。
以後は日本語先行とし、追加の英語・Word同期にはそれぞれ明示指示を待つ。
実験APIの現行仕様と旧runの区別は `apriori_window_pair/doc/experiments.md` に記載。
範囲版は `--min-lag` と `--max-lag` を併記し、`--lag` と併用しない。
固定・範囲とも元の通常AW密集区間で左辺を枝刈りする。右辺の通常密集は要求しない。
CLIの `0..0` / `--lag 0` は重複のない共起集合、`0..k`（k>0）は集合ペアを返す。
計数規約・回帰検証の記録は `apriori_window_pair/doc/impl_log.md` を参照。

---

## 3. 論文トラック別メモ

### AROB 2027（1D ストリーミング）

- **アブスト締め切り**: 2026-10-28
- **タイトル**: Streaming Apriori-Window: Mining Dense Patterns from Streaming Data for Autonomous Agent Monitoring
- **実験**:
  - EX-1: Δパラメータ感度・逐次／バッチ出力一致
  - EX-2: バッチ処理のスケーラビリティ
  - EX-3: アブレーション（Naive / Stride-only / Pruning-only / Full）
  - EX-4: CASAS 実データ適用・逐次／バッチ出力一致（hh113, mv001）
- **主要ファイル**: `apriori_window_1d/`, `dataset/casas/`, `paper/AROB2027/`

- **現行run**: `arob-20261128-streaming-v1`。設定・生ログ・反復変動は `experiments/reports/arob-20261128-streaming-v1/summary.md` を参照。
- **逐次API**: `apriori_window_1d/doc/streaming.md`。閉区間窓 `[l,l+W]`、境界W行と未完了成分を保持し、EOFを明示する。
- **再現手順**: `paper/reproducibility_appendix/arob2027.md`。

> **論文ポジショニング（AGENTS.mdに準拠）**:
> Apriori-Windowの予備研究 arxiv:2604.24122 を `\cite{takayasu2025arxiv}` で引用し、
> 確定出力保証を持つ状態保持型ストリーミングとその検証を本稿の拡張として説明する。

### DSAA 2026（多次元バッチ）

- **タイトル**: Multi-Dimensional Apriori-Window: Exact Mining of Dense Itemset Regions over Arbitrary Dimensions
- **実験**: `experiments/run/` 配下のスクリプトで再現可能
- **主要ファイル**: `apriori_window_md/`, `experiments/`, `paper/DSAA/eng/`

### 修士論文（多次元バッチを基本設定）

- **原稿**: `paper/高安奏多/`。実験方法・結果はA，B，C，D，Eの順。
- **実験A**: 厳密解のパターン復元と区間・領域復元を分けて比較。
- **実験B**: 規模・次元等の計算性能。次元比較の設計変更は保留。
- **実験C**: 高速化機構のアブレーション。計時と計数は別ビルド。
- **実験D**: ストリーミングという特殊ケースの出力一致・遅延・資源使用。
- **実験E**: 多次元実データ。入力ハッシュと実数は `experiments/reports/thesis_metadata.json`。
- 修論の実験経路では最大パターン長を指定しない。過去の結果は転記せず，新規runの記録に基づく。
- 実行手順は `paper/高安奏多/README.md`，定義は `apriori_window_md/doc/evaluation.md` と `streaming.md`。

---

## 4. 設計原則

- `apriori_window_md` は `apriori_window_1d` をライブラリとして依存する（`path = "../apriori_window_1d"`）
- 両クレートとも `cargo test` が全 pass であること
- 最小差分の原則: 要求された変更のみ行い、関係のないコードには触れない
- APIキー・認証情報をコミットしない

---

## 5. Git ワークフロー

- 作業ブランチ: `dev_takayasu`（AGENTS.md準拠）。PRのターゲットは `main`。
- コミット粒度: 1コミット1意図

## 6. 共通処理と検証

- MDの `util` 公開APIは1Dの実装を再エクスポートする。ラグ版も1Dを利用する。
- 実験の共通I/Oは `experiments/common.py`。旧 `experiments.thesis.runtime` のAPIは維持する。
- 新規実験のソース凍結には共通モジュールも含める。過去の凍結結果は変更しない。
- ルートで `make test` により3クレートと全Pythonスイートを実行できる。
- 構成変更・検証記録: `docs/maintenance/repository-refactor-20261205.md`。

## 7. Test Baseline

2026-12-05の実測: Rust 108 passed（1D 20、MD 31、Pair 57、doc testsを含む）。
Python 508 passed（MD・thesis・Pair・ICCDE・TAIMMA）。失敗なし。
Pythonの外部依存 `esda` から既存の非推奨警告2件あり。
