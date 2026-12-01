# Apriori-Window

Exact mining of dense itemset intervals using a sliding window — in one dimension (time series) and multiple dimensions (spatio-temporal).

[Apriori-Window Pair](apriori_window_pair/README.md) adds fixed-lag and lag-range
relations between two itemsets, such as `{A,C} → B`. Each start counts once,
requiring only the antecedent time inside the observation window. The consequent
may occur outside it, within the specified lag range. Both modes first run
ordinary Apriori-Window, then prune by dense windows of the left itemset and
smaller directed patterns. Lag matching filters antecedent posting lists, then
applies Scan Stride Skipping. At lag 0, the CLI returns distinct ordinary co-occurring itemsets.

---

## Papers

### Master's thesis — batch and multidimensional streaming

[Thesis source and reproduction guide](paper/高安奏多/README.md).
Batch is the default setting; experiment D evaluates temporally ordered streaming
under the same exact density definition. Experiments A–E use fresh inputs and runs,
independent ground truth, uncapped pattern lengths, and separate best parameter
settings for pattern F1 and covered-region Jaccard.

The [streaming API](apriori_window_md/doc/streaming.md) uses inclusive watermarks
and retains open components across scans. `--window-span` accepts the thesis's
closed span W; the existing `--window` accepts W+1 bins.

```bash
cargo build --manifest-path apriori_window_md/Cargo.toml --release --bin md_stream
apriori_window_md/target/release/md_stream \
  --input experiments/data/<input.tsv> --window-span 4,3,3 \
  --threshold 3 --scan-interval 10
```

### DSAA 2026 — Multi-Dimensional Apriori-Window

> "Multi-Dimensional Apriori-Window: Exact Mining of Dense Itemset Regions over Arbitrary Dimensions"

Given spatio-temporal transaction data, finds every itemset and every spatio-temporal window in which it occurs densely — simultaneously and exactly.

**Crate**: `apriori_window_md/`

```bash
cd apriori_window_md && cargo build --release
./target/release/md_pipeline run \
  --input ../experiments/data/<input.tsv> \
  --n-dims 3 --window 24,4,4 --threshold 15
```

Reproducing experiments:

```bash
python3 experiments/run/run_ex1_v2.py        # EX-1: exactness verification
python3 experiments/run/run_ex2_extended.py  # EX-2: scalability
python3 experiments/figures/gen_fig_ex1_heatmap.py
```

---

### AROB 2027 — Streaming Apriori-Window

> "Streaming Apriori-Window: Mining Dense Patterns from Streaming Data for Autonomous Agent Monitoring"

Exact stateful event-stream mining with scan interval Δ. The miner retains W boundary rows and unfinished components, emitting each completed dense interval once. See the [streaming API and JSONL CLI](apriori_window_1d/doc/streaming.md) and [AROB reproducibility instructions](paper/reproducibility_appendix/arob2027.md).

**Crate**: `apriori_window_1d/`

```bash
cd apriori_window_1d && cargo build --release
cargo run --release --bin streaming_benchmark -- \
  ../dataset/casas/hh113_1h.txt 24 10 4
```

---

## Repository layout

```
apriori_window_1d/   1D streaming algorithm (AROB 2027)
apriori_window_md/   Multi-dimensional batch and streaming algorithms
apriori_window_pair/ Fixed-lag and lag-range itemset pairs (Rust, Python, oracle)
dataset/             Datasets (casas/, chicago_crime/, nyc_311/, ...)
experiments/         Historical suites and fresh thesis pipeline (thesis/)
paper/               LaTeX sources and drafts, including 高安奏多/
doc/                 Research notes and algorithm comparisons
Presentation/        DSAA 2026 slides
```

---

## Build

Verified with [Rust](https://rustup.rs/) 1.88.0. The thesis experiment guide lists
the Python, Java and TeX dependencies used for evaluation and document builds.

```bash
# 1D
cd apriori_window_1d && cargo build --release

# Multi-dimensional
cd apriori_window_md && cargo build --release
```

For the pair miner, from the repository root:

```bash
cargo run --release --locked --manifest-path apriori_window_pair/Cargo.toml -- \
  --input apriori_window_pair/examples/baskets.txt --window-span 3 --threshold 2

# Combine occurrences whose lag is anywhere in the inclusive range 1..3.
cargo run --release --locked --manifest-path apriori_window_pair/Cargo.toml -- \
  --input apriori_window_pair/examples/lag_range.txt \
  --window-span 6 --threshold 2 --min-lag 1 --max-lag 3
```

---

## License

MIT
