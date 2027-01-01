# ICCDE EX-1：比較コードの準備状況

**2026-12-04：比較対象をSSPMTW・G-LSPへ変更。実験はユーザー指示で中断中。**
[最新設計](../../paper/3_ICCDE2027/doc/ex1_local_protocol.md)に計数・区間生成・出力対応の解釈を明記した。
`local_references.py` は探索的な定義参照で、TW-Apriori/LP-treeの著者実装ではない。
`local_f1.py` の実行は明示的な再開指示まで行わない。以下は旧6手法の取得・実行履歴。

更新：2026-12-03。公開実装の準備後、ユーザー指示でEX-1〜3を再開した。
下表の準備状況に加え、EX-1のグリッドサーチは `iccde-20261203-review-ex1-v1` で実施済み。
今回の測定は論文反映前の確認用で、原論文の定義参照版と原実装の区別を維持する。

| 手法 | 用意したコード | 状態 |
|---|---|---|
| POERMH | 保存済みSPMFソース＋`java/SpmfNative.java` | コンパイル・6時刻の起動確認済み |
| POERM | 同上 | コンパイル・6時刻の起動確認済み |
| EMMA | 同上 | コンパイル・6時刻の起動確認済み |
| MIPER | 著者ソース `aoxaustin/MIPER`、固定コミット＋Commons Lang 2.4 | コンパイル・6時刻の起動確認済み |
| CP-growth | `cpgrowth_reference.py`：論文定義6–11・第4.1節に基づく独立列挙 | 原アルゴリズムではない。論文例・小規模全列挙を含む9テスト合格 |
| FITI | `fiti_reference.py`：原論文定義2.2–2.6・第3節の頻出集合問題の独立列挙 | 原アルゴリズムではない。論文図1・例2.2・小規模全列挙を含む8テスト合格 |

**原実装4手法と、問題定義の参照実装2手法を区別する。**
CP-growth・FITIの著者コードは未取得。参照版は全対象を独立に探索し、我々の正解パターンを入力しない。
CP-growthの最適化やFITIのFILT/FIT-tableを実装したとは主張せず、原アルゴリズムの時間比較にも使わない。
原アルゴリズムそのものの実行を必須にする場合、この2手法は引き続き準備未完了。

## 取得物

- SPMFアーカイブ：`runs/iccde-poermh-source-20261130/spmf.zip`
  - 入手元：<https://www.philippe-fournier-viger.com/spmf/spmf.zip>
  - SHA-256：`bbfcd5a5c4312614b1a08012af55b321b9ce93c0c2b457d0e21da501171ee2d4`
  - ソース：同ディレクトリの `source/`。今回の参照に使ったソースと一致する保存版を使用。
- MIPER：<https://github.com/aoxaustin/MIPER>
  - コミット：`b716a047149c9f9c9ff81437d137bab00399f063`
  - ソース：`runs/iccde-baseline-review-20261203/miper-src/`
  - 依存：同リポジトリの `lib/commons-lang-2.4.jar`、SHA-256 `2c73b940c91250bc98346926270f13a6a10bb6e29d2c9316a70d134e382c873e`
- CP-growth本文：`runs/iccde-v2-source-search/cpgrowth2019.pdf`
- FITI本文：`runs/iccde-baseline-review-20261203/acquisition/fiti_wayback.pdf`
  - 大学公開稿の保存版：<https://web.archive.org/web/20170813084806id_/http://gkmc.utah.edu/7910F/papers/01161581.pdf>
  - IEEE TKDE 15(1), 43–56, 2003の原論文であることを本文で確認。

原コードの取得情報・文献の根拠は
[調査記録](../../paper/3_ICCDE2027/research/ex1_baseline_sources.json)にも記録する。
最新のSPMFを無条件に置き換えて使用しない。

## 公開Java実装の呼び出し

コンパイル済みクラスは `runs/iccde-baseline-review-20261203/prepared/` にある。
ビルドコマンド・JDK情報・クラスのハッシュは `prepared/build.json` に保存。
最小入力・標準出力・正確な支持度の確認は `prepared/smoke-checks/` に保存。

SPMF用の新しい起動クラスは以下の引数を取る。

```text
SpmfNative METHOD INPUT OUTPUT MIN_SUPPORT MIN_CONFIDENCE MAX_LAG
METHOD: POERMH | POERM | EMMA
```

入力は正のアイテムIDと明示時刻 `items|timestamp`。各側は同時集合、許容ラグは1〜MAX_LAG。
EMMAではMIN_CONFIDENCEは使わない。原実装のwriterをそのまま呼び、POERMH・POERMでは
原オブジェクトが保持する前件・規則それぞれの整数支持度を `OUTPUT.counts.tsv` にも保存する。
標準writerの `#SUP` を規則全体の支持度と誤認しない。
`PoermhNative.java` は保存済み構成例用として変更せず、新しい比較で使う入口を分けた。

MIPERは著者の `run.RunPRU` を使用する。

```text
run.RunPRU INPUT MIN_SUPPORT DELTA MIN_CONFIDENCE SPAN BEGIN END OUTPUT
```

1行1時刻で空行を保持し、BEGIN=1、END=系列長とする。単項前件の検討にはDELTA=1を使える。
出力は `Rule|Spans|Support|Confidence`。今回の6時刻の確認では、ラグ1の1→2の支持度3を確認した。
これだけで全条件の実装正当性を証明したとは扱わない。

## 二つの問題定義の参照版

どちらもJSONのバスケット配列を入力し、出力ファイルは上書きしない。

```text
python3 -m experiments.iccde.cpgrowth_reference --input INPUT.json --output OUTPUT.json \
  --extension-width WIDTH --per PER --min-ps COUNT --min-rec RECURRENCE

python3 -m experiments.iccde.fiti_reference --input INPUT.json --output OUTPUT.json \
  --maxspan WIDTH --min-support FRACTION
```

- CP-growth参照：全ての相対時刻タグ付き集合を列挙し、周期的な区間と出現数・反復数を求める。
  反復数自体は反単調ではないため、反復数だけで子孫を枝刈りしない。
- FITI参照：非空時刻を元トランザクションとして、時刻差を維持したmegatransactionを作る。
  offset=0のアイテムを含む全頻出集合を求める。原論文の脚注に従い末尾の短い窓も含める。
  支持度の分母は元トランザクション数Sで、空時刻を含む系列長Tとは区別する。
  第3節のsubproblem 1を評価するため、確信度による規則生成は含めない。
- 出力JSONの `original_algorithm` はfalse。最大パターン長は設けない。
  小規模予備実験の正解定義比較用であり、大規模計算性能の比較には使わない。

検証コマンド：

```text
python3 -m pytest experiments/iccde/tests/test_cpgrowth_reference.py \
  experiments/iccde/tests/test_fiti_reference.py -q
```

2026-12-03：17 passed。パターンの選択に我々のGTを用いず、独立な全列挙と照合した。
比較範囲はユーザー指示により、複数アイテム・範囲ラグ・自己遷移を含む本稿の正解集合を全手法で共通に使う方針に確定した。
出力の `(X,Y)` への対応、F1採点、パラメータ探索を `f1_grid.py` に接続済み。
[EX-1プロトコル](../../paper/3_ICCDE2027/doc/ex1_protocol.md)の対応規則を用いる。
`java/NativeGrid.java` は既存入口を設定ごとに呼び、新しいアルゴリズムインスタンスを作る。
4公開手法それぞれ2設定で、独立JVM起動とのパターン集合の一致を確認した。
CP-growth・FITI参照版では全出力からの閾値選択を再利用する。各設定を再列挙する結果との同値性を検証済み。
正解・出力変換・閾値選択・設定範囲を含む関連25テスト合格。ソース取得記録は取得・準備時点の証拠として保持する。
