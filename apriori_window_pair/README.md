# Apriori-Window Pair

固定ラグまたはラグ範囲で隔てた2時点のアイテム集合 `X(t) → Y(u)` と、その出現が
密集する時間区間を厳密に列挙する。例は `{A,C} → B`、`A → {B,C}`。
左右の集合内は同時共起であり、3時点以上の連鎖は扱わない。

現行定義は **前件だけを窓内で数える**（`antecedent-window-v2`）。
変更前の `2f994f8` 以前の両時点窓内条件・端点走査による実験値は現行版に転用しない。
現行定義のEX-1〜3の再評価は[実行記録](../paper/3_ICCDE2027/doc/v2_execution.md)を参照。
実データのEX-4はユーザー指示により保留している。

固定ラグ・範囲ラグとも、次の二段階で探索する。

1. **通常のApriori-Window**を元のバスケット列・窓幅・閾値で実行し、左辺候補と
   密集になる窓の開始位置区間を求める。Rustは既存 `apriori_window_1d` のFullを使う。
2. **左辺の密集区間に限定してラグを探索**する。拡張候補では、小さい矢印パターンの
   密集区間とも交差して枝刈りし、残った区間を正確に評価する。

例えば `{A,B}→C` の探索範囲は、通常の `{A,B}`、`A→C`、`B→C` の密集開始位置の
共通部分。右辺Cの通常の密集は要求しない。計数方法と枝刈りの根拠は
[doc/design.md](doc/design.md) に記載した。

現行のICCDE EX-1〜3と、旧定義の比較器・凍結runを区別した構成切替・計測・再現手順は
[doc/experiments.md](doc/experiments.md) を参照。

## 定義と仕様

2026-12-01 改訂：**各時刻・各アイテムの存在を0/1で扱い、パターンが成立した
開始位置ごとに1回数える**。同じ時刻のイベント件数は支持度に加算しない。
自己遷移も許可する。

- 1行が1位置のバスケット。アイテム ID は符号付き64ビット整数。
- 空行も1位置として保持。同一行の同じ ID は一度だけ数える。
- `left` と `right` はともに非空。各集合内の順序は区別せず、左右は区別する。
- `A → A` や `{A,B} → {A,C}` も許す。同じ ID でも左右の要件は独立。
- 出現は開始位置 `t` ごとに1回。固定ラグでは `X ⊆ D[t]` と `Y ⊆ D[t+lag]` を満たす。
- 範囲ラグでは `min_lag <= u-t <= max_lag` のいずれかの `u` で `Y ⊆ D[u]` を満たす。
  Yが何度現れても同じ開始位置は1回。異なる開始位置が同じ終了位置を共有することは許す。
  Yの要素を異なる後続時刻から寄せ集めない。
- 窓は既存1D版と同じ閉区間 `[s,s+W]`。**前件の時刻だけを窓内**で数える。後件は窓外でもラグ範囲内に観測されればよい。
- 窓の開始位置は非負。観測範囲外は空で、出力被覆は入力末尾で切らない。
- 同一位置に複数の独立イベントがある入力は扱わない。同じ内容の行を続けて
  書くと、別の時刻として扱われる。
- 全入力を受け取るバッチ API / CLI。パターン長の既定の上限は設けない。

| パラメータ | 意味 | 条件・既定値 |
|---|---|---|
| `window_span` / `--window-span` | 元の窓の閉区間幅 W。位置数は W+1 | 0以上、必須 |
| `threshold` / `--threshold` | 窓内の最小出現回数 | 1以上、必須 |
| `lag` / `--lag` | 左から右への固定位置差 | 0以上、既定値1 |
| `min_lag` / `--min-lag` | ラグ範囲の下限（含む） | 0以上、範囲モードで必須 |
| `max_lag` / `--max-lag` | ラグ範囲の上限（含む） | 下限以上、範囲モードで必須 |
| `max_length` / `--max-length` | 左右の要素数の合計上限 | 省略時は無制限、指定時2以上。CLIの共起モードでは集合サイズ、1以上 |

`--min-lag` と `--max-lag` は必ず両方指定し、`--lag` と併用しない。
ラグ指定を全て省略すると従来どおり固定ラグ1。範囲の両端を同じ正の値にすると、
その固定ラグとパターン・区間が一致する（範囲モードのJSONは両端を明記する）。
`0..0` または `--lag 0` のCLIは、後述の共起集合を返す。

`W < min_lag` や `max_lag > W` も有効。窓幅とラグ範囲は独立に指定できる。
入力内に対応する後件がない場合、または到達不能な閾値では空出力になる。
`W=0` でも閾値1なら成立する。観測されていない後件は補わない。
負の幅・ラグ、非正の閾値、逆転したラグ範囲、不正なパターン長上限、
座標の整数オーバーフローはエラー。

## 実行

リポジトリのルートから実行する。

```sh
cargo run --release --locked --manifest-path apriori_window_pair/Cargo.toml -- \
  --input apriori_window_pair/examples/baskets.txt \
  --window-span 3 --threshold 2 --lag 1
```

例の入力は次の4位置。`A=1, B=2, C=3` と対応させている。

```text
1 3
2
1 3
2
```

`A → B`、`C → B`、`{A,C} → B` の3パターンが得られる。
最後のパターンの出力は次のとおり。

```json
{"left":[1,3],"right":[2],"lag":1,"dense_start_ranges":[[0,0]],"intervals":[[0,3]]}
```

出力は左右の配列の辞書順に整列した JSONL。標準出力へ書き、`--output path.jsonl`
で保存先を指定できる。

| フィールド | 意味 |
|---|---|
| `left`, `right` | 各側のソート済み・重複なしのアイテム集合 |
| `lag` | その実行で指定した固定ラグ |
| `min_lag`, `max_lag` | 範囲モードの両端。この場合 `lag` は出力しない |
| `dense_start_ranges` | 密集になる窓の開始位置の最大連続成分 `[a,b]` |
| `intervals` | 上の成分に対応する元の窓の被覆 `[a,b+W]` |

被覆は条件を満たす前件が集中した期間であり、後件を全て含むとは限らない。
被覆区間が重なっても、密集開始位置に隙間がある成分を結合しない。
右端が入力末尾を越えても、観測されていない出現を追加したことにはならない。

Python プロトタイプも同じ入力・出力仕様を持つ。

```sh
python3 -m apriori_window_pair.python \
  --input apriori_window_pair/examples/baskets.txt \
  --window-span 3 --threshold 2 --lag 1
```

`--reference` を付けると、元の窓上で全候補を直接数える小規模用の独立参照実装を使う。
どの実装も、出力可能な集合が多い場合は指数的な計算量・メモリを要する。

## ラグ範囲で実行する

```sh
cargo run --release --locked --manifest-path apriori_window_pair/Cargo.toml -- \
  --input apriori_window_pair/examples/lag_range.txt \
  --window-span 6 --threshold 2 --min-lag 1 --max-lag 3
```

サンプルでは `1` が時刻0・3、`2` が時刻2・6に現れる。ラグ2と3の出現を
同じパターンとしてまとめ、次の1行を返す。

```json
{"left":[1],"right":[2],"min_lag":1,"max_lag":3,"dense_start_ranges":[[0,0]],"intervals":[[0,6]]}
```

同じフラグでPython版も実行でき、`--reference` にも対応する。

```sh
python3 -m apriori_window_pair.python \
  --input apriori_window_pair/examples/lag_range.txt \
  --window-span 6 --threshold 2 --min-lag 1 --max-lag 3
```

Rust APIは従来の `Parameters` / `find_dense_pairs` を維持し、範囲用APIを追加した。

```rust
use apriori_window_pair::{find_dense_pairs_in_range, RangeParameters};

let baskets = vec![vec![1], vec![1], vec![1], vec![2]];
let params = RangeParameters::new(3, 3, 1, 3);
let patterns = find_dense_pairs_in_range(&baskets, &params)?;
// 1→2 は3つの開始位置で成立する。終了位置は全て同じ時刻3。
```

前処理では既存のScan Stride SkippingとApriori Interval Pruningを利用する。
時間差を伴うパターンの評価では、同時集合の出現列からラグ条件を満たす後件の有無を確認し、
対応する後件を持つ前件の時刻だけを出現位置列に残す。
その列へ通常と同じScan Stride Skippingを適用する。窓幅はWのままでよい。
前処理にも計算・保存コストがかかる。実データでの速度優位性は未評価。

## ラグ0で従来の共起を求める

```sh
cargo run --release --locked --manifest-path apriori_window_pair/Cargo.toml -- \
  --input apriori_window_pair/examples/baskets.txt \
  --window-span 3 --threshold 2 --min-lag 0 --max-lag 0
```

`X(t)→Y(t)` は通常の `X∪Y` の共起と同値。CLIでは通常のApriori-Windowの結果を
そのまま使い、左右の分割による重複を作らない。`--lag 0` も同じ動作である。
上のサンプルでは `[1]`、`[1,3]`、`[2]`、`[3]` の4集合を返し、例えば `[1,3]` は
次の形式になる。単一アイテムも出力する。

```json
{"items":[1,3],"dense_start_ranges":[[0,0]],"intervals":[[0,3]]}
```

共起モードの `--max-length` は和集合の要素数を制限する。指定時は1以上。
`--min-lag 0 --max-lag k`（k>0）は、同時または後続のいずれかを満たす
集合ペアとして返す。同じ開始に同時・後続の両方があっても1回しか数えない。

Rustの既存ペアAPIは戻り値の型を維持し、ラグ0でも `left` / `right` を返す。
重複のない共起集合には `find_dense_cooccurrences(&baskets, W, threshold, max_length)`
を使う。Pythonでは `ordinary_prototype.mine` と `CooccurrenceParameters` に対応する。
パターン長無制限の場合、ペアAPIのラグ0出力を和集合化・重複除去した結果は共起APIと一致する。

## 構成と検証

```text
src/lib.rs              型・固定ラグAPI（範囲版を共用）
src/ordinary.rs         通常のApriori-Window前処理・共起API
src/range.rs            前件・部分パターン区間枝刈り・ラグ出現位置列・ストライドスキップ
src/io.rs               空行を保持するテキスト入力
src/main.rs             Rust CLI
python/prototype.py     固定ラグのPython API（範囲版を共用）
python/ordinary_prototype.py 通常のApriori-WindowのPythonプロトタイプ
python/range_prototype.py 範囲ラグのPythonプロトタイプ
python/reference.py     元の窓を直接数える独立参照実装
tests/exactness.rs      Rust境界値・独立総当たり照合
tests/range_exactness.rs 範囲ラグの独立総当たり・乱数照合
tests/ordinary_exactness.rs 通常共起・ラグ0との同値性検証
python/tests/           Python検証・Rust/Python CLI出力一致
doc/design.md           問題定義・二段階枝刈りの根拠・ラグ0との同値性
doc/impl_log.md         実装と検証の記録
```

```sh
cargo test --manifest-path apriori_window_pair/Cargo.toml --locked
cargo clippy --manifest-path apriori_window_pair/Cargo.toml --all-targets --all-features --locked -- -D warnings
python3 -m pytest apriori_window_pair/python/tests -q
```

Python の CLI 照合テストは Rust バイナリを自動ビルドする。
検証には小規模系列の網羅照合と、乱数シードを固定した系列の照合を含む。
最新のテスト件数・内容は [実装ログ](doc/impl_log.md) を参照。

## 拡張前に詰める点

出現の数え方と自己遷移の扱いは確認済み。以下は将来の拡張に必要な検討事項。

1. **イベント組ごとの計数**：今回の0/1による計数から出現単位が変わる。
   イベント組の識別と、部分パターンも同じ出現単位で数える設計が必要。
2. **逐次入力**：許容範囲の後続イベントを観測・確定する必要がある。
   watermark、バッファ、密集成分の確定条件を定めてから実装する。

