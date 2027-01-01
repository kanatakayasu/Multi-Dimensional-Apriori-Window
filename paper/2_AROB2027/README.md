# AROB 2027 — Streaming Apriori-Window

原稿は `eng/`・`jpn/`、要旨・書誌・書式の確認記録は `doc/` に置く。
以下の再現手順は旧 `paper/reproducibility_appendix/arob2027.md` から集約した。

## Reproducibility

Run: `arob-20261128-streaming-v1`.
[Measured results](../../experiments/reports/arob-20261128-streaming-v1/summary.md)
and [streaming API](../../apriori_window_1d/doc/streaming.md).

```sh
cargo build --manifest-path apriori_window_1d/Cargo.toml --release --locked --bin arob_worker --bin aw_stream
python3 experiments/run/arob_remeasure.py --run-id arob-new-run
python3 tools/scripts/gen_figs.py --arob-report experiments/reports/arob-new-run/report.json
```

The runner reads `experiments/configs/arob2027.json`, uses five independent
processes per condition, fixes Rayon to one thread, and shuffles all trial
conditions with a recorded seed. It initializes the Rayon pool before timing;
there is no mining warmup. The generated input uses the documented LCG and seed
42. CASAS files retain blank time slots and have recorded SHA-256 hashes.

The 26 conditions consist of:

- EX-1: six streaming scan intervals and one batch reference on T=10,000,
  N=20, W=24, θ=10, with no pattern-size cap.
- EX-2: five stream lengths through T=10,000,000 and four item counts through
  N=96, in batch mode with W=120, θ=10 and no cap.
- EX-3: Naive / Stride-only / Pruning-only / Full on T=100,000, N=48, W=120,
  θ=50 and no cap. All variants retain ordinary Apriori candidate filtering.
- EX-4: batch and streaming Δ=24/96 for hh113 and mv001, W=24, θ=14/18,
  maximum pattern size four. Reported multi-item pattern totals omit singletons.

`runs/<run-id>/` contains every worker JSON and stderr, invocation configuration,
source snapshots, execution order, input hashes and compiler/machine details.
`experiments/reports/<run-id>/` contains the report and trial-level metadata;
`experiments/registry/experiments.csv` has one entry per experiment stage.
Raw logs are not substituted with historical paper values.

Runtime excludes loading/generating input, fingerprinting, sorting, and JSON
serialization. Streaming runtime includes ingestion copies, deduplication,
component management and result collection. Batch runtime covers the batch
kernel. Peak RSS is measured by `/usr/bin/time -l` for the entire worker process,
including the preloaded input, collected outputs and final JSON construction.
It is not a measurement of just the incremental state.

Confirmation delay is `emitted_at - (end + 1)` in discrete slots for records not
requiring EOF. It measures scheduling after closure, not elapsed wall-clock
latency or the duration of an ongoing component. The runner also records
`max_buffered_events` and `max_open_components`; retained row counts do not
measure allocated capacity or temporary kernel structures.

All replicas within each of 12 identical-input groups are compared as complete
sorted pattern/interval lists, not just counts. The first output in each group
is stored as its reference; subsequent outputs give 118 comparisons across 130
measurements. Groups containing streaming and batch modes verify their exact
equality; the four ablation variants share another group. EX-2 groups establish
repeatability of the Full output. Independent direct-count small-input tests
provide a separate correctness reference.

Reported error bars are sample standard deviations over the five process
measurements. Speedups are ratios of mean runtimes. These repetitions quantify
timing variation on a fixed input, not variation across datasets or RNG seeds.
