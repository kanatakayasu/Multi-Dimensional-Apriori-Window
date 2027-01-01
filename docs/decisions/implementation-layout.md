# Apriori-Windowの統合構成

2027-01-01実装。従来の3パッケージを **`apriori_window/` の1つのRustパッケージ**に統合した。
Cargo.toml・Cargo.lock・通常のtargetを共通化し、CLIは `aw` から方式を選択する。

## 配置と依存方向

```text
apriori_window/
├── Cargo.toml / Cargo.lock
├── src/
│   ├── lib.rs
│   ├── common/       # 候補生成・区間演算・計数・バスケット入力
│   ├── oned/         # 1Dバッチとストリーミング
│   ├── multidim/     # 多次元領域・座標・ストリーミング
│   ├── lagged/       # Lagged Apriori-Window（旧Pair）
│   ├── cli/          # 型付き引数と入出力、共通の逐次処理ループ
│   └── bin/          # aw、従来CLI、実験worker
├── python/
│   ├── multidim/     # 1D/MDの独立参照
│   ├── lagged/       # ラグ付き集合ペアのプロトタイプと独立参照
│   └── tests/        # 統一CLIと独立参照の照合
├── tests/            # 方式ごとのRust契約・完全出力検証
├── doc/{oned,multidim,lagged}/
└── examples/lagged/
```

1D・MDは下位の `common` を参照する。Laggedは `common` と通常1Dの前処理を利用する。
共通層から採掘器への逆依存・循環依存はない。MDは1Dモジュールに依存しない。
方式ごとに窓・入力・支持度・出力の定義が違うため、型と採掘処理は別モジュールに保持する。
Laggedは前件Xと後件Yの関係を採掘する方式であり、単なる次元数の変更ではない。
`experiments/`、`dataset/`、`paper/` は現在の独立した役割を保つ。

## 実行

リポジトリルートで一度ビルドする。

```sh
cargo build --manifest-path apriori_window/Cargo.toml --release --locked
apriori_window/target/release/aw --help
apriori_window/target/release/aw 1d --input events.txt --window-span 24 --threshold 10
apriori_window/target/release/aw md --input events.tsv --window-span 24,2,2 --threshold 10
apriori_window/target/release/aw lagged --input events.txt --window-span 24 --threshold 10 --min-lag 1 --max-lag 3
```

`cargo run --manifest-path apriori_window/Cargo.toml -- <方式> ...` も利用できる。
`aw pair` は `aw lagged` の別名。`lagged` を正式名にして論文の手法名との対応を明示する。

| 方式 | 入力 | バッチJSONLの1行 |
|---|---|---|
| `1d` | 1行1時点、空白区切り整数ID。空行も1時点 | `pattern`, `intervals`。単項も含む |
| `md` | 各次元の座標をタブ区切り、末尾はカンマ区切りID。空ID欄も有効 | `pattern`, `spatial_start`, `intervals` |
| `lagged` | 1Dと同じバスケット列 | 従来どおり `left`, `right`, ラグ情報、`dense_start_ranges`, `intervals`。ラグ0は通常共起集合 |

全方式 `--input -` で標準入力、`--output PATH` でファイル出力。省略時は標準出力。
1D・MDのバッチ出力はパターン順、MDはさらに空間開始位置順。
MDは同一座標の別トランザクションを別出現として数える。1D・Laggedは1行を1時点とする。

窓は閉区間幅 `--window-span W`。MDの既存 `--window B` はビン数B=W+1を指定する。
同時指定・次元不一致・無効な引数を拒否する。1DとMDの時間幅はW>=1、LaggedはW=0も扱う。
全方式、最大パターン長の既定値は無制限。MDの逐次処理には上限指定を設けない。

### ストリーミング

```sh
apriori_window/target/release/aw 1d --input - --window-span 24 --threshold 10 --scan-interval 8
apriori_window/target/release/aw md --input - --window-span 24,2,2 --threshold 10 --scan-interval 8
```

`--scan-interval` を付けた1D・MDは状態を保持しながら一行ずつ処理する。
確定区間をスキャンごとにflushし、EOFで未確定の末尾を出力する。
出力は従来の `aw_stream` / `md_stream` と同じJSONL（`emitted_at`, `end_of_stream` を含む）。
MD入力は時間ビンの昇順が必要。同一時間ビンの途中では確定せず、後続ビンの到着でwatermarkを進める。
Laggedはバッチ処理のみで、`--scan-interval` を受け付けない。

## 移行表

| 旧入口 | 新入口 |
|---|---|
| Rust `apriori_window_1d::...` | `apriori_window::oned::...` |
| Rust `apriori_window_md::...` | `apriori_window::multidim::...` |
| Rust `apriori_window_pair::...` | `apriori_window::lagged::...` |
| Python `apriori_window_md.python...` | `apriori_window.python.multidim...` |
| Python `apriori_window_pair.python...` | `apriori_window.python.lagged...` |
| 各旧フォルダのCargo.toml | `apriori_window/Cargo.toml` |
| 各旧フォルダのtarget | `apriori_window/target` |

Rustのパッケージ名とPythonのimport先は変更となる。内部の公開関数・型と挙動は保持した。
旧フォルダ名の互換パッケージやsymlinkは作らず、現行runner・テストを新配置に移行した。
従来の `apriori_window_1d`（設定JSON式）、`apriori_window_pair`、`md_pipeline`（gen/run）、
`aw_stream`、`md_stream` と全実験workerは新target内に同名バイナリとして残す。
引数形式・出力形式を保ち、`cargo run --bin <旧バイナリ名>` で指定できる。

## 計測と過去実験

`window-metrics` は共有の支持度計算カウンタを有効化し、
`experiment-metrics` はLaggedの追加計測と `window-metrics` を有効化する。
時間計測とカウンタ計測は別ビルドにする。

```sh
cargo build --manifest-path apriori_window/Cargo.toml --release --locked --bin ablation_worker
cargo build --manifest-path apriori_window/Cargo.toml --release --locked --bin ablation_worker --features window-metrics --target-dir apriori_window/target/metrics
```

新しいrunでは、統合パッケージの全Rustソースとmanifest/lockfileを凍結する。
過去runのソース・バイナリ・出力・ハッシュは変更しない。旧パスを含む測定記録や歴史的な監査文書も保持する。
過去の計測は当時のコミットまたは凍結runで再現する。新構成で計測を再開する場合は新規runに分ける。
WSSITの保存結果検証は測定当時の凍結ソースを照合し、現在のソースとの同一性を要求しない。

移行前は旧1D/MDとPairで一部の共通依存ライブラリのバージョンが異なった。
統合lockfileでは既に旧パッケージのいずれかで使用していたバージョンへ揃えた。
新バイナリの性能を保存済みの論文測定値として扱わない。

判断の理由は、3方式が同じリポジトリ・版で保守され、独立配布を行っていないためである。
独立配布が必要になった場合はCargo workspaceへの分割を検討する。
検証の結果は [統合記録](../maintenance/package-integration-20270101.md) に記録する。
