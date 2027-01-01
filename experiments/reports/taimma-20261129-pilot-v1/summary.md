# TAIMMA EX-3 / EX-4: taimma-20261129-pilot-v1

**Pilot; not main results.** 18/90 processes recorded. Statuses: `{'ok': 18}`.

Each successful condition is averaged within each input seed first, then summarized as mean ± sample SD between seeds. A seed contributes to runtime summaries only when all its timing repetitions complete. Instrumented runs are separate and are never included in runtime summaries.

The closed window is [s,s+W]. Support counts distinct antecedent times with at least one simultaneous consequent in the inclusive lag range, with both endpoints in the window. Shared items and self-transitions are allowed. No pattern-size cap is applied. All successful runs are checked against the complete sorted output, including both start components and coverage.

Mining time includes the ordinary Apriori-Window prepass, postings/cache construction, directed search, result collection and sorting. Input parsing and result serialization are excluded and recorded separately in worker wall time. Harness wall time additionally includes process startup and monitoring. Peak RSS includes input and retained output. Worker processes run serially with one Rayon thread; no cache flush or hidden warmup.

Environment: Apple M2 Max; macOS-26.6.2-arm64-arm-64bit-Mach-O; RAM 64.0 GiB. Release build, Rust `rustc 1.88.0 (6b00bc388 2025-06-23)`.

EX-4 compares Full with Parent-only, an internal ablation. External/EX-2 methods have not been measured in this run. Ordinary Apriori-Window is a component of the proposed framework.

## EX-3: directed mechanisms

All profiles use T=100000; N=24, W=120, θ=10, G=[1,12]. The shuffled control preserves exact item counts and the basket-size histogram.

| Profile | Variant | Total s | Prepass s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|---:|
| localized | No-interval | unavailable | unavailable | 0.0 | None | 0/1 |
| localized | Left-only | unavailable | unavailable | 0.0 | None | 0/1 |
| localized | Parent-only | 1.910 ± 0.000 | 0.000 ± 0.000 | 35.2 | 7859 | 1/1 |
| localized | Full | unavailable | unavailable | 0.0 | None | 0/1 |
| localized | Start-scan | unavailable | unavailable | 0.0 | None | 0/1 |
| misaligned | No-interval | 1.188 ± 0.000 | 0.000 ± 0.000 | 28.3 | 5045 | 1/1 |
| misaligned | Left-only | unavailable | unavailable | 0.0 | None | 0/1 |
| misaligned | Parent-only | unavailable | unavailable | 0.0 | None | 0/1 |
| misaligned | Full | unavailable | unavailable | 0.0 | None | 0/1 |
| misaligned | Start-scan | unavailable | unavailable | 0.0 | None | 0/1 |
| fragmented | No-interval | unavailable | unavailable | 0.0 | None | 0/1 |
| fragmented | Left-only | unavailable | unavailable | 0.0 | None | 0/1 |
| fragmented | Parent-only | unavailable | unavailable | 0.0 | None | 0/1 |
| fragmented | Full | unavailable | unavailable | 0.0 | None | 0/1 |
| fragmented | Start-scan | unavailable | unavailable | 0.0 | None | 0/1 |
| dense | No-interval | unavailable | unavailable | 0.0 | None | 0/1 |
| dense | Left-only | unavailable | unavailable | 0.0 | None | 0/1 |
| dense | Parent-only | 23.995 ± 0.000 | 0.000 ± 0.000 | 308.2 | 67454 | 1/1 |
| dense | Full | unavailable | unavailable | 0.0 | None | 0/1 |
| dense | Start-scan | unavailable | unavailable | 0.0 | None | 0/1 |
| shuffled | No-interval | unavailable | unavailable | 0.0 | None | 0/1 |
| shuffled | Left-only | unavailable | unavailable | 0.0 | None | 0/1 |
| shuffled | Parent-only | unavailable | unavailable | 0.0 | None | 0/1 |
| shuffled | Full | 0.611 ± 0.000 | 0.036 ± 0.000 | 17.3 | 868 | 1/1 |
| shuffled | Start-scan | 1.318 ± 0.000 | 0.074 ± 0.000 | 18.0 | 868 | 1/1 |

![EX-3 runtimes](ex3_ablation.png)

### Mechanism counters

Counters are means over one instrumented process per input seed. Candidate totals refer to each configuration’s own candidate population; generated counts precede parent/range checks, while rejected left extensions count attempts before deduplication. Smaller candidate-start totals do not imply fewer posting entries read. The current matcher scans full posting lists of surviving candidates.

| Profile | Variant | Generated | Evaluated | Candidate starts | Components r | Clipped pieces h | Endpoints |
|---|---|---:|---:|---:|---:|---:|---:|
| localized | No-interval | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| localized | Left-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| localized | Parent-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| localized | Full | 88,817.0 | 12,536.0 | 41,454,230.0 | 643,414.0 | 3,736,442.0 | 3,456,157.0 |
| localized | Start-scan | 88,817.0 | 12,536.0 | 41,454,230.0 | 643,414.0 | 0.0 | 0.0 |
| misaligned | No-interval | 126,197.0 | 18,226.0 | 1,822,581,774.0 | 18,226.0 | 5,183,319.0 | 8,529,645.0 |
| misaligned | Left-only | 56,931.0 | 13,678.0 | 273,977,287.0 | 1,268,976.0 | 3,363,549.0 | 4,178,218.0 |
| misaligned | Parent-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| misaligned | Full | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| misaligned | Start-scan | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| fragmented | No-interval | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| fragmented | Left-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| fragmented | Parent-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| fragmented | Full | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| fragmented | Start-scan | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | No-interval | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | Left-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | Parent-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | Full | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| dense | Start-scan | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shuffled | No-interval | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shuffled | Left-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shuffled | Parent-only | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shuffled | Full | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| shuffled | Start-scan | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

### Ordinary prepass ablation

Directed search is Full in every row. The complete ordinary output is also checked across variants. These are fresh TAIMMA measurements, not transferred AROB results.

| Profile | Ordinary variant | Prepass s | Total s | Ordinary window evaluations |
|---|---|---:|---:|---:|
| localized | Full | unavailable | unavailable | 45499 |
| localized | Naive | unavailable | unavailable | unavailable |
| localized | Stride-only | unavailable | unavailable | unavailable |
| localized | Pruning-only | unavailable | unavailable | 3099663 |
| misaligned | Full | unavailable | unavailable | unavailable |
| misaligned | Naive | unavailable | unavailable | unavailable |
| misaligned | Stride-only | unavailable | unavailable | 51293 |
| misaligned | Pruning-only | unavailable | unavailable | unavailable |
| fragmented | Full | unavailable | unavailable | unavailable |
| fragmented | Naive | 0.809 ± 0.000 | 1.503 ± 0.000 | unavailable |
| fragmented | Stride-only | 0.029 ± 0.000 | 0.700 ± 0.000 | unavailable |
| fragmented | Pruning-only | unavailable | unavailable | unavailable |
| dense | Full | unavailable | unavailable | unavailable |
| dense | Naive | unavailable | unavailable | 52641514 |
| dense | Stride-only | unavailable | unavailable | unavailable |
| dense | Pruning-only | unavailable | unavailable | unavailable |

## EX-4: one-factor sensitivity

Base: T=100000, N=24, W=120, θ=10, G=[1,12]. For the lower-lag sweep the upper lag is fixed at 24. Duplicate parameter settings share one measured condition, with all axis labels retained. Increasing the lag range can change the number of output patterns; these full-mining plots do not isolate dependence on lag width.

| Axis settings | Variant | Total s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|
| T=1000000 | Full | unavailable | 0.0 | None | 0/1 |
| T=1000000 | Parent-only | unavailable | 0.0 | None | 0/1 |
| N=96 | Full | unavailable | 0.0 | None | 0/1 |
| N=96 | Parent-only | 2.480 ± 0.000 | 63.3 | 5111 | 1/1 |
| W=240 | Full | 1.846 ± 0.000 | 36.1 | 12275 | 1/1 |
| W=240 | Parent-only | unavailable | 0.0 | None | 0/1 |
| theta=5 | Full | unavailable | 0.0 | None | 0/1 |
| theta=5 | Parent-only | unavailable | 0.0 | None | 0/1 |

![EX-4 runtimes](ex4_time.png)

![EX-4 RSS](ex4_memory.png)

![EX-4 output size](ex4_output.png)

## Artifacts and reproduction

- [All trials](trials.csv), [mechanism counts](metrics.csv), [structured summaries](report.json).
- [Frozen manifest](manifest.json): settings, input statistics/hashes, execution order, source and binary hashes, environment.
- [Raw records](records.jsonl): timing/counter processes, statuses, resource limits and equality checks.
- Full compressed outputs, input files, per-process logs, binaries and source snapshots: `runs/taimma-20261129-pilot-v1/` (local, gitignored).
- `python3 experiments/run/taimma_experiments.py --run-id taimma-NEW` after building both release workers.
- `--report-only` rebuilds tables/figures; `--resume` requires unchanged frozen sources, binaries and config.

Failure records are retained, including resource limit and stderr. No threshold or pattern cap is changed to hide a failure. See the implementation documentation for exact build commands and counter definitions.
