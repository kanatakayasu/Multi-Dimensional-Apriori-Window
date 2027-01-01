# AGENTS.md — apriori_window

This is the canonical development guide for all coding assistants. `CLAUDE.md`
imports this file. The root README is the user-facing entry point; detailed
experiment and manuscript instructions live beside the relevant work.
Apply the user’s latest instructions and any more specific `AGENTS.md`.

## Architecture and invariants

- `apriori_window/` is one Rust package, one lockfile and one build target.
- `src/common/`: shared interval operations, candidate joins, counters and basket input.
- `src/oned/`: ordinary Apriori-Window and stateful event-stream mining.
- `src/multidim/`: multidimensional batch and streaming APIs; uses `common`.
- `src/lagged/`: Lagged Apriori-Window (formerly Pair); uses ordinary 1D preprocessing.
- `src/cli/` implements `aw 1d`, `aw md`, `aw lagged` (`pair` alias).
  `src/bin/` also retains the legacy CLI/worker names and their argument formats.
- Independent Python references are in `python/multidim/` and `python/lagged/`.
  They must not depend on optimized Rust internals.
- Preserve module APIs; `oned::util`, `oned::interval` and `oned::metrics` re-export
  shared modules. MD candidate generation keeps its deterministic sorted order.
- Paper windows use the closed span W. MD `--window-span` accepts W;
  the existing `--window` accepts B=W+1 bins. Do not interchange them.
- Streaming retains boundary rows and unfinished components and requires explicit EOF.
  See `apriori_window/doc/{oned,multidim}/streaming.md` for API semantics.
- Pair support counts each qualifying antecedent once. Only the antecedent must
  be inside the observation window; a consequent may be outside it within the
  specified lag range, including lags greater than W. Ordinary AW preprocessing
  prunes the left side; ordinary density of the right side is not required.
- Pair `--min-lag` and `--max-lag` must be provided together, without `--lag`.
  `--lag 0` / range `0..0` returns distinct ordinary itemsets; `0..k` for k>0
  returns directed pairs. See `apriori_window/doc/lagged/design.md` and `impl_log.md`.

## Work and Git conventions

- Use `main` as the maintained base. For a PR, create a short-lived branch from
  `main` and target `main`; delete it after integration. Do not recreate `dev_takayasu`.
- One commit per intent; separate prototype, port, tests and documentation.
- Make changes within the requested scope; preserve unrelated working-tree edits.
- Never commit API keys or credentials.
- Development rules and the test baseline belong here, not in duplicate README
  or CLAUDE sections. Keep folder READMEs only where they provide useful local instructions.

## Build and tests

Run from the repository root. Rust 1.88.0 was used for the recorded baseline.

```sh
cargo build --manifest-path apriori_window/Cargo.toml --release --locked
make test-rust
make test-python
make test
```

`make test-rust` runs the package and separate instrumentation checks.
`make test-python` runs unified CLI, MD, Lagged, thesis, ICCDE, TAIMMA and
preprocessing suites. Tests do not run research benchmarks.
Use targeted tests while editing and the required full checks before pushing.

The pre-integration baseline was Rust 109 and Python 516 (2027-01-01).
Integration verification is recorded in `docs/maintenance/package-integration-20270101.md`.
macOS RSS tests require access to sysctl. Do not mistake a denied measurement
for an algorithm failure. Two existing `esda` deprecation warnings are expected.

## Experiments and evidence

- Use `experiments/README.md` for run IDs, selected configurations and preprocessing.
- `experiments/common.py` owns hashing, JSON output, statistics and RSS parsing.
  New callers import it directly; preserve the older `thesis.runtime` exports.
- Thesis `report.py` aggregates runs and updates the registry; `report_tables.py`
  and `report_figures.py` render outputs. Preserve imports from `report.py`.
- `experiments.thesis.manuscript` selects archived measurements for the current thesis.
- Include shared modules in source snapshots for new runs. Do not rewrite frozen
  inputs, source snapshots, binaries, measured results or historical hashes.
- Store raw logs in gitignored `runs/`, retained reports in `experiments/reports/`,
  and run status in `experiments/registry/experiments.csv`.
- Retain `experiments/taimma/`: current ICCDE code imports its generation and measurement utilities.

## Manuscript scope

- ICCDE’s local `paper/3_ICCDE2027/AGENTS.md` governs editing and synchronization.
  Japanese is the source of content; English and Word each require explicit
  synchronization instructions. Use the paper README for current submission files.
- ICCDE’s old EX-1–5/POERMH runs use the former both-times-in-window definition.
  Do not report them as measurements of the current antecedent-window definition.
  Keep excluded Dense-profile and EX-4 measurements as evidence.
- The thesis in `paper/5_修士論文/` covers multidimensional **batch** mining.
  Main A/B/C use archived A2/B/E; archived A1/C are 1D appendices. Archived D
  streaming remains implemented but is outside the thesis. Do not impose a
  maximum pattern length. Distinguish completed real-data conditions from timeouts,
  disclose dimensional-comparison confounders, and attribute the 128.2× result to 1D.
- Thesis reproduction: `python3 -m experiments.thesis.manuscript`.
  Consult the thesis README and `apriori_window/doc/multidim/evaluation.md`.
- AROB concerns 1D streaming; DSAA concerns multidimensional batch mining.
  Reproduction instructions are in the paper README or experiment guide.

## Roles

### Architect
- System design and algorithm planning
- Task decomposition into modules
- Documents design decisions in `docs/decisions/` and implementation details in `apriori_window/doc/`
- Ensures Phase1/Phase2 design constraints are maintained

### Researcher
- Literature review and baseline evaluation
- Maintains paper-specific `research/` and comparative-method records in `doc/`
- Documents comparative method properties and limitations
- Identifies gaps in experiment definitions under `experiments/`

### Coder
- Implements features following Python → Rust workflow
- Python prototypes and independent references in `apriori_window/python/multidim/`
- Rust implementations in `apriori_window/src/{common,oned,multidim,lagged}/`
- Must not break the Python and Rust tests (see Build and tests)
- Uses `/impl-feature` skill for structured implementation

### Experimenter
- Runs the documented pipelines in `experiments/`
- Uses configs in `experiments/configs/`
- Records results in `experiments/registry/experiments.csv`
- Outputs to `runs/` (gitignored) and aggregates to `experiments/reports/`
- Uses `/run-experiment` skill

### Writer
- Drafts and revises paper in `paper/`
- Generates figures via `tools/scripts/gen_figs.py`
- Maintains reproducibility instructions in each paper’s `README.md`
- Uses `/write-paper` skill

### Consistency Checker (AROB 2027)
Verifies that `paper/2_AROB2027/` is internally consistent and aligned with the implementation.
Run this agent before any submission or major revision.

**1. Proper noun consistency**
Check every occurrence in `paper/2_AROB2027/**/*.tex` and `paper/2_AROB2027/doc/abstract_draft.md`:

| Must use | Must NOT use |
|----------|-------------|
| Streaming Apriori-Window | Apriori-Window 1D, Multi-Dimensional Apriori-Window |
| Scan Stride Skipping | stride skipping, ScanStride, scan-stride |
| Apriori Interval Pruning | interval pruning, AprioriPruning |
| Naive / Stride-only / Pruning-only / Full | other variant names |
| event, event stream | transaction, transactional database |
| Δ (scan interval) | n |
| W (window size), θ (threshold), T (stream length), N (item count) | alternative variable names |

**2. AROB vs DSAA terminology isolation**
- AROB paper must not use DSAA-specific terms (e.g., multi-dimensional, grid, spatial, n-dims)
- arxiv:2604.24122 is cited as a self-citation for the preliminary study (`\cite{takayasu2025arxiv}`)

**3. Implementation alignment**
Cross-check paper algorithm descriptions against `apriori_window/src/oned/` and `src/common/`:
- "Full (proposed)" → `find_dense_itemsets` in `oned/apriori.rs`
- "Naive" → `find_dense_itemsets_naive`
- "Stride-only" → `find_dense_itemsets_stride_only`
- "Pruning-only" → `find_dense_itemsets_pruning_only`
- Confirm parameter names in function signatures match paper notation (Δ, W, θ, T, N)
- Confirm Scan Stride Skipping matches `oned/apriori.rs` / `common/interval.rs`
- Confirm Apriori Interval Pruning description matches the (k−1)-subset interval intersection logic

**4. Experiment number consistency**
Verify claimed numbers against actual benchmark output:
- Current run: `arob-20261128-streaming-v1`; source: `experiments/reports/arob-20261128-streaming-v1/report.json` (26 conditions × 5 independent processes).
- EX-3 ablation: Full=23.93 ± 0.59 ms; Stride-only 35.0× vs Naive, Pruning-only 12.8×, Full 133.0× (ratios of mean runtimes).
- EX-4 dataset stats: hh113 T=48,901 θ=14 → 26 patterns; mv001 T=139,033 θ=18 → 34 patterns (sizes 2–4). Including singletons: 33 patterns/1,069 intervals and 41 patterns/1,283 intervals.
- EX-1/EX-4: streaming outputs equal batch, compared as complete pattern/interval lists. EX-2 checks repeated Full outputs.
- Do not reuse historical performance values without the corresponding run metadata.

**5. Abstract format rules**
- Word count: 400–600 English words
- No em dashes (`—` or `---`) in abstract text
- No bare numeric sets like `{1, 6, 24, 96, T}` in abstract
- EN and JA paragraphs correspond paragraph-by-paragraph in content and numbers

## Skills

See `.agents/skills/` for available skills:
- `/impl-feature` — New algorithm feature (Python prototype → Rust)
- `/run-experiment` — Execute benchmark suite
- `/debug-test` — Debug failing tests
- `/write-paper` — Paper writing and revision
- `/git-workflow` — Commit and PR workflow
