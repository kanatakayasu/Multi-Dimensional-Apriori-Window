# EX-3：4配置への拡張（2026-12-04）

**状態：2026-12-05のユーザー指示で再開。保存済み130/400試行を引き継ぎ、残り270試行を実行中。**
[途中結果・保存内容・再開方法](ex3_four_profiles_results.md)を参照。

ユーザーの「2配置ではなく4配置で実施し、完了後に論文へ反映」という指示に基づく。
日本語稿のみを更新し、英語TeX・Wordは次の同期指示まで保持する。

## 設計

- 配置：局所集中、短期反復、集中期間の不一致、全域頻出。
- 系列長：10,000、30,000、100,000、300,000、1,000,000。
- Fullのみ。N=24、W=120、θ=10、G=[1,12]、パターンサイズ上限なし。
- 生成器はEX-2と同じ `experiments/taimma/generate.py`。配置ごとの活動期間・背景・植込み条件は変更しない。
- seed 202701〜202705の5入力、各3回の独立計時プロセスと1回の計数プロセス。
  20条件・100入力・400試行を、無作為順序・1スレッド・直列で実行する。
- ラグ段階時間は各試行の `mining_seconds - prepass_seconds`。
  各入力で3回平均し、その5入力間の平均・標本標準偏差を掲載する。
  ピークRSSは入力と出力を含むプロセス全体。
- 反復・計時/計数ビルド間の全パターン・全区間の完全一致、カウンタ恒等式、入力・ソース・バイナリのハッシュを監査する。
  この一致確認は大規模入力の独立直接列挙との照合を意味しない。
- 条件ごとのタイムアウト600秒、メモリ上限8 GiB。未完了条件はそのまま記録し、閾値等を変更しない。

既存の2配置も含めて新しいrunで計時し、図の4系列を同じ実行環境でそろえる。
EX-1・EX-2の測定と図は変更しない。旧EX-3の測定も保存する。

## 再現

設定：`experiments/configs/iccde2027_ex3_four_profiles.json`

run ID：`iccde-20261204-ex3-four-profiles-v1`

```sh
cargo build --manifest-path apriori_window_pair/Cargo.toml --release --bin taimma_worker --target-dir runs/iccde-v2-build/timing
cargo build --manifest-path apriori_window_pair/Cargo.toml --release --features experiment-metrics --bin taimma_worker --target-dir runs/iccde-v2-build/metrics
caffeinate -i python3 -u -m experiments.iccde.v2 --config experiments/configs/iccde2027_ex3_four_profiles.json --run-id iccde-20261204-ex3-four-profiles-v1
python3 -m experiments.iccde.v2_report --run-id iccde-20261204-ex3-four-profiles-v1 --no-plots
python3 tools/scripts/gen_figs.py --iccde-ex23-report experiments/reports/iccde-20261204-ex3-four-profiles-v1/report.json --iccde-ex23-config experiments/configs/iccde2027_ex3_four_profiles.json
```

途中結果を `ex3_four_profiles_results.md` に記録した。全試行完了・監査・論文への反映は未実施。
