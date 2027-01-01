# AROB 2027 — Abstract Draft

2026-12-21同期。以下は現在の英日原稿に掲載しているアブストラクトの写し。LaTeXの改行と記号表記だけをMarkdown向けに整形している。

## Initial Abstract Submission Info（当初の提出情報）

- Deadline: 2026-10-28 (UTC 24:00)
- Format: English, 400–600 words, no figures or references
- Submission: EasyChair
- 上記は従来のアブスト提出用草案の情報。以下は現在の論文掲載版であり、400–600語版へ加筆したものではない。

## Title

Streaming Apriori-Window: Mining Dense Patterns from Streaming Data for Autonomous Agent Monitoring

## Keywords

Data Streaming Mining, Dense Pattern Mining, Sensor Data Analysis, Behavior Analysis, Intelligent Monitoring

---

## Abstract

Autonomous AI systems and robotic agents generate streams of sensor events whose co-occurrence patterns reveal behavioral regularities. Understanding when these patterns densely co-occur, not merely whether they exist globally, is essential for real-time monitoring, anomaly detection, and adaptive control. Local pattern mining methods use different gap, periodicity, and interval-support criteria. We propose Streaming Apriori-Window, a dense interval mining algorithm for event streams parameterized by a scan interval Δ. The algorithm identifies maximal intervals whose sliding windows meet an itemset occurrence threshold. For ordered, immutable input, intervals are confirmed once their dense start-point components close; future events cannot invalidate these outputs. Two speedup techniques, Scan Stride Skipping and Apriori Interval Pruning, reduce processing cost. We report a preliminary repeated-batch timing study (EX-1), a batch scalability study (EX-2), an ablation study (EX-3) examining both techniques, and batch extraction of local co-occurrences from CASAS smart home sensor data (EX-4). Separate checks compare complete streaming and batch outputs. The CASAS patterns admit possible behavioral interpretations, while activity recognition and real-time monitoring latency remain to be evaluated.

---

## 日本語訳

自律AIシステムおよびロボットエージェントが生成するセンサイベントストリームの共起パターンは、行動の規則性を捉える手掛かりとなる。パターンが全体で頻出するかだけでなく、いつ密集して共起するかを理解することは、リアルタイム監視・異常検知・適応制御に重要である。局所パターンマイニングの既存手法は、ギャップ・周期性・区間サポートに異なる基準を用いる。本稿では、スキャン間隔 Δ をパラメータとする Streaming Apriori-Window を提案する。提案手法は、スライディングウィンドウ内のアイテムセット出現数が閾値を満たす最大区間を特定する。入力が時刻順に到着して変更されないとき、密集開始点成分が閉じれば区間を確定でき、将来のイベントで出力が無効化されない。Scan Stride Skipping と Apriori Interval Pruning により計算コストを削減する。予備的な反復バッチ計時（EX-1）、バッチのスケーラビリティ評価（EX-2）、両高速化技術のアブレーション（EX-3）、CASASセンサデータのバッチ共起抽出（EX-4）を報告する。これらとは別に、ストリーミングとバッチの完全な出力を比較する。CASASの共起には行動上の解釈が可能だが、行動認識と実時間の監視遅延の評価は今後の課題である。

---

## Word Count

172 words（空白区切り。ハイフンでつながる語とΔはそれぞれ1語として計数）。
現在の論文掲載版をそのまま反映しているため、当初の400–600語という提出用草案の文字数条件は満たさない。

## 同期元

- 英語: [eng/main.tex](../eng/main.tex) の `\abstract`
- 日本語: [jpn/main.tex](../jpn/main.tex) の `\abstract`
- 本ファイルへの反映に際し、論文原稿・PDF・フォント設定は変更していない。
