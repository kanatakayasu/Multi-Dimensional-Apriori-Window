# EX-3（4配置）：再開状況と中断時点の保存記録

2026-12-05、ユーザーの「実験を再開してください。」という指示により、同じrunを再開した。
完了済み130試行から、4配置全体の残り270試行を実行する。設定・凍結ソース59ファイル・バイナリ2本・実行環境の一致を確認済み。
状態は`runs/iccde-20261204-ex3-four-profiles-v1/resume.json`、実行ログは同ディレクトリの`resume_20261205.log`。
終了後、監査・再集計を自動実行する。論文への反映は完了結果の確認後に行う。

## 2026-12-04の中断記録（履歴）

2026-12-04、ユーザー指示「一旦ストップ、途中結果だけ保存」により停止した。
当時の停止指示は上記の再開指示で解除された。4配置の結果はまだ論文へ未反映。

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

- [途中集計](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/summary.md)
- [全130試行のCSV](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/trials.csv)
- [中断状態と再開コマンドの履歴](../../../experiments/reports/iccde-20261204-ex3-four-profiles-v1/history/pause_20261204.json)
- 設定・入力・ソース・バイナリ・完全出力：`runs/iccde-20261204-ex3-four-profiles-v1/`
- 停止したプロセスの記録：同runの`stop_processes.json`。
- 既存EX-1・EX-2・旧EX-3のデータは変更していない。

## 再開コマンド（実行済み。重複起動しない）

```sh
caffeinate -i python3 -u -m experiments.iccde.v2 --config experiments/configs/iccde2027_ex3_four_profiles.json --run-id iccde-20261204-ex3-four-profiles-v1 --resume
```

完了済み130試行を再利用し、未記録の中断試行は別名で保存したうえで再計測する。
再開には凍結時の設定・ソース・バイナリとの一致が必要。
完了後は`python3 -m experiments.iccde.v2_report --run-id iccde-20261204-ex3-four-profiles-v1 --no-plots`で全監査を行う。

日本語のEX-3本文・図・アブスト・結論は今回の途中結果で差し替えていない。
このEX-3作業による英語TeX・Wordの更新も行っていない。
