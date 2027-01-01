# 実装ログ

## 2027-01-01 パッケージ統合

共通処理・1D・MD・Laggedを `apriori_window/` に統合した。
新しい入口・API対応表は [統合構成](../../../docs/decisions/implementation-layout.md)、
検証は [統合記録](../../../docs/maintenance/package-integration-20270101.md) を参照。
以下の過去の実装記録・計測結果は当時の構成に対応する。

## 2026-12-03 — 現行定義の4実験構成とアブレーションの補完

- `no-interval-no-skip`をPythonからRustへ追加。通常前処理と区間制限を省き、
  各開始点を個別に評価する。全構成共通の候補単位の親存在検査は維持する。
- 独立参照との一致に加え、通常前処理・ストライド処理が呼ばれないことと、
  `start_evaluations == candidate_starts`を検証した。
- 新releaseビルドは`runs/iccde-v2-build/`。過去の`runs/taimma-build/`は維持。
  release workerテストの参照先を分離し、環境変数`APRIORI_EXPERIMENT_BUILD`で指定可能にした。
- EX-1の窓外後件・Wを超えるラグ・分断区間のケースを更新。
  新runは49,322ケース・739,830構成照合・131,216共起照合で不一致0。
- 合成入力の植込みラグ指定を追加。既定の5配置は変更前と同一。
  EX-2・3は専用設定・runner・集計へ分離し、旧測定の数値を転用しない。
- POERMHの標準出力を取得する薄いJava呼出しを追加。原アルゴリズムは無改変。
  CP-growth原実装は取得できず、指定パターンの論文定義からの計算と明記。
- Python 429テスト、Rust Pair 54（metrics有効）・1D 20・MD 28テスト、strict Clippy通過。
  非推奨警告2件は従来のPython依存ライブラリ由来。
- 実験範囲はEX-1〜3。EX-4・CASASはユーザー指示で保留。
  [実行結果・状態](../../../paper/3_ICCDE2027/doc/v2_execution.md)を正本とする。

## 2026-12-01 — 前件のみの窓内計数とラグ出現位置列へのScan Stride Skipping

ユーザー採用の定義変更。窓内に要求するのは前件tだけで、後件uは観測系列内の
指定ラグ範囲に存在すればよい。同じtは1回、複数tによるu共有・同時集合・自己遷移は維持。
意味論の記録名を `antecedent-window-v2` とし、旧実装は `2f994f8` で確認できる。

- Pythonでラグ条件を満たす前件の位置列を作り、通常の余剰・不足スキップを適用。
  Python単独83件の通過後、Rustへ同じ処理を移植した。
- Wとラグを結び付けていた上限・早期終了・閾値上界を修正。W=0やg_min>Wも扱う。
  左辺と部分パターンの区間枝刈りを維持し、候補区間の隙間はスキップで埋めない。
- Start-scanと比較API、外部候補の区間抽出も同じ支持度へ変更。
  固定ラグタグ還元の窓幅はWのまま。POERMH workerの候補ラグをWで切らない。
  実験runnerやJava候補生成との再評価にはまだ着手していない。
- 1Dの通常前処理は既存カーネルを利用。Pair内のラグスキップは同じ移動規則を用い、
  W=0とラグ段階の計数を別に処理する。`stride_evaluations`、`stride_skipped_starts`を追加。
  旧端点カウンタは互換性のため保持するが現行実装では0。
- 正当性検証：Pair Rust **53件**（通常・all-featuresとも。単体9、固定16、通常3、範囲22、doc-test 3）、
  Pair Python **116件**（独立参照、各比較構成、Rust CLI一致を含む）、strict Clippy、rustfmt通過。
  既存1D Rust **20件**、MD Rust **28件**、MD/修論Python **291件**も通過。
  Python依存ライブラリ由来の既存DeprecationWarning 2件のみ。
- 日本語論文を新定義・還元・枝刈り・スキップ・完全性・計算量に合わせ、説明図を新規作成。
  旧日本語実験章は保存し、旧性能値・検証件数・事例を現行の実証から外した。
  日本語PDFは8ページ、全ページを目視確認。英語・Wordは指示待ちで変更なし。
- **実験は未実施**。凍結run・測定値・実験レジストリを変更していない。
  本項の件数は開発時の正当性テストであり、新しいEX-1の実験件数ではない。


## 2026-11-30 — ICCDEの同一課題比較器とEX-1・EX-2実行設備

- PythonにWindow-Apriori，Global-Match + Localize，固定ラグのタグ還元を追加し，
  独立参照と照合する7テストの通過後にRustへ移植した。
- Rust比較器はFullと同じ同時位置列キャッシュを使う。Window-Aprioriは窓ごとの
  支持度を二ポインタで検査しθ到達で打ち切る。Global側は局所非密集の親も
  全体支持度がθ以上なら拡張し，最初の後件を局所化に再利用する。
  既存Fullの探索・枝刈り・出力定義は変更していない。
- `iccde_worker --check`で全構成をJSONLストリームで検証し，EX-2は新しい
  workerプロセスで計時する。入力・バイナリ・ソースを凍結し，全出力を照合・保存する。
- EX-1は49,318条件，871,276ペア出力比較，163,900ラグ0比較で不一致0。
  EX-2の設定・予備測定からの選定は[確定プロトコル](../../../paper/3_ICCDE2027/doc/ex12_protocol.md)。
- 検証：Pair Rust 48件（通常／all-featuresとも；単体6・固定16・通常3・範囲20・doc-test 3），
  Pair Python 104件，ICCDE設備5件，既存TAIMMA設備8件，既存MD・修論Python 291件。
  Python合計408件通過。既存の依存ライブラリ警告2件のみ。
  1D Rust 21件，MD Rust 28件通過。Pairのstrict Clippyとrustfmtも通過。

## 2026-11-30 — 測定監査と再測定選定

- コンパイル負荷とホスト時計の不連続を、保存時刻に基づいて検出し、対象55計時試行を再測定した。元試行・選定理由を保存する。
- 完全出力・入力統計・計数の整合性・パラメータ単調性・サイズ別生成候補数を監査し、主測定1,580試行の監査を通過した。
- 選定・置換・seed別集計のテスト3件を追加し、実験設備のPythonテストは合計8件通過。
- 集計と解釈は [実験結果（Git保存版）](https://github.com/kanatakayasu/Multi-Dimensional-Apriori-Window/blob/2a236d8/paper/TAIMMA2027/doc/ex34_results.md) に記録。投稿先はICCDE 2027へ変更し、凍結済みrun IDは維持する。

## 2026-11-29 — TAIMMAの正確なアブレーション・性能測定設備

- PythonにFull / Left-only / Parent-only / No-interval / Start-scanを追加し、
  独立総当たりとの97テストを確認してRustの共通探索エンジンへ移植した。
  Parent-only / No-intervalは通常前処理も初期左辺・拡張の制限も省く。
  全構成で有向親の存在検査・同時集合・前件時刻単位の計数を維持する。
- 通常前処理はNaive / Stride-only / Pruning-only / Fullを選べる。
  Start-scanは最初の後件を保ち、許容窓開始位置ごとに二分探索で支持度を求める。
- `taimma_worker`、featureで除外できる固定整数カウンタ、合成生成器、直列runner、
  出力の完全一致検査、反復・seed別の集計と図を追加した。
  詳細は [experiments.md](experiments.md)。既存CLIはdefault-runを明示して維持した。

### 検証結果

| 対象 | 結果 |
|---|---|
| Pair Rust | 44 passed（単体2・固定16・通常3・範囲20・doc-test 3）、通常／計数featureの両方 |
| Pair Python | 97 passed |
| 実験設備Python | 5 passed。計時用・計数用release workerの5構成を独立Python参照と照合 |
| 既存1D Rust | 21 passed（all-features、doc-testを含む） |
| 既存MD Rust | 28 passed（doc-testを含む） |
| 既存Python（MD・修論） | 291 passed、既存依存ライブラリの非推奨警告2件 |
| Pair Clippy | `--all-targets --all-features --locked -- -D warnings` 通過 |

通常前処理の全集合・区間と最終有向出力の両方を確認する。
空出力を許し、出力被覆の末尾超過・密集開始位置の隙間もそのまま照合する。
性能数値はこの検証件数から推測せず、各runの報告に保存する。

## 2026-11-28 — 通常AWの左辺前処理・二段階枝刈り・ラグ0共起

- 変更ファイル：`src/ordinary.rs`（追加）、`src/range.rs`・`src/lib.rs`・`src/main.rs`、
  `python/ordinary_prototype.py`（追加）、Python固定/範囲・共通型・参照・CLI、
  Rust/Python各テスト、README・設計書・ルート案内。
- 元のバスケット列・W・θで通常Apriori-Windowを先に実行し、左辺集合ごとの
  密集窓開始区間を保存する。Rustは既存1DのFullを再利用する。
- 全ての矢印候補を左辺全体の通常密集区間へ制限し、拡張候補では直前サイズの
  両側非空な親の密集区間とも交差する。右辺に通常のθ頻度は要求しない。
- 固定ラグAPIも同じ二段階エンジンを使う。正のラグのAPI・JSON形式・既定ラグ1を維持。
- 開始時刻ごとに1回数える定義を維持。`A,A,B,B` の例は2回。両時点は窓内に含める。
- ラグ0を許容。CLIの `0..0` / `--lag 0` は通常共起集合を重複なく返す。
  `0..k`（k>0）は集合ペア。型付きペアAPIは0でも左右を保持し、共起用APIを別途提供する。
- Pythonの非CLIテスト59件を先に通過させ、Rustへ移植した。

### 検証結果

| 対象 | 結果 |
|---|---|
| Pair Rust | 42 passed（単体2・固定16・通常3・範囲18・doc-test 3；前回33） |
| Pair Python | 92 passed（前回75） |
| 既存1D Rust | 13 passed |
| 既存MD Rust | 28 passed |
| 既存Python（MD・修論） | 272 passed |
| Pair Clippy | `--all-targets --all-features --locked -- -D warnings` 通過 |
| Pair rustfmt | `--check` 通過 |

長さ0〜3・2アイテムの全系列を、ラグ0・混合範囲も含めて独立総当たりと照合。
通常共起は直接窓計数およびラグ0ペアの和集合化との一致を検証した。
非密集左辺がラグ評価へ進まないこと、左辺全体と親で区間が狭まること、
共有された稀な右辺を落とさないことも検証した。Rust/Python CLI・独立参照の一致と、
共起の単体出力・サイズ上限・不正入力時のファイル保持も確認した。
既存Pythonの`esda`から以前と同じ非推奨警告2件が出たが、失敗はない。

実行コマンドは下記の範囲ラグ追加時と同じ一式。実データの速度比較は未実施であり、
前処理の計算・保存コストを含む性能評価は今後の実験対象とする。

## 2026-11-28 — 範囲ラグ・開始時刻単位の計数を追加

- 変更ファイル：`src/range.rs`（追加）、`src/lib.rs`・`src/main.rs`、
  `python/range_prototype.py`（追加）、Pythonの共通型・独立参照・CLI、
  `tests/range_exactness.rs`・`python/tests/test_range.py`（追加）、CLI照合テスト、
  `examples/lag_range.txt`、クレートのREADME・設計書・Cargo説明、ルートの案内。
- 共通の閉ラグ範囲 `min_lag..max_lag` のどこかで後続集合が同時に成立すれば、
  開始時刻ごとに1回数える。複数の開始が同じ終了時刻を共有することは許す。
- 同時集合の出現列を交差してから最初の終了時刻を求め、寄与区間 `[e-W,t]` の
  端点を走査する。部分パターンの密集開始点成分で候補区間を制限する。
- 両側が非空の部分パターンだけでAprioriを行う。右側単体の回数による枝刈りや、
  親の最初の終了時刻だけを交差する処理は使わない。
- `RangeParameters` / `find_dense_pairs_in_range` / `DenseRangePair` と
  CLIの `--min-lag` / `--max-lag` を追加。固定ラグAPI・JSON・既定値1は維持。
  範囲モードのJSONは `lag` の代わりに `min_lag`・`max_lag` を持つ。
- Pythonの固定・範囲テスト50件を先に通過させてからRustへ移植した。

### 検証結果

| 対象 | 結果 |
|---|---|
| Pair Rust | 33 passed（固定16・範囲15・doc-test 2；前回17） |
| Pair Python | 75 passed（前回36） |
| 既存1D Rust | 13 passed |
| 既存MD Rust | 28 passed |
| 既存Python（MD・修論） | 272 passed |
| Pair Clippy | `--all-targets --all-features --locked -- -D warnings` 通過 |
| Pair rustfmt | `--check` 通過 |

実行コマンド：

```sh
python3 -m pytest apriori_window/python/lagged/tests/test_pair.py apriori_window/python/lagged/tests/test_range.py -q
RAYON_NUM_THREADS=2 cargo test --manifest-path apriori_window/Cargo.toml --locked
python3 -m pytest apriori_window/python/lagged/tests -q
cargo clippy --manifest-path apriori_window/Cargo.toml --all-targets --all-features --locked -- -D warnings
cargo fmt --manifest-path apriori_window/Cargo.toml -- --check
cargo test --manifest-path apriori_window/Cargo.toml --locked
cargo test --manifest-path apriori_window/Cargo.toml --locked
python3 -m pytest apriori_window/python/multidim/tests experiments/thesis/tests -q
```

範囲版では長さ0〜3・2アイテムの全系列を、6通りのラグ範囲、4通りの窓幅、
3通りの閾値で照合した。Rust・Pythonそれぞれ140本の4アイテム乱数系列、
Rust CLIと独立Python参照の間で100本の乱数系列を追加照合した。
ラグ範囲の両端が同じ場合は、既存固定ラグ版ともパターン・区間を照合した。
範囲の上限が整数最大値の入力、CLIの片側だけの指定・固定ラグとの衝突、
エラー時に既存出力ファイルを壊さないことも検証した。

既存Pythonの`esda`から、以前と同じ非推奨警告2件が出たが失敗はない。
範囲版は端点走査を使用し、固定ラグ用Scan Stride Skippingの性能をそのまま
主張しない。実データでの性能比較・ストリーミング・ラグ範囲の自動選択は未実施。

## 2026-11-28 — 0/1の出現定義と自己遷移の扱いを確認

- 各時刻・各アイテムを存在の0/1で表し、条件を満たす開始位置ごとに1回数える。
- 両時点が窓に含まれる出現を合計し、閾値と比較する。イベント件数は加算しない。
- `A→A` や左右の共通アイテムを許可する。
- README・設計書に合意を記録。実装は既にこの動作であるためコード変更なし。
  文書のみの更新につきテストは再実行していない。下記の検証結果はそのまま有効。

## 2026-11-28 — 固定ラグ・2時点の集合ペアの初版

- 変更ファイル：新規 `apriori_window_pair/`（Rust API / CLI、Pythonプロトタイプ、
  独立参照、テスト、サンプル、仕様書）、ルート `README.md`・`CLAUDE.md` の案内。
- パターンは非空集合 `X(t) → Y(t+lag)`。既定ラグ1、ラグは実行ごとに固定。
  左右の集合の要素数に既定上限を設けず、同じアイテムが左右に現れることも許す。
- 左右タグ付きバスケットに還元し、窓幅を `W-lag` にすることで両時点の窓内包含を
  保証する。Rustは既存1D版のFullを呼ぶ。元の1D・MDアルゴリズムは変更していない。
- `W=lag` は1D APIが受け付けない幅0になるため、新クレート内の位置列交差と
  連続成分化で処理する。閾値2以上は不可能なので空出力。
- JSONLは左右集合・ラグ・密集開始点成分・元の窓の被覆を保持する。
  空行を位置として残し、被覆は入力末尾で切らず、開始点の隙間も保持する。

### 検証結果

| 対象 | 結果 |
|---|---|
| 新規Rust | 17 passed（統合16、doc-test 1；新規追加のため前回0） |
| 既存1D Rust | 13 passed |
| 既存MD Rust | 28 passed |
| Python全体 | 308 passed（新規36、既存272） |
| 新規Rust Clippy | `--all-targets --all-features --locked -- -D warnings` 通過 |
| 新規Rust rustfmt | `--check` 通過 |

実行コマンド：

```sh
RAYON_NUM_THREADS=2 cargo test --manifest-path apriori_window/Cargo.toml --locked
cargo test --manifest-path apriori_window/Cargo.toml --locked
cargo test --manifest-path apriori_window/Cargo.toml --locked
python3 -m pytest apriori_window/python/lagged/tests apriori_window/python/multidim/tests experiments/thesis/tests -q
cargo clippy --manifest-path apriori_window/Cargo.toml --all-targets --all-features --locked -- -D warnings
cargo fmt --manifest-path apriori_window/Cargo.toml -- --check
```

Pythonプロトタイプを先に作成し、独立参照との27テストを通過させてからRustへ移植。
その後、CLI一致検証9ケースを加えた。長さ0〜3・2アイテムの全バスケット列を、
複数の窓幅・ラグ・閾値で総当たり照合した。Pythonではさらに100本の乱数系列、
Rust CLIとPython独立参照の間では60本の乱数系列を、固定シードで比較した。
同一入力をPython CLIのプロトタイプ・参照モードにも渡し、JSONLを比較した。

既存PythonのLISA検証で依存ライブラリ`esda`から非推奨警告が2件出たが、失敗はない。

### 制約と次に定義が必要な拡張

1位置1バスケットのバッチ処理である。同じ位置の複数イベントの全組合せ、
ラグ範囲の統合、逐次入力は今回の定義には含めない。これらを追加する場合は
出現の単位・枝刈り・確定条件の再検討が必要。詳細はREADMEと`design.md`に記載。
実データでの性能や新規性の評価はまだ行っていない。
# 2026-11-30: external candidate localization

Added Python `comparators.localize_candidates` and the matching Rust API.
They canonicalize external pairs and use original simultaneous postings and
window containment for exact localization, without adding missing candidates.
The separate `poermh_worker` invokes the unchanged native SPMF POERMH through
an explicit-timestamp Java adapter. Both localizers agree with the independent
EX-1 oracle for all 49,318 cases; the native candidate superset has no misses.
The check includes zero lag via time/side tags, shared sides, self-transitions,
empty times, rare shared consequents, and extreme signed-64-bit item IDs.
Python adds six focused tests, Rust adds one; Rust default tests and strict
all-feature Clippy pass. Full's search and the original EX-1--4 runs are unchanged.

## 2026-12-03 — コミット前の整理・日英原稿同期・回帰検証

- `tools/scripts/iccde_ex23_figs.py`に日英ラベルを集約し、同じ測定値・描画設定から図を生成する。
  日本語が既定、英語は`--language eng`で明示する。英語TeXは日本語の累積修正とEX-2・EX-3を反映した。
- `experiments/taimma/runner.py`のシャッフル比較を任意化し、現行の4配置設定でも入力準備が成立するよう修正。
  シャッフルを含む設定では従来どおり周辺頻度の完全一致を検査する。省略・不一致の回帰テスト2件を追加。
- 未使用のLagged説明図・中間スケール図を削除。測定元、凍結run、保存稿が使う資源、Wordは維持した。
  今回は実験を再実行していない。
- Rust: 1D 20件、MD 28件、Pair 53件、Pair experiment-metrics 54件が全合格。Pair rustfmtも合格。
- Python: MD・修論・Pair・TAIMMA/ICCDE実験の全454件が合格。新しいrelease workerを`/tmp`へビルドして使用。
  外部依存esdaのDeprecationWarning 2件のみ。既存の凍結バイナリは上書きしていない。
- 日英PDFは日本語10ページ・英語11ページ。未定義参照・欠字・はみ出しなし。
  記録は`paper/3_ICCDE2027/doc/bilingual_sync_20261203_checks.json`を参照。

## 2026-12-03 — EX-4を現行定義で再実行

- Rust採掘本体は変更せず、`experiments/iccde/casas_report.py`の支持度曲線と直接列挙を前件のみの窓内計数へ更新。
- `casas.py`に現行定義の確認、入力・バイナリ凍結と完了記録を追加。旧定義のrunを誤って再集計しない。
- 窓外後件・Wより長いラグ・ランダムな小規模列の回帰を追加。関連Python 40テスト合格。
- 予備18試行、本測定18条件×5回＝90試行が全完了。18条件の完全出力反復一致、
  条件ごと1例の18曲線と選定12例の順逆24曲線を独立計数と照合した。
- `iccde-20261203-ex4-v2`に保存し、台帳へ登録。日本語EX-4とFig. 5、アブストへ反映。
  英語・Wordは変更なし。結果は`paper/3_ICCDE2027/doc/ex4_results.md`。

## 2026-12-04 — ICCDE日英同期とコミット前検証

- EX-4の簡素化した本文・図、Fig. 2〜4の最終サイズ、アブスト、結論を英語TeXへ同期した。
- 日英共通の実データ図生成に言語選択を追加し、同じ凍結入力・代表例・表示期間を使用する。
  採掘実験は再実行せず、Word成果物と測定レポートも保持した。
- Python 449件、Rust all-featuresの1D 21件・MD 29件・Pair 54件が合格。
  MD内の子プロセスによる1件の再実行は重複計上しない。Pythonの外部依存esdaによる警告2件のみ。
- 日本語11ページ・英語13ページ。日英とも未定義参照・欠字・はみ出しなし、19引用が同順序で対応する。
  最新の同期基準は`paper/3_ICCDE2027/doc/bilingual_sync_20261204_checks.json`。

## 2026-12-04 — EX-1のF1・時間被覆Jaccard・共通Rust実装の計時

- `iccde_local_worker.rs`に、FullとSSPMTW/G-LSPの単記号入力用の比較実装を追加。
  既存のFull採掘本体は変更していない。G-LSPの単記号検索は出現位置列・累積数を使い、
  汎用LP-treeや著者実装の再現とは区別する。SSPMTWは初期窓の前方拡張と区間限定を保持する。
- 独立Pythonの全期間出力・整数計数・F1/Jaccard選択、共通Rust実行器、凍結・監査を追加。
  仕様は`paper/3_ICCDE2027/doc/ex1_native_cost_implementation.md`、結果は`doc/ex1_interval_results.md`。
- `iccde-20261204-local-interval-cost-v1`で40入力・88,000設定・600計時試行が完了。
  各計時プロセスはK=884回を平均し、索引・出力を毎回再構築する。前処理込みで計時する。
  入力・設定・ソース・バイナリ・整数計数・全出力・全グリッド・時間/CPU/RSS・計数を保存した。
- 9,640件のRust/Python照合、全設定の再選択・指標照合、全600計時出力の監査が合格。
  Fullは独立正解の全パターン・全密集開始点区間と一致。主条件の平均F1/Jaccardは
  Full 1/1、G-LSP 0.577129/0.594664、SSPMTW 0.958333/0.636911。
  G-LSPへの回数制約追加と確信度無効化、SSPMTWの自己遷移除外・minwin・計数解釈も診断した。
- 小規模・共通記号入力ではFullが最速ではなかった。採掘平均はFull 0.051077 ms、
  G-LSP 0.015968 ms、SSPMTW 0.006983 ms。出力条件と実装の限定を明記して日本語本文へ掲載。
- 実行前検証：Python 479件が合格（既存外部依存の非推奨警告2件）。
  Pair・1D・MDのRustテスト、新workerの4単体テスト、全feature Clippyも合格。
  実行後はCSV台帳の新規行の改行を既存LFへ合わせ、実行器のwriterにもLFを指定した。
  この改行修正は採掘・計時を変更せず、凍結ソースは保持した。
- `gen_figs.py --iccde-ex1-report`で監査済み結果から日本語ヒートマップ・コスト表を生成。
  EX-1本文・アブスト・結論を更新し、日本語PDFを12ページでコンパイル。
  未定義参照・欠字・はみ出しはなく、図表配置と数値を照合した。
  英語・Wordは更新せず、EX-2・EX-3・EX-4は再実行していない。

## 2026-12-04 — EX-1のコスト比較の掲載取り下げ

- ユーザーの追加指示により、日本語EX-1のコスト比較の段落・表と結論の言及を削除した。
  F1・時間被覆Jaccard・正解照合と診断は維持し、EX-2・EX-3の本文は変更していない。
- 関連研究から計算効率の比較を外し、抽出条件の違いと全密集区間を厳密列挙する保証に整理した。
  正確性の定理を参照し、既存手法の定義に対する誤りとは区別する。
- 採掘コード・測定記録・コスト表の生成物は保持。英語・Wordも変更していない。
  日本語コンパイルは12ページで完了し、未定義参照・欠字・はみ出しはない。
  `paper/3_ICCDE2027/doc/ex1_accuracy_only_checks.json`に掲載範囲・保存ファイルの照合を記録した。

## 2026-12-04 — EX-1の出現配置だけを変更した追加実験

- ユーザー指定の局所集中・短期反復・集中期間の不一致・全域頻出を、小規模EX-1用の植込み配置として追加。
  T=256、N=6、W=31、θ=6、背景確率0.01、ラグ2条件、seed5個は維持する。
  `four_profile_inputs.py`で生成し、`four_profile_run.py`から既存の採掘・評価経路を利用する。
- 採掘Rustコードとバイナリは変更しない。共通評価器に入力元を明示する引数を追加し、
  監査・図生成をコストなしの結果にも対応させた。古いrunの凍結記録は保持する。
- `iccde-20261204-ex1-four-profiles-v1`で40入力・88,000設定が完了。
  Rust/Pythonの全区間・整数計数9,640件と全設定の再集計が一致し、監査が合格。
  全入力が非空正解で、Fullは全パターン・全密集開始点区間まで直接列挙と一致した。
- 主条件の平均F1/JaccardはFull 1/1、G-LSP 0.487638/0.607032、SSPMTW 0.920000/0.638995。
  G-LSPに最小出現数6を追加すると1/0.721849であり、原法への追加制約として併記した。
  局所集中10入力×8構成の80レコードが旧single_burstと完全に一致した。
- 新規7テストを含むICCDE回帰テスト77件が合格。原入力の再生成・符号化・正解・指標・同点・図の出典を検証した。
  新図と詳細結果はレポートへ保存し、本文の置換は行っていない。
  EX-1の反復計時・コスト比較、EX-2・EX-3の再実行は行っていない。

## 2026-12-05 — 論文・実験記録のコミット前確認

- ICCDEの日英稿を10ページへ整理し、厳密性の証明とEX-1のF1・被覆Jaccard、ラグ段階の実行時間を同期した。
  EX-1〜3の配置名を共通化し、英語の実験節見出しと結論の呼称を日本語稿に合わせた。
- Rustは1D 20件・MD 28件・Pair 57件、PythonはMD・修論・Pair・ICCDEの486件が成功。
  Pythonの外部依存esdaによる非推奨警告2件以外に失敗なし。日英のコンパイルも成功した。
- 4配置EX-3は完了済み130試行から再開して継続中。Git作業で測定用ソース・凍結バイナリを変更していない。
  `paper/3_ICCDE2027/doc/git_checks_20261205.json`に今回の確認結果を保存した。
