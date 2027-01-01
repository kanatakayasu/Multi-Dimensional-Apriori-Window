# EX-3（4配置）：完了結果と中断・再開の記録

2026-12-05、完了済み130試行から同じrunを再開し、残り270試行を含む全400試行が正常終了した。
全20条件・100入力を完了。200出力アーカイブ、100一致グループ、100入力ファイル、
凍結ソース59ファイル・バイナリ2本を監査し、出力不一致・カウンタ不整合は0件だった。
[監査](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/audit.json)を保存している。

同日の最新指示により、全域頻出を除く3配置・15条件・300試行を日英TeXへ反映した。
局所集中・短期反復も旧runの値を流用せず、このrunの再測定値を採用する。
[掲載値と再現手順](three_profiles_20261205.md)を参照。Wordは更新していない。
中断・再開状態は`runs/iccde-20261204-ex3-four-profiles-v1/resume.json`、
実行ログは同ディレクトリの`resume_20261205.log`に保持する。

## 2026-12-04の中断記録（履歴）

2026-12-04、ユーザー指示「一旦ストップ、途中結果だけ保存」により停止した。
当時の停止指示は上記の再開指示で解除された。以下は停止時点の状態であり、現在の進捗ではない。

run ID：`iccde-20261204-ex3-four-profiles-v1`

- 予定400試行のうち130試行が正常終了。計時89回、処理回数測定41回。
- 配置別の完了数：局所集中32、短期反復37、集中期間の不一致31、全域頻出30。
- 残り270試行。このうち実行中だった全域頻出・T=1,000,000・seed=202701の計時反復2を停止した。
  未完了試行のファイルも保存し、成功試行や平均値に含めない。
- 全20条件のうち、20試行すべてを終えた条件はまだない。途中集計を最終比較に使わない。
- 完了試行のオンライン照合・カウンタ検査で不一致は検出されていない。
  停止後の全アーカイブ再監査は実施しておらず、途中集計の`audit`は`null`。
- 親ランナー・計測ワーカー・実行ラッパー・スリープ防止プロセスは停止済み。

## 保存先

- [最終集計](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/summary.md)
- [全400試行のCSV](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/trials.csv)
- [中断状態と再開コマンドの履歴](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/history/pause_20261204.json)
- 設定・入力・ソース・バイナリ・完全出力：`runs/iccde-20261204-ex3-four-profiles-v1/`
- 停止したプロセスの記録：同runの`stop_processes.json`。
- 既存EX-1・EX-2・旧EX-3のデータは変更していない。

## 再開コマンド（実行済み。重複起動しない）

```sh
caffeinate -i python3 -u -m experiments.iccde.v2 --config experiments/configs/iccde2027_ex3_four_profiles.json --run-id iccde-20261204-ex3-four-profiles-v1 --resume
```

完了済み130試行を再利用し、未記録の中断試行は別名で保存したうえで再計測した。
凍結時の設定・ソース・バイナリとの一致を確認して再開した。
完了後、`python3 -m experiments.iccde.v2_report --run-id iccde-20261204-ex3-four-profiles-v1 --no-plots`で全監査を実施済み。

途中結果を掲載せず、完了・監査後の結果から3配置を選び、本文・図・要旨・結論へ反映した。
