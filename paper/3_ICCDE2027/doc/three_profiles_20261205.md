# EX-1・EX-2・EX-3の3配置への統一（2026-12-05）

ユーザー指示に基づき、掲載する配置を局所集中（Localized）、短期反復（Fragmented）、
集中期間の不一致（Misaligned）の3種類にそろえた。全域頻出（Dense）は掲載から外す。
日本語の本文・図・要旨・結論を更新して実験章を確認し、その後に英語TeXへ反映した。
追加実験は行わず、監査済みの既存結果から対象配置を選択した。全配置の測定記録は保持する。

## 掲載範囲と結果

| 実験 | 元run | 掲載範囲 |
|---|---|---|
| EX-1 | `iccde-20261204-ex1-four-profiles-v1` | 3配置 × 5 seeds、G=[1,3]、15入力 |
| EX-2 | `iccde-20261203-review-ex23-v1` | 3配置 × 4構成、12条件・240試行、15入力 |
| EX-3 | `iccde-20261204-ex3-four-profiles-v1` | 3配置 × 5系列長、15条件・300試行、75入力 |

EX-2・EX-3は各条件・seedにつき独立計時3回と計数1回。
EX-3の元runは4配置・400試行をすべて完了し、監査済みである。
旧2配置の計時値を混在させず、局所集中・短期反復も同じ新runの測定値を使う。

| EX-1手法 | 平均F1 | 平均時間被覆Jaccard |
|---|---:|---:|
| Full | 1 | 1 |
| G-LSP | 0.505 | 0.542 |
| SSPMTW | 1 | 0.542 |

Fullの全出力は15入力すべてで独立な直接列挙と一致した。
全域頻出を除くとSSPMTWも全入力のパターン集合を再現するため、
「パターン集合が再現できない」という解釈はしない。
今回の探索格子では両比較手法の被覆期間が完全一致しなかったことを述べ、
パターン集合の一致と全期間の一致を区別する。

EX-2のFull対Naiveの平均ラグ段階実行時間比は、局所集中12.103倍、短期反復17.557倍、
集中期間の不一致13.046倍。本文・要旨・結論では **12.1〜17.6倍** とする。

| EX-3・100万時刻 | 平均ラグ段階時間 (s) | 平均ピークRSS (MiB) | 平均列挙区間数 |
|---|---:|---:|---:|
| 局所集中 | 7.03 | 175.4 | 1,232,485.8 |
| 短期反復 | 4.79 | 137.2 | 764,786.2 |
| 集中期間の不一致 | 5.18 | 157.8 | 1,095,533.0 |

時間は試行ごとの採掘時間から通常版前処理を引き、3回の入力別平均を求めてから
5入力間の平均・標本標準偏差を算出する。RSSはプロセス全体のピーク値を同様に平均した値であり、
全試行の最大値ではない。要旨の時間範囲は **4.79〜7.03秒**。

## 図の再現

リポジトリルートで実行する。以下は日本語版。英語同期を明示された場合に限り、
同じコマンドの `--language jpn` を `--language eng` に変更する。

```sh
python3 tools/scripts/gen_figs.py --iccde-ex1-report experiments/reports/iccde-20261204-ex1-four-profiles-v1/report.json --iccde-ex1-lag-range 1 3 --iccde-ex1-profiles localized fragmented misaligned --language jpn
python3 tools/scripts/gen_figs.py --iccde-ex23-report experiments/reports/iccde-20261203-review-ex23-v1/report.json --iccde-ex23-config experiments/configs/iccde2027_ex2_three_profiles_paper.json --language jpn
python3 tools/scripts/gen_figs.py --iccde-ex23-report experiments/reports/iccde-20261204-ex3-four-profiles-v1/report.json --iccde-ex23-config experiments/configs/iccde2027_ex3_three_profiles_paper.json --language jpn
```

2つの新しい設定ファイルは掲載範囲の選択用で、凍結済みの実行設定を置換しない。
図の出典・集計値・ハッシュは各言語の `fig/ex1_measurement_source.json`、
`fig/ex2_measurement_source.json`、`fig/ex3_measurement_source.json` に保存する。
旧4配置EX-2・2配置EX-3を指す `ex23_measurement_source.json` は現行図のフォルダから除いた。

## 確認

[検証記録](three_profiles_20261205_checks.json)に以下を保存した。

- EX-1の保存済み厳密スコアから15入力平均と全ヒートマップセルを再計算し、図の数値と照合。
- EX-2の180計時・60計数試行、EX-3の225計時・75計数試行を元の `records.jsonl` と照合。
  ラグ段階時間、RSS、区間数の平均・標準偏差、および本文の処理回数を確認。
- 日英の図の集計データが一致し、生成物・出典ハッシュも一致することを確認。
- 日英とも10ページ。未定義参照・引用、欠字、Overfull警告なし。実験章のPDFを目視確認。
- 理論・証明・引用と、提出用ファイル・元測定記録・台帳の39ファイルを保持。

このTeX改訂時点ではWordとWord由来PDFを更新していない。その後、同日の追加指示で
Wordにも3配置を反映した。[Word同期記録](word_build.md)とその検証を参照。
本記録の検証JSONはTeX改訂時点の状態として保持する。
