# Implementation log

## 2026-11-28 — Exact stateful AROB streaming

- Prototyped direct-count streaming in `apriori_window_md/python/arob_streaming_reference.py`,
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
from `paper/reproducibility_appendix/arob2027.md`.
