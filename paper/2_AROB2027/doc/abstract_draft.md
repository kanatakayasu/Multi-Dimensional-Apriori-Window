# AROB 2027 — Abstract Draft

## Submission Info
- Deadline: 2026-10-28 (UTC 24:00)
- Format: English, 400–600 words, no figures or references
- Submission: EasyChair

## Title

Streaming Apriori-Window: Mining Dense Patterns from Streaming Data for Autonomous Agent Monitoring

## Keywords

data stream mining, pattern recognition, sensor data analysis, behavior analysis, intelligent monitoring

---

## Abstract

Autonomous AI systems and robotic agents generate streams of sensor observations. Local co-occurrence patterns can help describe how these systems and their environments behave over time. Global frequency alone does not identify the periods in which an itemset is concentrated. Monitoring therefore motivates a mining task that specifies both the occurrence-count criterion and the temporal boundaries of each reported result. A useful output should distinguish completed intervals from patterns that remain active as new observations arrive.

We build on Apriori-Window and formalize Streaming Apriori-Window for this purpose. An itemset occurs when all its items are present at the same discrete timestamp. A fixed window span W and a count threshold define whether each window start is dense. The output represents every maximal contiguous component of dense window starts, extended by W to express its covered interval. This criterion differs from occurrence-gap and periodicity definitions used by local and recurring pattern mining. W and the threshold remain explicit parameters of the task.

Scan Stride Skipping advances across start positions whose density status can be established from the current occurrence list. Apriori Interval Pruning restricts a candidate to the intersection of dense-start sets of its immediate subsets. For streaming, we introduce a scan interval Δ in timesteps. Under ordered, complete arrival, a component becomes final when its following non-dense window is fully observed. The Rust implementation retains W boundary rows and unfinished components across scans, emits each completed interval once, and discards processed history. An explicit end-of-stream notification finalizes tail intervals under the empty-future convention. The implementation is checked against direct-count Python and Rust references, including boundary-spanning components and output before input closure.

We conduct 130 measurements across 26 conditions, using five independent processes per condition on an Apple M2 Max with 64 GiB RAM and Rust 1.88.0 release builds with one worker thread. EX-1 compares six streaming scan intervals with batch output: every schedule produces the same 80 patterns and 289 intervals. EX-2 measures batch scalability through ten million timesteps. EX-3 compares Naive, Stride-only, Pruning-only, and Full, obtaining identical output and a 133.0-fold mean-runtime speedup for Full over Naive on the tested workload. EX-4 uses two CASAS datasets aggregated into 15-minute slots, reporting patterns of sizes two through four. Both streaming schedules reproduce the complete batch interval output. At Δ equal to 24, each dataset retains at most 48 input rows and its largest observed scheduling delay after closure is 23 slots.

Configurations, source snapshots, input fingerprints, execution metadata, and raw trial results are retained, and runtime variation is reported as sample standard deviations. The scheduling delay is measured in logical timesteps and excludes computation and queuing time. Process memory includes preloaded input and collected output, so it is distinct from the miner's retained-state size. The CASAS examples establish room-label co-occurrence rather than event order or activity recognition accuracy. Future work includes live-load latency evaluation, activity-annotation validation, and applications to physical robotic systems.

---

## 日本語訳

自律AIシステムやロボットエージェントはセンサ観測のストリームを生成する。局所共起パターンは、システムと環境の時間的な振る舞いを記述する手掛かりとなる。全期間の頻度だけではアイテムセットが集中する期間を特定できない。そのため監視への応用では、出現数の条件と報告区間の時間境界を明示した課題が必要となる。また、終了した区間と、新しい観測の到着時にも継続している区間を区別する必要がある。

この目的のため、Apriori-Windowを基盤としてStreaming Apriori-Windowを定式化する。アイテムセットは全アイテムが同一の離散時刻に存在するときに出現する。固定窓幅Wと出現数閾値によって、各窓開始点の密集性を定める。出力は密集開始点の最大連続成分を全て列挙し、右端をWだけ延長して被覆区間で表現する。この基準は局所頻出・反復パターンマイニングのギャップ条件や周期性条件とは異なる。Wと閾値は課題を定める明示的なパラメータとして残る。

Scan Stride Skippingは、現在の出現位置列から密集性を保証できる開始点をまとめて進む。Apriori Interval Pruningは、候補の直下部分集合の密集開始点集合の積集合に評価を限定する。逐次処理にはタイムステップ単位のスキャン間隔Δを導入する。時刻順かつ完全な到着のもとでは、成分の直後の非密集窓が完全に観測できれば区間が確定する。Rust実装は境界のW行と未完了成分をスキャン間で保持し、終了した区間を一度だけ出力して処理済み履歴を破棄する。明示的な終端通知は将来を空とする規約で尾部を確定する。PythonとRustの直接計数参照を用い、境界をまたぐ成分と入力終了前の出力を含めて検証した。

Apple M2 Max、64 GiB RAM、Rust 1.88.0のreleaseビルド、1 workerスレッドで、26条件を各5回、独立プロセスで計130回測定した。EX-1は6種類のスキャン間隔をバッチ出力と比較し、全設定で80パターン・289区間が一致した。EX-2は1千万タイムステップまでのバッチ処理性能を測定した。EX-3はNaive、Stride-only、Pruning-only、Fullを比較し、同一の出力を得るとともに、測定した入力でFullの平均実行時間がNaive比133.0倍高速だった。EX-4は二つのCASASデータを15分スロットに集約し、サイズ2〜4のパターンを報告する。両逐次設定で全区間出力がバッチと一致した。Δが24のとき、各データで保持入力は最大48行、終了確認後のスケジューリング待ちは最大23スロットだった。

設定、ソースのスナップショット、入力fingerprint、実行環境、生結果を保存し、実行時間の変動を標本標準偏差で報告した。スケジューリング待ちは論理的なタイムステップ単位で、計算・待ち行列時間を含まない。プロセスメモリはプリロードした入力と収集結果を含み、マイナーの保持状態サイズとは異なる。CASASの事例が示すのは部屋ラベルの共起であり、行動順序や活動認識精度ではない。今後は実負荷下の遅延評価、活動アノテーションによる検証、物理ロボットへの適用を進める。

---

## Word Count

482 words (whitespace-delimited; within 400–600 requirement)

---

## Camera-Ready Abstract（150〜200語版）

### English（190 words）

Autonomous AI systems and robotic agents generate sensor event streams whose local co-occurrence patterns can support monitoring. We propose Streaming Apriori-Window, building on Apriori-Window's exact enumeration under a fixed window span and an occurrence-count threshold. The output represents maximal contiguous ranges of dense window starts. Scan Stride Skipping and Apriori Interval Pruning reduce unnecessary evaluation while preserving these results. For ordered, complete arrival, the stateful implementation retains boundary input and unfinished components, emitting an interval once its following non-dense window is observed. A scan interval Δ controls how often newly observable windows are evaluated; an explicit end-of-stream notification finalizes the tail. We evaluate 26 conditions with five independent process measurements per condition, saving raw results and execution metadata. Streaming and batch outputs agree exactly on synthetic streams and two CASAS smart home datasets. Full achieves a 133.0-fold speedup over Naive on the ablation workload. With $\Delta=24$ and window span 24, both CASAS runs retain at most 48 input rows and have a maximum post-closure scheduling delay of 23 slots. This delay excludes computation and queuing time. The case study illustrates room-label co-occurrence; behavioral order and activity recognition require separate validation.

### 日本語

自律AIシステムやロボットエージェントが生成するセンサイベントストリームでは、局所共起パターンが監視に役立つ可能性がある。 本稿は固定窓幅と出現数閾値のもとで厳密列挙するApriori-Windowを基盤として、Streaming Apriori-Windowを提案する。 出力は密集する窓開始点の最大連続範囲を表す。Scan Stride SkippingとApriori Interval Pruningは、出力を維持しながら不要な評価を削減する。 時刻順かつ完全な到着のもとで、実装は境界入力と未完了成分を保持し、直後の非密集窓が観測されれば区間を出力する。 スキャン間隔 Δ は新たに観測可能となった窓の評価頻度を制御し、明示的な終端通知で尾部を確定する。 26条件を各5回、独立プロセスで測定し、生結果と実行環境を保存した。 合成ストリームと二つのCASASデータセットで、逐次出力とバッチ出力が完全に一致した。 アブレーションの入力ではFullがNaiveに対して133.0倍高速だった。 $\Delta=24$、窓幅24のCASAS実行では、保持入力は最大48行、終了確認後のスケジューリング待ちは最大23スロットだった。 この待ちは計算・待ち行列時間を含まない。事例は部屋ラベルの共起を示すものであり、行動順序や活動認識には別途検証が必要である。

---

## Notes / TODO

- [x] 状態を保持する逐次手順、境界・EOF・出力一致・EOF前出力の検証
- [x] 現行コードで26条件×5回再計測、環境・生ログ・標本標準偏差の保存
- [ ] 実負荷下の実時間レイテンシ評価（今後の課題）
- [ ] 活動アノテーションによる行動解釈の検証（今後の課題）
- [ ] 共著者による確認と提出状況の確認

測定run: `arob-20261128-streaming-v1`。再現手順は `paper/reproducibility_appendix/arob2027.md`。
