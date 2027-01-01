# ICCDE EX-1: pattern/coverage agreement and native cost

Completed and audited: 40 common encoded inputs, 88,000 grid settings,
9,640 native/reference checks, 600 successful fresh-process timing trials.
Each timing process averages 884 complete mining calls, rebuilding all indexes and outputs.

| Method / interpretation | Mean pattern F1 | Mean coverage Jaccard | Mining time (ms) | Peak RSS (MiB) |
|---|---:|---:|---:|---:|
| Full | 1.000000 | 1.000000 | 0.051077 | 2.654 |
| G-LSP / pairs-strict / min1 | 0.577129 | 0.594664 | 0.015968 | 2.192 |
| SSPMTW / nonoverlap | 0.958333 | 0.636911 | 0.006983 | 2.145 |

F1 averages 40 inputs; Jaccard excludes one empty-ground-truth input and averages 39.
Baseline settings maximize F1, breaking ties by Jaccard. Costs include mandatory preprocessing.
This restricted atomic-input comparison uses our Rust reconstructions, not author implementations.
Full is exact for the stated task but is not the fastest or lowest-RSS method in this experiment.

SSPMTW reaches F1=1 after excluding self-transitions, while Jaccard is 0.667526.
Adding a count floor of 6 to G-LSP raises F1 to 0.980000, with Jaccard 0.643187.
Disabling confidence at otherwise fixed primary G-LSP settings lowers F1 to 0.552554 and leaves
GT-pattern Jaccard unchanged. Differences must not be attributed to confidence alone or to incorrect baseline outputs.

See [full interpretation, sensitivities and reproduction](../../../paper/3_ICCDE2027/doc/ex1_interval_results.md),
[report](report.json), [audit](audit.json), [manifest](manifest.json),
[timings](timings.jsonl), and [separate counter run](counters.json).
Frozen raw inputs, evidence, grids, outputs, sources and binaries remain in
`runs/iccde-20261204-local-interval-cost-v1/`.
