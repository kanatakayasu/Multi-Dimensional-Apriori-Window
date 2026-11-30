# TAIMMA EX-3 / EX-4: taimma-20261129-pilot-v2

**Pilot; not main results.** 90/90 processes recorded. Statuses: `{'ok': 90}`.

Each successful condition is averaged within each input seed first, then summarized as mean ± sample SD between seeds. A seed contributes to runtime summaries only when all its timing repetitions complete. Instrumented runs are separate and are never included in runtime summaries.

The closed window is [s,s+W]. Support counts distinct antecedent times with at least one simultaneous consequent in the inclusive lag range, with both endpoints in the window. Shared items and self-transitions are allowed. No pattern-size cap is applied. All successful runs are checked against the complete sorted output, including both start components and coverage.

Mining time includes the ordinary Apriori-Window prepass, postings/cache construction, directed search, result collection and sorting. Input parsing and result serialization are excluded and recorded separately in worker wall time. Harness wall time additionally includes process startup and monitoring. Peak RSS includes input and retained output. Worker processes run serially with one Rayon thread; no cache flush or hidden warmup.

Environment: Apple M2 Max; macOS-26.6.2-arm64-arm-64bit-Mach-O; RAM 64.0 GiB. Release build, Rust `rustc 1.88.0 (6b00bc388 2025-06-23)`.

EX-4 compares Full with Parent-only, an internal ablation. External/EX-2 methods have not been measured in this run. Ordinary Apriori-Window is a component of the proposed framework.

## EX-3: directed mechanisms

All profiles use T=10000; N=24, W=120, θ=10, G=[1,12]. The shuffled control preserves exact item counts and the basket-size histogram.

| Profile | Variant | Total s | Prepass s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|---:|
| localized | No-interval | 0.132 ± 0.000 | 0.000 ± 0.000 | 10.4 | 2853 | 1/1 |
| localized | Left-only | 0.099 ± 0.000 | 0.003 ± 0.000 | 7.7 | 2853 | 1/1 |
| localized | Parent-only | 0.125 ± 0.000 | 0.000 ± 0.000 | 10.4 | 2853 | 1/1 |
| localized | Full | 0.096 ± 0.000 | 0.003 ± 0.000 | 7.6 | 2853 | 1/1 |
| localized | Start-scan | 0.106 ± 0.000 | 0.003 ± 0.000 | 7.5 | 2853 | 1/1 |
| misaligned | No-interval | 0.096 ± 0.000 | 0.000 ± 0.000 | 8.5 | 2061 | 1/1 |
| misaligned | Left-only | 0.073 ± 0.000 | 0.003 ± 0.000 | 6.6 | 2061 | 1/1 |
| misaligned | Parent-only | 0.095 ± 0.000 | 0.000 ± 0.000 | 8.6 | 2061 | 1/1 |
| misaligned | Full | 0.073 ± 0.000 | 0.003 ± 0.000 | 6.7 | 2061 | 1/1 |
| misaligned | Start-scan | 0.084 ± 0.000 | 0.003 ± 0.000 | 6.7 | 2061 | 1/1 |
| fragmented | No-interval | 0.082 ± 0.000 | 0.000 ± 0.000 | 6.1 | 1020 | 1/1 |
| fragmented | Left-only | 0.070 ± 0.000 | 0.003 ± 0.000 | 5.4 | 1020 | 1/1 |
| fragmented | Parent-only | 0.075 ± 0.000 | 0.000 ± 0.000 | 6.1 | 1020 | 1/1 |
| fragmented | Full | 0.062 ± 0.000 | 0.003 ± 0.000 | 5.4 | 1020 | 1/1 |
| fragmented | Start-scan | 0.079 ± 0.000 | 0.003 ± 0.000 | 5.5 | 1020 | 1/1 |
| dense | No-interval | 2.016 ± 0.000 | 0.000 ± 0.000 | 67.8 | 23938 | 1/1 |
| dense | Left-only | 1.619 ± 0.000 | 0.014 ± 0.000 | 51.3 | 23938 | 1/1 |
| dense | Parent-only | 1.729 ± 0.000 | 0.000 ± 0.000 | 68.0 | 23938 | 1/1 |
| dense | Full | 1.464 ± 0.000 | 0.014 ± 0.000 | 51.5 | 23938 | 1/1 |
| dense | Start-scan | 1.514 ± 0.000 | 0.014 ± 0.000 | 51.0 | 23938 | 1/1 |
| shuffled | No-interval | 0.057 ± 0.000 | 0.000 ± 0.000 | 5.2 | 410 | 1/1 |
| shuffled | Left-only | 0.063 ± 0.000 | 0.004 ± 0.000 | 4.8 | 410 | 1/1 |
| shuffled | Parent-only | 0.047 ± 0.000 | 0.000 ± 0.000 | 5.2 | 410 | 1/1 |
| shuffled | Full | 0.047 ± 0.000 | 0.004 ± 0.000 | 4.7 | 410 | 1/1 |
| shuffled | Start-scan | 0.047 ± 0.000 | 0.004 ± 0.000 | 4.8 | 410 | 1/1 |

![EX-3 runtimes](ex3_ablation.png)

### Mechanism counters

Counters are means over one instrumented process per input seed. Candidate totals refer to each configuration’s own candidate population; generated counts precede parent/range checks, while rejected left extensions count attempts before deduplication. Smaller candidate-start totals do not imply fewer posting entries read. The current matcher scans full posting lists of surviving candidates.

| Profile | Variant | Generated | Evaluated | Candidate starts | Components r | Clipped pieces h | Endpoints |
|---|---|---:|---:|---:|---:|---:|---:|
| localized | No-interval | 78,265.0 | 10,141.0 | 101,399,859.0 | 10,141.0 | 475,218.0 | 769,509.0 |
| localized | Left-only | 36,182.0 | 7,662.0 | 12,097,022.0 | 85,285.0 | 318,882.0 | 383,975.0 |
| localized | Parent-only | 78,265.0 | 7,643.0 | 8,916,551.0 | 52,907.0 | 386,260.0 | 468,151.0 |
| localized | Full | 36,182.0 | 6,577.0 | 3,340,634.0 | 54,200.0 | 303,647.0 | 280,181.0 |
| localized | Start-scan | 36,182.0 | 6,577.0 | 3,340,634.0 | 54,200.0 | 0.0 | 0.0 |
| misaligned | No-interval | 53,737.0 | 8,121.0 | 81,201,879.0 | 8,121.0 | 375,617.0 | 607,420.0 |
| misaligned | Left-only | 25,475.0 | 6,021.0 | 12,108,623.0 | 60,772.0 | 258,640.0 | 321,009.0 |
| misaligned | Parent-only | 53,737.0 | 5,977.0 | 8,455,358.0 | 48,018.0 | 327,672.0 | 404,155.0 |
| misaligned | Full | 25,475.0 | 5,057.0 | 3,024,326.0 | 48,966.0 | 255,839.0 | 242,810.0 |
| misaligned | Start-scan | 25,475.0 | 5,057.0 | 3,024,326.0 | 48,966.0 | 0.0 | 0.0 |
| fragmented | No-interval | 29,681.0 | 6,788.0 | 67,873,212.0 | 6,788.0 | 423,950.0 | 702,148.0 |
| fragmented | Left-only | 13,218.0 | 4,592.0 | 17,497,142.0 | 209,470.0 | 349,451.0 | 365,904.0 |
| fragmented | Parent-only | 29,681.0 | 5,824.0 | 7,731,726.0 | 39,131.0 | 278,818.0 | 360,180.0 |
| fragmented | Full | 13,218.0 | 4,280.0 | 2,760,086.0 | 45,093.0 | 230,342.0 | 185,792.0 |
| fragmented | Start-scan | 13,218.0 | 4,280.0 | 2,760,086.0 | 45,093.0 | 0.0 | 0.0 |
| dense | No-interval | 639,877.0 | 49,809.0 | 498,040,191.0 | 49,809.0 | 9,138,216.0 | 14,189,233.0 |
| dense | Left-only | 334,521.0 | 44,947.0 | 298,681,142.0 | 501,622.0 | 7,585,645.0 | 9,016,495.0 |
| dense | Parent-only | 639,877.0 | 37,021.0 | 54,769,295.0 | 657,259.0 | 6,135,732.0 | 5,665,061.0 |
| dense | Full | 334,521.0 | 33,547.0 | 42,136,294.0 | 621,471.0 | 5,769,869.0 | 4,762,837.0 |
| dense | Start-scan | 334,521.0 | 33,547.0 | 42,136,294.0 | 621,471.0 | 0.0 | 0.0 |
| shuffled | No-interval | 12,248.0 | 6,413.0 | 64,123,587.0 | 6,413.0 | 346,999.0 | 614,642.0 |
| shuffled | Left-only | 6,037.0 | 4,006.0 | 13,437,719.0 | 310,115.0 | 350,384.0 | 344,757.0 |
| shuffled | Parent-only | 12,248.0 | 4,009.0 | 6,015,342.0 | 13,346.0 | 188,226.0 | 301,128.0 |
| shuffled | Full | 6,037.0 | 2,935.0 | 1,405,165.0 | 39,037.0 | 203,620.0 | 150,179.0 |
| shuffled | Start-scan | 6,037.0 | 2,935.0 | 1,405,165.0 | 39,037.0 | 0.0 | 0.0 |

### Ordinary prepass ablation

Directed search is Full in every row. The complete ordinary output is also checked across variants. These are fresh TAIMMA measurements, not transferred AROB results.

| Profile | Ordinary variant | Prepass s | Total s | Ordinary window evaluations |
|---|---|---:|---:|---:|
| localized | Full | 0.003 ± 0.000 | 0.096 ± 0.000 | 4092 |
| localized | Naive | 0.043 ± 0.000 | 0.139 ± 0.000 | 3130602 |
| localized | Stride-only | 0.003 ± 0.000 | 0.098 ± 0.000 | 5120 |
| localized | Pruning-only | 0.011 ± 0.000 | 0.104 ± 0.000 | 298517 |
| misaligned | Full | 0.003 ± 0.000 | 0.073 ± 0.000 | 3645 |
| misaligned | Naive | 0.039 ± 0.000 | 0.111 ± 0.000 | 2937781 |
| misaligned | Stride-only | 0.003 ± 0.000 | 0.075 ± 0.000 | 4530 |
| misaligned | Pruning-only | 0.010 ± 0.000 | 0.082 ± 0.000 | 290239 |
| fragmented | Full | 0.003 ± 0.000 | 0.062 ± 0.000 | 5549 |
| fragmented | Naive | 0.041 ± 0.000 | 0.102 ± 0.000 | 2912784 |
| fragmented | Stride-only | 0.003 ± 0.000 | 0.064 ± 0.000 | 6695 |
| fragmented | Pruning-only | 0.013 ± 0.000 | 0.071 ± 0.000 | 411188 |
| dense | Full | 0.014 ± 0.000 | 1.464 ± 0.000 | 18685 |
| dense | Naive | 0.111 ± 0.000 | 1.570 ± 0.000 | 5195949 |
| dense | Stride-only | 0.014 ± 0.000 | 1.477 ± 0.000 | 28113 |
| dense | Pruning-only | 0.039 ± 0.000 | 1.477 ± 0.000 | 962510 |

## EX-4: one-factor sensitivity

Base: T=100000, N=24, W=120, θ=10, G=[1,12]. For the lower-lag sweep the upper lag is fixed at 24. Duplicate parameter settings share one measured condition, with all axis labels retained. Increasing the lag range can change the number of output patterns; these full-mining plots do not isolate dependence on lag width.

| Axis settings | Variant | Total s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|
| T=1000000 | Full | 13.546 ± 0.000 | 186.2 | 16583 | 1/1 |
| T=1000000 | Parent-only | 13.941 ± 0.000 | 192.5 | 16583 | 1/1 |
| N=96 | Full | 1.091 ± 0.000 | 36.8 | 5111 | 1/1 |
| N=96 | Parent-only | 1.571 ± 0.000 | 63.5 | 5111 | 1/1 |
| W=240 | Full | 1.854 ± 0.000 | 35.9 | 12275 | 1/1 |
| W=240 | Parent-only | 1.673 ± 0.000 | 45.9 | 12275 | 1/1 |
| theta=5 | Full | 5.711 ± 0.000 | 139.4 | 66232 | 1/1 |
| theta=5 | Parent-only | 4.632 ± 0.000 | 148.7 | 66232 | 1/1 |

![EX-4 runtimes](ex4_time.png)

![EX-4 RSS](ex4_memory.png)

![EX-4 output size](ex4_output.png)

## Artifacts and reproduction

- [All trials](trials.csv), [mechanism counts](metrics.csv), [structured summaries](report.json).
- [Frozen manifest](manifest.json): settings, input statistics/hashes, execution order, source and binary hashes, environment.
- [Raw records](records.jsonl): timing/counter processes, statuses, resource limits and equality checks.
- Full compressed outputs, input files, per-process logs, binaries and source snapshots: `runs/taimma-20261129-pilot-v2/` (local, gitignored).
- `python3 experiments/run/taimma_experiments.py --run-id taimma-NEW` after building both release workers.
- `--report-only` rebuilds tables/figures; `--resume` requires unchanged frozen sources, binaries and config.

Failure records are retained, including resource limit and stderr. No threshold or pattern cap is changed to hide a failure. See the implementation documentation for exact build commands and counter definitions.
