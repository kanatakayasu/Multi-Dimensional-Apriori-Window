# Apriori-Window

スライディングウィンドウ内の出現頻度に基づき、密集アイテムセットとその区間・領域を厳密に列挙する。

実装は `apriori_window/` の1パッケージに統合している。`aw` のサブコマンドで方式を選ぶ。

| コマンド / Rustモジュール | 対象 | 詳細 |
|---|---|---|
| `aw 1d` / `oned` | 1次元のバッチ・ストリーミング | [ストリーミングAPI](apriori_window/doc/oned/streaming.md) |
| `aw md` / `multidim` | 多次元のバッチ・ストリーミング | [評価規約](apriori_window/doc/multidim/evaluation.md) |
| `aw lagged` / `lagged` | Lagged Apriori-Window。固定ラグ・範囲ラグの集合ペア | [使い方](apriori_window/doc/lagged/usage.md) |

## ビルドと実行

リポジトリルートで実行する。検証環境はRust 1.88.0。

```sh
cargo build --manifest-path apriori_window/Cargo.toml --release --locked

# ラグが1〜3の範囲にある集合ペアを列挙する
cargo run --release --locked --manifest-path apriori_window/Cargo.toml -- lagged \
  --input apriori_window/examples/lagged/lag_range.txt \
  --window-span 6 --threshold 2 --min-lag 1 --max-lag 3

make test  # Rustの全方式・計測featureとPython。研究実験は実行しない
```

バイナリは `apriori_window/target/release/aw`。`aw 1d --help`、`aw md --help`、
`aw lagged --help` で各方式の引数を確認できる。`aw pair` は `aw lagged` の別名。
1D・MDは `--scan-interval N` を付けると逐次処理になり、EOFで未確定区間を確定する。
入力・出力形式、旧CLI・Rust/Pythonの移行先は [統合構成](docs/decisions/implementation-layout.md) を参照。

## 原稿・実験

- [修士論文](paper/5_修士論文/README.md)：多次元バッチ処理。
- [ICCDE 2027](paper/3_ICCDE2027/README.md)：Lagged Apriori-Windowと提出ファイル。
- [AROB 2027](paper/2_AROB2027/README.md)：Streaming Apriori-Windowと再現手順。
- [WSSIT 2027](paper/4_WSSIT2027/README.md)：1次元バッチ処理の日本語原稿と申込案。
- [DSAA](paper/1_DSAA2026/eng/main.tex)：多次元領域の厳密列挙。[発表資料](paper/1_DSAA2026/Presentation/)。
- [実験ガイド](experiments/README.md)：実行入口、保存run、設定、前処理。
- [図・Word生成ツール](tools/README.md)。

開発ルール・検証基準は [AGENTS.md](AGENTS.md) に集約する。
整理内容は [全ファイル監査](docs/maintenance/full-file-audit-20270101.md) と
[先行する整理記録](docs/maintenance/repository-refactor-20270101.md) を参照する。

## License

MIT
