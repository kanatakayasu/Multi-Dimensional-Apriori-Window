# 多次元ストリーミング

多次元バッチ計算 `find_dense_itemsets_nd` の特殊ケースとして、時間順の逐次入力を扱う。
バッチ処理は従来どおり `md_pipeline run` を使う。実験Cの計測経路は [evaluation.md](evaluation.md) を参照。

## API

`streaming::MdStreamMiner::new(MdNDParams)` で初期化し、`push(coords, items)` で
トランザクションを追加する。`advance_watermark(s)` は「時間ビン s 以下には今後入力がない」
という通知であり、確定した `ConfirmedInterval` の配列を返す。同じ時間ビンに複数行ある場合は
全行を追加してから通知する。時間ビンの逆転、確定済みビンへの遅着、非有限・負の座標はエラー。
無入力期間にもwatermarkを進められる。終了時には `finish()` を呼ぶ。

- 座標は `floor(raw_coord / bin_size)` で離散化する。
- `window_bins[j]` はビン数 B_j。論文の閉区間幅 W_j に対し **B_j = W_j + 1**。
- 現行バッチソルバーに合わせ、時間窓は2ビン以上、空間窓は1ビン以上。
- 空間開始点は非負。空間外縁・有限入力後の領域は空として扱う。
- 同じ座標の異なるトランザクションは別出現。同一トランザクションの重複アイテムは一度だけ数える。
- 修論実験は最大パターン長を指定しない。共通APIの `max_length` は互換用に残るが、既定値は `None`（上限なし）。新CLIには最大長オプションを設けない。

## 確定と保持状態

時間窓のスパンを w = B_0 - 1 とする。watermark s で確定する開始点は l <= s - w。
保持バッファにバッチ計算を適用し、出力を開始点成分に戻して未処理範囲に制限する。
候補・時間多重集合はスキャンごとに再構築する。過去の非密集候補を永久に除外しない。

各 `(pattern, spatial_start)` につき一つの未確定開始点成分を保持する。
成分 `[a,b]` の次の開始点 b+1 が非密集と確定した時点で `[a,b+w]` を一度だけ返す。
被覆区間が重なっても、開始点成分に隙間がある場合は別々の出力を維持する。
EOFでは未評価の末尾と開いた成分を出力するため、区間右端が最終観測時刻を超えることがある。

通常出力の最早確定時刻は `end + 1`。`emitted_at` は通知されたwatermark。
EOF出力は `end_of_stream=true` として別集計する。`emitted_at` は終了時点で把握済みの
最終時間ビンまたはwatermarkであり、EOF出力には `emitted_at > end` を要求しない。

処理後に次の未処理開始点より古い入力を破棄する。一定周期の通知では保持範囲はおおむね
W_0 + Δ ビン。ただし入力密度、未確定成分数、候補数に依存するため一定メモリとは主張しない。
出力は内部に蓄積しない。利用側が全出力を収集する場合、そのメモリは別途必要。

## CLI

```sh
cargo build --manifest-path apriori_window_md/Cargo.toml --release --bin md_stream
apriori_window_md/target/release/md_stream \
  --input input_sorted.tsv --window-span 24,4,4 --threshold 15 \
  --scan-interval 10
```

上例の論文表記の閉区間幅は W=(24,4,4)。TSVは時間・空間座標のタブ区切りと、
最後のカンマ区切りアイテム集合。`--bin-size` は省略時に各軸1、次元数は窓指定の要素数から決まる。`--window` は従来のビン数指定であり、`--window-span` と併用不可。
`--input -` は標準入力。空行と `#` から始まる行は無視し、空のトランザクションは末尾の
アイテム欄を空にした行で表す。

CLIは後の時間ビンの行が到着した時点で過去の周期境界を通知する。周期はΔビン、
最初の境界はΔ-1。全行を先読みせず、一行ずつ処理し、確定区間をJSON Linesで出力する。
ライブ入力が停止した間も時計で確定を進めたい場合はAPI側からwatermarkを通知する。
CLIは実験Dの計時ハーネスではなく、逐次入出力の実行口。研究実験はまだ実施していない。

## 検証

```sh
cargo test --manifest-path apriori_window_md/Cargo.toml --locked
python3 -m pytest apriori_window_md/python/tests -q
cargo test --manifest-path apriori_window_1d/Cargo.toml --locked
```

Pythonは全列挙プロトタイプ、Rustは既存バッチカーネルを再利用する実装。
Rustの独立した全列挙、既存バッチ、ストリーミングを1〜4次元で比較し、
PythonとRust CLIの結果・通知時刻・EOF区分も照合する。
