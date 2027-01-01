---
name: impl-feature
description: Apriori-Windowの機能をPython参照実装・Rust実装・独立した境界テストで実装する。
---

# Implement a feature

ルート `AGENTS.md` の不変条件と、対象モジュールの `apriori_window/doc/` を先に読む。

## 対象

| 機能 | Rust | Python参照・テスト |
|---|---|---|
| 一次元・ストリーミング | `apriori_window/src/oned/` | `apriori_window/python/multidim/` |
| 多次元 | `apriori_window/src/multidim/` | `apriori_window/python/multidim/` |
| 固定・範囲ラグの集合ペア | `apriori_window/src/lagged/` | `apriori_window/python/lagged/` |

## 手順

1. 変更の入出力と意味論を特定する。閉区間幅Wとビン数W+1、ラグの帰属、
   終端確定、単体アイテムの扱いを既存契約と照合する。
2. 呼び出し側・公開API・独立参照・テストを読み、必要な変更箇所を決める。
3. 新しい採掘機能ではPythonで定義と境界例を確認してからRustへ移植する。
   純粋な構造整理で新たな採掘器を作る必要はない。
4. 空入力、境界、重複、長いラグ、複数アイテム等、変更に関係するテストを追加する。
   独立参照を最適化実装の内部処理に置き換えない。
5. 対象テストを実行し、完全なパターン・区間出力で比較する。件数一致だけで済ませない。
6. 関係する実装記録を更新し、push前には `make test` で全体を確認する。

```sh
cargo test --manifest-path apriori_window/Cargo.toml --locked
python3 -m pytest apriori_window/python/lagged/tests -q
```

方式に応じたテストを選ぶ。manifestは統合パッケージに共通。必要のない最大パターン長や
閾値調整を導入せず、既存の公開APIを保持する。計測コード変更後も凍結済み実験は書き換えない。
