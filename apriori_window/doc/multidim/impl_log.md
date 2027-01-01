# Implementation log

## 2027-01-01 パッケージ統合

共通処理・1D・MD・Laggedを `apriori_window/` に統合した。
新しい入口・API対応表は [統合構成](../../../docs/decisions/implementation-layout.md)、
検証は [統合記録](../../../docs/maintenance/package-integration-20270101.md) を参照。
以下の過去の実装記録・計測結果は当時の構成に対応する。

## 2027-01-01 — Shared Apriori candidates

- Reuse 1D candidate generation and subset pruning through the existing dependency.
  Keep `md_apriori::generate_candidates` sorted and unique, and retain both public import paths.
- Move the MD crate's direct itertools dependency to dev-dependencies; it remains used by the independent test oracle.
- Verify duplicate parents, signed item IDs, deterministic ordering and missing-subset pruning.
- Full repository verification: Rust 109 passed (MD 32), Python 516 passed.
  Frozen measurements and manuscript files remain unchanged; no research mining was rerun.

## 2026-12-05 — Shared utility implementation

- Replace duplicate sorted-list, interval-intersection and bound helpers in `src/util.rs`
  with re-exports from the existing 1D dependency; preserve the public MD import paths.
- Add public-API checks for closed endpoints, duplicate positions and empty inputs.
- Rust: 108 passed across the three crates (MD 31, including three added tests).
- Python: 508 passed across MD, thesis, Pair, ICCDE and TAIMMA suites.
- Repository-wide experiment/tool cleanup: `docs/maintenance/repository-refactor-20261205.md`.
  Mining semantics, frozen measurements and submission files are unchanged.

## 2026-11-19 — Multidimensional streaming specialization

- Added the Python exhaustive protocol prototype, then the Rust `MdStreamMiner`.
- Reused the existing multidimensional batch kernel on retained boundary input.
  Batch and AROB implementations were not changed.
- Added inclusive watermarks, open dense-left components, exact-once closed
  interval emission, boundary-history eviction and explicit EOF handling.
- Added a line-by-line TSV `md_stream` CLI with JSON Lines output. Scan frequency
  is measured in time bins; same-bin transactions are received together.
- Verification: existing 1D Rust tests 11/11; existing multidimensional Rust tests
  17/17; new streaming integration tests 7/7 and rustdoc test 1/1; Python tests
  26/26 including 16 cross-language CLI cases. The exhaustive Rust oracle checks
  1–4 dimensions, 8 input variants and 4 scan intervals against batch and stream.
- Clippy without `-D warnings` completed with warnings only in existing files.
  Strict Clippy failed on those pre-existing warnings; they were not changed.
- No research benchmarks or real-data experiments were run. Performance claims
  and thesis measurements await the separately planned experiment reruns.

The old implementation skill's `apriori_window_suite`, Phase 2 and test-count
references do not exist in the current tree. Prototype/tests/documentation live
in the current multidimensional crate; its actual baseline tests are preserved.

## 2026-11-19 — Selected follow-up items 2, 3, 5, 6, 9, 10

- Added closed-span-to-bin conversion and `--window-span` to both MD CLIs.
  Legacy bin-count inputs retain their meaning. Thesis experiments are uncapped;
  removed the new streaming CLI cap and thesis experiment E's length-3 setting.
  Existing API cap parameters remain for compatibility and are not used by the
  thesis paths (MD None; 1D usize::MAX).
- Prototype-defined candidate starts and evaluation conventions in Python,
  then ported dense-start recovery to Rust. Both 1D and MD convert coverage
  before intersecting; their singleton vs immediate-subset policies are unchanged.
- Fixed MD candidate-path stride disabling and default-3D CLI flag routing.
- Added compile-time window counters, uncapped isolated ablation workers,
  per-process peak RSS, exact interval-list comparison and separate pattern /
  interval counts. Timed and counted runs use separate builds and processes.
- Added boundary/empty-GT/region rules and matched the thesis definitions.
- Tests: 1D Rust 12 passed; MD Rust 28 passed without metrics and 29 with metrics
  (including doctest; the isolated counter child is not counted twice). Python
  39 passed, including RSS collection and cross-language CLI checks. MD oracle
  coverage includes all four variants in 1–4 dimensions. 1D variant tests span
  12 fixtures, 3 window widths and 3 thresholds.
- macOS `/usr/bin/time -l` was blocked by sandbox sysctl access. The small Python
  test suite passed after approved execution outside the sandbox. No research
  experiment was run. Ordinary Clippy completed; strict Clippy still fails on
  pre-existing warnings in the existing crates, with none in added code.
- Thesis PDF rebuilt successfully (46 pages). Existing bibliography stylesheet
  and URL/achievement layout warnings remain. Title, complexity and deferred
  dimension-comparison design were left unchanged. Item 4 was explained only.

## 2026-11-19 — Uncapped reference and common immediate-subset pruning

User-selected follow-up items (latest list): 1, 2, 3, 4 and 9.

- Prototyped 1D immediate-subset pruning in `python/apriori_reference.py`, then
  changed Rust Full and Pruning-only to intersect every (k−1)-subset's dense
  starts. Full now computes singleton intervals once, reusing the output.
- Added `python/exact_reference.py`: uncapped vertical transaction-ID DFS,
  globally necessary support pruning and direct counting of all containing
  window starts. It neither calls the Rust solver nor takes its output as GT.
  Duplicate coordinates retain separate IDs. CLI emits covered intervals as
  JSONL one pattern at a time. The worst-case exponential output remains.
- Removed length caps from run_ex1_v2, run_ex2_extended and
  run_ex2_scalability_v4, and the 50-pattern diagnostic cap. Diagnostic
  occurrences now intersect all pattern items, including singleton/long sets.
- Connected independent GT to run_ex1_v2 and assert proposed-pattern equality.
  Corrected its local paths/import setup as required by that integration.
  Its legacy dense-start region metric is explicitly labeled, and external
  wrappers/full thesis evaluation integration remain separate work.
- Removed GT singleton injection/filtering from native block pattern scoring.
  Added independent F1/Jaccard parameter selection and native block-to-covered-
  cell conversion in evaluation.py; every trial score is retained. Conditional
  known-pattern localization has no pattern F1. Updated thesis experiment A.
- Verification: 1D Rust 14 tests and MD Rust 29 tests passed with all features
  (43 total; isolated counter subprocess not counted twice). Python 64 tests
  passed; the affected six legacy-runner tests passed again after guarding
  against selecting an undeclared zero-block parameter. Tests cover long
  patterns, >50 GT patterns, 40-item sparse enumeration, duplicate rows, Python /
  Rust parity, separate parameter optima, and independent-GT mismatch rejection.
- Scoped rustfmt and diff checks passed. Ordinary 1D Clippy completed with
  pre-existing warnings; no new-code warnings. Thesis PDF rebuilt to 47 pages,
  with existing bibliography/URL/achievement layout warnings unchanged.
- No research experiments, existing result reuse, commits or AROB edits.
