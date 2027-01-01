---
name: debug-test
description: RustとPythonのテスト失敗を再現し、仕様・実装・環境を切り分けて修正する。
---

# Debug tests

ルート `AGENTS.md` の検証基準を使う。テストを削除したり期待値を実装に合わせるだけで成功扱いしない。

1. 失敗ログ全文・直前の差分・使用環境を取得する。
2. 失敗したケースだけを再実行し、入力・期待値・実際の完全出力を比較する。
3. 対象モジュールの `apriori_window/doc/` と独立参照により期待値を確認する。
4. 原因に対応する最小の修正を行い、関連テスト、必要な全体検証の順に確認する。

```sh
cargo test --manifest-path apriori_window/Cargo.toml --locked -- --nocapture
python3 -m pytest apriori_window/python/multidim/tests/test_exact_reference.py -q -x
make test
```

対象に応じてmanifest・テストパス・テスト名を指定する。

- コンパイル失敗: 型、所有権、公開シンボル、feature条件を確認する。
- 出力不一致: 幅Wとビン数W+1、空行、単体、EOF、前件だけが観測窓に入るラグ定義を確認する。
- import失敗: パッケージ実行とスクリプト直接実行の両方、移動したパスを確認する。
- macOSのRSS計測失敗: sysctlの権限制限と実装不具合を区別する。

パターン数の差を許容率で丸めない。測定結果や原稿を修正してテスト不一致を隠さない。
研究ベンチマークの再実行は、テスト修正とは別に扱う。
