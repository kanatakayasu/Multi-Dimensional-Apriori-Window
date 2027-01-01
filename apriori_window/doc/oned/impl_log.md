# Implementation log

## 2027-01-01 パッケージ統合

共通処理・1D・MD・Laggedを `apriori_window/` に統合した。
新しい入口・API対応表は [統合構成](../../../docs/decisions/implementation-layout.md)、
検証は [統合記録](../../../docs/maintenance/package-integration-20270101.md) を参照。
以下の過去の実装記録・計測結果は当時の構成に対応する。

## 2026-11-28 — Exact stateful AROB streaming

- Prototyped direct-count streaming in `apriori_window/python/multidim/arob_streaming_reference.py`,
  then implemented `StreamMiner` in Rust.
- Added a restricted-start version of the Full kernel, retaining the existing
  batch API and its padding convention.
- Added persistent unfinished components, W-row boundary retention, immutable
  exactly-once output, explicit EOF finalization, and error handling.
- Added `aw_stream` with incrementally flushed JSONL; converted the legacy
  `streaming_benchmark` to use the stateful implementation.
- Added an isolated measurement worker and a 26-condition, five-repeat runner
  that saves configuration, source snapshots, environment, raw output, RSS,
  standard deviations, input fingerprints and exact result comparisons.
- Validation: 1D Rust 20 tests, MD Rust 28 tests, Pair Rust 42 tests; combined
  Python suite 383 tests. All passed. Strict 1D Clippy (all targets/features)
  passed. The initial new-test style lint was fixed before the measurements.
- The streaming-specific checks include empty input, W longer than input,
  thresholds above window capacity, duplicate items, optional pattern caps,
  long components, absent pending patterns, overlapping coverage, repeated
  scans, EOF flags, and pre-EOF CLI output.

Measurement results are recorded under run `arob-20261128-streaming-v1` and linked
from `paper/2_AROB2027/README.md`.
