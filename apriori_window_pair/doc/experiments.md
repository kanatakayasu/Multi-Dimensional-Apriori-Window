# 実験APIの現行仕様と旧測定の再現

## 2026-12-03：現行EX-1〜4

現行の4実験構成は、EX-1＝厳密解と標準出力構造、EX-2＝アブレーション、
EX-3＝系列長のスケール、EX-4＝実データ。EX-4も追加指示により18条件・90試行で実施済み。
[EX-4の結果と再現手順](../../paper/3_ICCDE2027/doc/ex4_results.md)を参照。
実行済み結果と不足は[実行記録](../../paper/3_ICCDE2027/doc/v2_execution.md)にまとめる。
外部手法への局所化追加・計算速度比較は今回の範囲に含めない。

```sh
cargo build --release --locked --manifest-path apriori_window_pair/Cargo.toml \
  --bin taimma_worker --bin iccde_worker --target-dir runs/iccde-v2-build/timing
cargo build --release --locked --manifest-path apriori_window_pair/Cargo.toml \
  --bin taimma_worker --features experiment-metrics --target-dir runs/iccde-v2-build/metrics
python3 -m experiments.iccde.correctness \
  --config experiments/configs/iccde2027_v2_ex1.json --run-id iccde-NEW-ex1
python3 -m experiments.iccde.native_outputs --run-id iccde-NEW-structures
caffeinate -i python3 -m experiments.iccde.v2 --run-id iccde-NEW-ex23-pilot --pilot
caffeinate -i python3 -m experiments.iccde.v2 --run-id iccde-NEW-ex23
python3 -m experiments.iccde.v2_report --run-id iccde-NEW-ex23
```

`native_outputs`にはJavaと保存済みSPMF原ソースが必要。
CP-growthの項目は原実装実行ではなく、論文定義から指定パターンを計算する独立処理。
本測定は5seed×計時3回＋計数1回。全出力の一致と処理回数の恒等式を検査し、
不一致・実行エラーで停止する。タイムアウト・メモリ超過は失敗記録として残す。
`--resume`は凍結ソース・設定・バイナリ・入力の一致を要求する。
計時中にビルド・他実験・図生成を行わず、集計は主測定後に実施する。

主2×2構成は`full`、`start-scan`（No-skip）、`no-interval`、`no-interval-no-skip`。
最後の構成は通常前処理と区間制限を省き、全開始点を個別評価する。
親パターンが存在するかのApriori検査は全構成で維持する。
`left-only`・`parent-only`と、通常前処理4構成は補助比較。

以下は2026-12-01以前の記録。旧run・計測値・番号・再現コマンドをそのまま保存する。
**以下の旧ビルド先へ現行ソースを上書きビルドしないこと。**

## 2026-12-01の定義改訂

現行APIは `antecedent-window-v2`：前件のみを窓内で数え、ラグ段階でScan Stride Skippingを使う。
**現行定義での性能測定・実データ再評価は未実施。** この文書の既存run・プロトコル・数値は旧定義の記録である。
旧定義の再現には凍結ソース・バイナリを使い、現行Fullを旧Fullと同じ測定対象として扱わない。
実験runner、設定、測定記録、レジストリは今回変更・実行していない。
再開時には `experiments/iccde/` の直接支持度・ラグ上限・固定ラグ還元・監査条件・事例選択を
現行定義に合わせ、POERMH候補の完全性も再検証してから新run IDで測定する。
ライブラリ内の比較APIは現行定義へ変更済み。`poermh_worker`のラグ上限もWでは切らないが、
Java原実装との新定義での統合検証は未実施。

以下の「比較構成」「カウンタ」は現行コードを説明する。
その他の実験実行手順・凍結runの記述は旧定義の記録として保存する。


通常Apriori-Windowは提案フレームワークの構成要素として評価する。
この実験は有限系列のバッチ採掘であり、AROBの逐次処理の測定とは異なる。
2026-11-30に投稿先をICCDE 2027へ変更した。凍結したrun ID・実行ファイル名は保持する。
主測定と監査は完了。[結果と解釈](../../paper/3_ICCDE2027/doc/ex34_results.md)を参照。

## 実行

リポジトリルートで、計時用と計数用を別のtargetディレクトリにビルドする。

```sh
cargo build --release --locked --manifest-path apriori_window_pair/Cargo.toml \
  --bin taimma_worker --target-dir runs/taimma-build/timing
cargo build --release --locked --manifest-path apriori_window_pair/Cargo.toml \
  --bin taimma_worker --features experiment-metrics --target-dir runs/taimma-build/metrics
python3 experiments/run/taimma_experiments.py --run-id taimma-NEW
```

予備測定は `--pilot`。中断後は同じIDに `--resume` を付ける。
設定・ソース・凍結済みバイナリが変わっていれば再開を拒否する。
未記録の中断試行のディレクトリは退避し、完了済み試行は再実行しない。
同じIDのrunnerを同時に起動することはできない。
集計と図の再生成は `--report-only`。macOSでアイドルスリープを避ける場合は
上記コマンドを `caffeinate -i` に続けて実行できる。

測定中に別作業の負荷が入った場合は、その作業の開始・終了時刻と選定規則を先に記録する。
今回の英日原稿コンパイルは `compile_overlap.json` に記録し、重なった計時試行を
元のrunner終了後に `python3 -m experiments.taimma.remeasure <run-id>` で再測定する。
旧試行は保存し、結果の速さではなく時間の重なりだけで対象を選ぶ。
ホストの停止をまたいだ可能性がある計時試行も、保存時刻から求めた経過時間と
monotonic実行時計との差が5秒を超えるという規則で選び、同様に再測定する。
計数実行の時間はもともと主計時に使わず、出力・カウンタの一致を確認して保持する。
集計用の選択記録は `analysis_records.jsonl`、対応表は `remeasurements.json`。
独立した出力形式・計数・パラメータ単調性の監査は
`python3 -m experiments.taimma.audit <run-id>` で実行できる。

入力・全出力・試行ログ・ソースの写し・実行ファイルは `runs/<run-id>/`、
試行一覧・集計・図・ハッシュは `experiments/reports/<run-id>/` に保存する。
主測定は `experiments/registry/experiments.csv` に登録する。

## 比較構成

`experiment::mine_with_options` は通常の範囲ラグAPIと同じ探索エンジンを使う。
Python参照プロトタイプは `range_prototype.mine(..., variant="...")` で切り替える。

| Variant | 通常前処理・左辺制限 | 有向親の区間交差 | 支持度評価 |
|---|---|---|---|
| `full` | あり | あり | Scan Stride Skipping |
| `left-only` | あり | なし | Scan Stride Skipping |
| `parent-only` | なし | あり | Scan Stride Skipping |
| `no-interval` | なし | なし | Scan Stride Skipping |
| `start-scan` | あり | あり | 許容される窓開始位置を1個ずつ評価 |

全構成で有向親の**存在検査**は維持する。左辺制限なしでは通常前処理を実行せず、
その出力で初期左辺や左辺拡張を制限しない。系列全体でθ回未満の左辺単項だけは除外する。
右辺にはθ回以上の出現を要求しない。

全構成でラグ条件を満たす前件の出現位置列L_Pを構築する。
Start-scanは各候補開始位置sで二つの二分探索によりL_P∩[s,s+W]の個数を求める。
その他の構成は通常と同じ余剰・不足に基づくスキップを適用する。
通常前処理の補助アブレーションは `ordinary_variant` の
`naive` / `stride-only` / `pruning-only` / `full` を使い、有向段階をFullに固定する。

## 凍結条件

詳細は [`experiments/configs/taimma2027.json`](../../experiments/configs/taimma2027.json)。
パターン長は無制限。窓は閉区間、出現は前件時刻ごとに1回、空時刻を保持する。
EX-3はT=10,000で4種類の時間配置と出現数保存のシャッフル対照を評価する。
EX-4はT=100,000を基準に6軸を一つずつ動かし、Tは最大1,000,000まで扱う。
この凍結済みEX-3/4測定時点ではEX-2の比較器は対象外だったため，
EX-4はFullと内部アブレーションParent-onlyの比較とする。
ICCDE移行後のEX-1/2は末尾の別実行手順を参照。

各条件は5入力seed×3回の計時と、seedごとに1回の計数。
条件・構成・反復の順番は固定seedで無作為化し、workerは常に直列・1スレッドで実行する。
計数ビルドの所要時間を主計時の集計に混ぜない。
各seedの3回平均を求め、その後にseed間平均と標本標準偏差を求める。

採掘時間には通常前処理、位置列キャッシュ構築、候補生成、探索、結果収集・整列を含む。
入力読込・正規化、Rayon初期化、JSONL出力は外に置く。別にworker全体の時間と
プロセス起動・監視を含むharnessの経過時間も保存する。
Peak RSSは入力・保持結果を含むプロセスの値であり、補助空間だけの値ではない。
600秒・プロセス群RSS 8 GiBの上限を使い、失敗もそのまま残す。

## 計数値

`experiment-metrics` のみでカウンタを更新し、計時ビルドでは更新をコンパイル時に除外する。
カウンタは固定整数フィールドで、各出現の処理に文字列確保や辞書探索を追加しない。

| キー | 定義 |
|---|---|
| `ordinary_patterns`, `ordinary_components`, `ordinary_dense_starts` | 通常前処理の集合数、成分数、密集開始位置総数 |
| `ordinary_window_evaluations` | 1D実装が実際に支持度を評価した窓数。前処理の計数専用featureを使用 |
| `base_pairs` | 初期単項ペアの数 |
| `generated`, `generated_by_size` | レベル内重複除去後、親・区間検査に渡した候補数 |
| `rejected_left_extensions` | 通常左辺がないため捨てた拡張試行数。候補重複除去の**前** |
| `rejected_left`, `rejected_missing_parent`, `rejected_empty_range` | 許容区間の算出中に判明した棄却理由 |
| `evaluated`, `evaluated_by_size`, `rejected_non_dense` | 厳密照合した候補数と、そのうち非密集だった数 |
| `candidate_starts`, `candidate_components` | 厳密評価候補の許容開始位置総数・成分数r |
| `left_posting_lengths`, `right_posting_lengths` | 評価候補の左右位置列の長さの合計 |
| `antecedents_visited`, `consequent_advances` | 最初の後件を探す際に訪れた前件数・後件ポインタの進行数 |
| `valid_contributions` | 許容区間で切る前の、有効な最初の後件を持つ前件数 |
| `clipped_pieces`, `distinct_endpoints` | 旧端点走査のフィールドを維持。現行コードでは0 |
| `start_evaluations` | Start-scanで個別評価した窓開始位置の数 |
| `stride_evaluations` | ラグ段階のScan Stride Skippingで実際に評価した窓開始点数 |
| `stride_skipped_starts` | 候補開始点のうち個別評価を省いた数。上記との和がcandidate_startsになる |
| `cache_hits`, `cache_misses` | 同時アイテム集合の位置列の再利用・新規構築回数 |
| `output_patterns`, `output_components` | 最終有向出力のパターン数・密集開始位置成分数 |

候補母集団は構成ごとに異なる。開始位置の削減率を、出現列読込の削減率と同一視しない。
現在の照合は生き残った候補の位置列全体を走査する。
現行の全構成で端点イベントは構築しない。前処理の窓計数とラグ段階の窓計数は別に保持する。
`stride_evaluations + stride_skipped_starts = candidate_starts` はスキップ使用構成で成立し、
Start-scanでは `start_evaluations = candidate_starts` となる。

## 検証

小規模全列挙・乱数入力では、生バスケット・元の窓を直接数える独立参照と照合する。
各実験では同じ入力・採掘パラメータの全構成・反復・計時／計数を、整列済みJSONL全体で比較する。
通常版の4構成は前処理の全集合・区間出力も比較する。
SHA-256と、内容を重複排除したgzipアーカイブへの完全バイト照合を併用する。
空出力も正しい結果として扱い、被覆区間を系列末尾で切り詰めない。

## ICCDE EX-1 / EX-2（追加実験）

[確定プロトコル](../../paper/3_ICCDE2027/doc/ex12_protocol.md)に従う。
旧runを上書きせず，別のrun IDとソース・バイナリのスナップショットを作る。

```sh
CARGO_TARGET_DIR=runs/iccde-build/timing cargo build --manifest-path apriori_window_pair/Cargo.toml --release --bin iccde_worker --locked
python3 -m experiments.iccde.correctness --run-id iccde-NEW-ex1
python3 -m experiments.iccde.benchmark --config experiments/configs/iccde2027_ex2.json --run-id iccde-NEW-ex2
python3 -m experiments.iccde.report iccde-NEW-ex2
```

`comparators::mine`は`window-apriori`，`global-localize`，`fixed-tag`を提供する。
いずれも同じ前件時刻単位の支持度，閉窓，同時集合，成分と被覆を返す。
`fixed-tag`は単一ラグ以外をエラーにする。名称は独自の比較構成名であり，
POERMH等の外部原実装の測定と混同しない。

EX-1は独立な元窓列挙とRust/Python全構成を照合し，ラグ0では通常版との整合も調べる。
EX-2は5 seed×3反復をseed単位で集計する。`--resume`は凍結したソース・設定・
バイナリ・入力の一致を要求する。実時計とmonotonic時計の経過差が5秒を超えた試行は
元記録を残して再測定する。正確性の不一致やworkerエラーは保存後に停止する。

## ICCDE EX-5 and native POERMH (2026-11-30)

- `experiments.iccde.casas` prepares binary room/minute ON events and runs the frozen pilot/main conditions; `casas_report` verifies and selects interpretation cases.
- `experiments.iccde.poermh` builds the unchanged SPMF Java miner plus the adapter and checks candidate completeness. `poermh_worker` localizes candidates without adding missing pairs.
- Main results: EX-5 `iccde-20261130-ex5-v1` (80 trials, 16 exact groups); native `iccde-20261130-poermh-v2` (150 trials, 25 exact groups).
- Native check `iccde-20261130-poermh-check-v3`: 49,318 cases, zero candidate misses, 98,636 exact comparisons.
- Reproduction commands and resource-accounting boundaries: [EX-5 protocol](../../paper/3_ICCDE2027/doc/ex5_protocol.md), [POERMH protocol](../../paper/3_ICCDE2027/doc/poermh_protocol.md). Earlier runs and binaries remain archived.
