# TAIMMA EX-3 / EX-4: taimma-20261129-ex34-v1

**Main measurement.** 1580/1580 planned trials selected for analysis. Statuses: `{'ok': 1580}`. 55 additional timing trials were run as replacements; all original records are retained.

Each successful condition is averaged within each input seed first, then summarized as mean ± sample SD between seeds. A seed contributes to runtime summaries only when all its timing repetitions complete. Instrumented runs are separate and are never included in runtime summaries.

The closed window is [s,s+W]. Support counts distinct antecedent times with at least one simultaneous consequent in the inclusive lag range, with both endpoints in the window. Shared items and self-transitions are allowed. No pattern-size cap is applied. All successful runs are checked against the complete sorted output, including both start components and coverage.

Mining time includes the ordinary Apriori-Window prepass, postings/cache construction, directed search, result collection and sorting. Input parsing and result serialization are excluded and recorded separately in worker wall time. Harness wall time additionally includes process startup and monitoring. Peak RSS includes input and retained output. Worker processes run serially with one Rayon thread; no cache flush or hidden warmup.

Environment: Apple M2 Max; macOS-26.6.2-arm64-arm-64bit-Mach-O; RAM 64.0 GiB. Release build, Rust `rustc 1.88.0 (6b00bc388 2025-06-23)`.

EX-4 compares Full with Parent-only, an internal ablation. External/EX-2 methods have not been measured in this run. Ordinary Apriori-Window is a component of the proposed framework.

## EX-3: directed mechanisms

All profiles use T=10000; N=24, W=120, θ=10, G=[1,12]. The shuffled control preserves exact item counts and the basket-size histogram.

Shuffling also changes directed witnesses and output size, so this is a marginal-frequency control, not an isolation of locality alone. Misaligned changes the background of reserved items. Mechanism comparisons therefore use the same input within each profile.

| Profile | Variant | Total s | Prepass s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|---:|
| localized | No-interval | 0.193 ± 0.129 | 0.000 ± 0.000 | 18.8 | 3403 | 5/5 |
| localized | Left-only | 0.132 ± 0.059 | 0.004 ± 0.000 | 14.0 | 3403 | 5/5 |
| localized | Parent-only | 0.173 ± 0.101 | 0.000 ± 0.000 | 18.9 | 3403 | 5/5 |
| localized | Full | 0.127 ± 0.059 | 0.004 ± 0.000 | 13.8 | 3403 | 5/5 |
| localized | Start-scan | 0.142 ± 0.064 | 0.004 ± 0.000 | 13.9 | 3403 | 5/5 |
| misaligned | No-interval | 0.129 ± 0.046 | 0.000 ± 0.000 | 12.8 | 2653 | 5/5 |
| misaligned | Left-only | 0.094 ± 0.033 | 0.003 ± 0.000 | 10.0 | 2653 | 5/5 |
| misaligned | Parent-only | 0.121 ± 0.043 | 0.000 ± 0.000 | 13.0 | 2653 | 5/5 |
| misaligned | Full | 0.100 ± 0.034 | 0.003 ± 0.000 | 10.1 | 2653 | 5/5 |
| misaligned | Start-scan | 0.108 ± 0.036 | 0.003 ± 0.000 | 9.8 | 2653 | 5/5 |
| fragmented | No-interval | 0.087 ± 0.015 | 0.000 ± 0.000 | 7.3 | 962.2 | 5/5 |
| fragmented | Left-only | 0.070 ± 0.010 | 0.004 ± 0.000 | 6.1 | 962.2 | 5/5 |
| fragmented | Parent-only | 0.074 ± 0.012 | 0.000 ± 0.000 | 7.5 | 962.2 | 5/5 |
| fragmented | Full | 0.069 ± 0.012 | 0.004 ± 0.001 | 6.1 | 962.2 | 5/5 |
| fragmented | Start-scan | 0.085 ± 0.016 | 0.004 ± 0.001 | 6.2 | 962.2 | 5/5 |
| dense | No-interval | 2.245 ± 0.162 | 0.000 ± 0.000 | 74.1 | 24398 | 5/5 |
| dense | Left-only | 1.670 ± 0.128 | 0.015 ± 0.001 | 55.0 | 24398 | 5/5 |
| dense | Parent-only | 1.798 ± 0.131 | 0.000 ± 0.000 | 73.7 | 24398 | 5/5 |
| dense | Full | 1.611 ± 0.061 | 0.015 ± 0.000 | 54.9 | 24398 | 5/5 |
| dense | Start-scan | 1.611 ± 0.125 | 0.014 ± 0.001 | 54.8 | 24398 | 5/5 |
| shuffled | No-interval | 0.079 ± 0.013 | 0.000 ± 0.000 | 5.9 | 500.4 | 5/5 |
| shuffled | Left-only | 0.076 ± 0.011 | 0.004 ± 0.000 | 5.5 | 500.4 | 5/5 |
| shuffled | Parent-only | 0.059 ± 0.012 | 0.000 ± 0.000 | 6.3 | 500.4 | 5/5 |
| shuffled | Full | 0.060 ± 0.012 | 0.004 ± 0.000 | 5.5 | 500.4 | 5/5 |
| shuffled | Start-scan | 0.062 ± 0.011 | 0.004 ± 0.000 | 5.7 | 500.4 | 5/5 |

![EX-3 runtimes](ex3_ablation.png)

### Mechanism counters

Counters are means over one instrumented process per input seed. Candidate totals refer to each configuration’s own candidate population; generated counts precede parent/range checks, while rejected left extensions count attempts before deduplication. Smaller candidate-start totals do not imply fewer posting entries read. The current matcher scans full posting lists of surviving candidates.

| Profile | Variant | Generated | Evaluated | Candidate starts | Components r | Clipped pieces h | Endpoints |
|---|---|---:|---:|---:|---:|---:|---:|
| localized | No-interval | 90,970.0 | 11,829.8 | 118,286,170.2 | 11,829.8 | 566,262.4 | 917,351.6 |
| localized | Left-only | 44,105.4 | 8,819.6 | 16,318,454.0 | 94,928.4 | 385,771.6 | 470,116.8 |
| localized | Parent-only | 90,970.0 | 8,608.8 | 9,661,330.6 | 64,918.0 | 447,521.8 | 529,944.2 |
| localized | Full | 44,105.4 | 7,410.6 | 4,137,869.6 | 66,150.0 | 363,704.2 | 334,697.0 |
| localized | Start-scan | 44,105.4 | 7,410.6 | 4,137,869.6 | 66,150.0 | 0.0 | 0.0 |
| misaligned | No-interval | 68,564.0 | 9,555.8 | 95,548,444.2 | 9,555.8 | 459,645.4 | 740,172.8 |
| misaligned | Left-only | 32,560.4 | 7,035.2 | 14,878,756.0 | 68,037.0 | 324,684.0 | 400,017.6 |
| misaligned | Parent-only | 68,564.0 | 6,806.6 | 8,913,133.2 | 54,586.8 | 385,101.4 | 458,406.6 |
| misaligned | Full | 32,560.4 | 5,728.0 | 3,483,335.0 | 55,927.2 | 312,552.6 | 290,047.2 |
| misaligned | Start-scan | 32,560.4 | 5,728.0 | 3,483,335.0 | 55,927.2 | 0.0 | 0.0 |
| fragmented | No-interval | 27,528.8 | 7,261.0 | 72,602,739.0 | 7,261.0 | 432,979.8 | 717,289.4 |
| fragmented | Left-only | 12,409.0 | 4,691.0 | 17,590,163.8 | 206,657.2 | 345,836.0 | 360,049.4 |
| fragmented | Parent-only | 27,528.8 | 5,918.8 | 7,747,959.8 | 39,264.8 | 279,103.0 | 362,687.6 |
| fragmented | Full | 12,409.0 | 4,316.2 | 2,829,749.4 | 46,211.4 | 231,979.4 | 187,619.0 |
| fragmented | Start-scan | 12,409.0 | 4,316.2 | 2,829,749.4 | 46,211.4 | 0.0 | 0.0 |
| dense | No-interval | 649,522.0 | 51,173.4 | 511,682,826.6 | 51,173.4 | 9,166,884.8 | 14,184,478.2 |
| dense | Left-only | 341,300.0 | 46,145.4 | 309,797,156.0 | 522,911.2 | 7,718,611.2 | 9,128,562.2 |
| dense | Parent-only | 649,522.0 | 38,288.4 | 55,812,394.0 | 662,504.8 | 6,223,288.2 | 5,747,767.4 |
| dense | Full | 341,300.0 | 34,636.8 | 42,958,869.2 | 625,393.6 | 5,863,634.0 | 4,837,817.2 |
| dense | Start-scan | 341,300.0 | 34,636.8 | 42,958,869.2 | 625,393.6 | 0.0 | 0.0 |
| shuffled | No-interval | 14,617.2 | 7,221.6 | 72,208,778.4 | 7,221.6 | 423,215.8 | 744,905.2 |
| shuffled | Left-only | 7,262.6 | 4,323.6 | 17,151,494.0 | 331,710.2 | 431,288.0 | 442,201.4 |
| shuffled | Parent-only | 14,617.2 | 5,028.6 | 6,424,768.6 | 31,860.6 | 245,156.6 | 360,577.2 |
| shuffled | Full | 7,262.6 | 3,492.6 | 1,955,307.8 | 51,802.0 | 259,603.2 | 202,039.8 |
| shuffled | Start-scan | 7,262.6 | 3,492.6 | 1,955,307.8 | 51,802.0 | 0.0 | 0.0 |

### Ordinary prepass ablation

Directed search is Full in every row. The complete ordinary output is also checked across variants. These are fresh TAIMMA measurements, not transferred AROB results.

| Profile | Ordinary variant | Prepass s | Total s | Ordinary window evaluations |
|---|---|---:|---:|---:|
| localized | Full | 0.004 ± 0.000 | 0.127 ± 0.059 | 4344 |
| localized | Naive | 0.046 ± 0.007 | 0.167 ± 0.078 | 3152284.6 |
| localized | Stride-only | 0.004 ± 0.001 | 0.123 ± 0.064 | 5490.4 |
| localized | Pruning-only | 0.012 ± 0.002 | 0.130 ± 0.067 | 308253.4 |
| misaligned | Full | 0.003 ± 0.000 | 0.100 ± 0.034 | 3921 |
| misaligned | Naive | 0.047 ± 0.008 | 0.148 ± 0.053 | 3031747.8 |
| misaligned | Stride-only | 0.003 ± 0.000 | 0.098 ± 0.034 | 4933 |
| misaligned | Pruning-only | 0.011 ± 0.001 | 0.104 ± 0.037 | 303411.8 |
| fragmented | Full | 0.004 ± 0.001 | 0.069 ± 0.012 | 5701.2 |
| fragmented | Naive | 0.045 ± 0.007 | 0.108 ± 0.022 | 2903805.4 |
| fragmented | Stride-only | 0.004 ± 0.001 | 0.081 ± 0.017 | 6878.8 |
| fragmented | Pruning-only | 0.014 ± 0.002 | 0.079 ± 0.012 | 408543 |
| dense | Full | 0.015 ± 0.000 | 1.611 ± 0.061 | 19150.6 |
| dense | Naive | 0.117 ± 0.006 | 1.662 ± 0.067 | 5185239.2 |
| dense | Stride-only | 0.016 ± 0.003 | 1.694 ± 0.360 | 28469.4 |
| dense | Pruning-only | 0.044 ± 0.008 | 1.760 ± 0.417 | 972528.8 |

## EX-4: one-factor sensitivity

Base: T=100000, N=24, W=120, θ=10, G=[1,12]. For the lower-lag sweep the upper lag is fixed at 24. Duplicate parameter settings share one measured condition, with all axis labels retained. Increasing the lag range can change the number of output patterns; these full-mining plots do not isolate dependence on lag width.

| Axis settings | Variant | Total s | Max RSS MiB | Patterns (mean) | Complete seeds |
|---|---|---:|---:|---:|---:|
| T=1000 | Full | 0.017 ± 0.010 | 4.8 | 760.6 | 5/5 |
| T=1000 | Parent-only | 0.025 ± 0.016 | 5.7 | 760.6 | 5/5 |
| T=10000 | Full | 0.128 ± 0.058 | 14.0 | 3403 | 5/5 |
| T=10000 | Parent-only | 0.169 ± 0.103 | 18.9 | 3403 | 5/5 |
| T=100000, N=24, W=120, theta=10, max_lag=12 | Full | 1.098 ± 0.442 | 41.5 | 7857.8 | 5/5 |
| T=100000, N=24, W=120, theta=10, max_lag=12 | Parent-only | 1.272 ± 0.435 | 52.5 | 7857.8 | 5/5 |
| T=1000000 | Full | 14.858 ± 4.631 | 236.0 | 17825.8 | 5/5 |
| T=1000000 | Parent-only | 15.788 ± 6.215 | 257.5 | 17825.8 | 5/5 |
| N=12 | Full | 1.500 ± 0.436 | 44.4 | 8412.6 | 5/5 |
| N=12 | Parent-only | 1.403 ± 0.379 | 44.8 | 8412.6 | 5/5 |
| N=48 | Full | 0.996 ± 0.294 | 49.2 | 6647.4 | 5/5 |
| N=48 | Parent-only | 1.275 ± 0.374 | 72.7 | 6647.4 | 5/5 |
| N=96 | Full | 1.202 ± 0.394 | 61.7 | 5266.8 | 5/5 |
| N=96 | Parent-only | 1.732 ± 0.665 | 101.6 | 5266.8 | 5/5 |
| W=30 | Full | 0.366 ± 0.073 | 20.0 | 2225.4 | 5/5 |
| W=30 | Parent-only | 0.512 ± 0.077 | 23.6 | 2225.4 | 5/5 |
| W=60 | Full | 0.746 ± 0.209 | 32.3 | 4558 | 5/5 |
| W=60 | Parent-only | 0.878 ± 0.223 | 39.4 | 4558 | 5/5 |
| W=240 | Full | 1.918 ± 0.688 | 56.9 | 12230.4 | 5/5 |
| W=240 | Parent-only | 1.736 ± 0.537 | 73.5 | 12230.4 | 5/5 |
| theta=5 | Full | 6.299 ± 2.690 | 234.2 | 66309 | 5/5 |
| theta=5 | Parent-only | 4.835 ± 1.893 | 262.1 | 66309 | 5/5 |
| theta=20 | Full | 0.441 ± 0.089 | 18.2 | 1102 | 5/5 |
| theta=20 | Parent-only | 0.700 ± 0.150 | 20.0 | 1102 | 5/5 |
| theta=40 | Full | 0.060 ± 0.011 | 12.5 | 56.4 | 5/5 |
| theta=40 | Parent-only | 0.312 ± 0.023 | 11.8 | 56.4 | 5/5 |
| max_lag=1 | Full | 0.131 ± 0.029 | 13.3 | 138 | 5/5 |
| max_lag=1 | Parent-only | 0.095 ± 0.013 | 12.5 | 138 | 5/5 |
| max_lag=3 | Full | 0.302 ± 0.065 | 17.9 | 1071.8 | 5/5 |
| max_lag=3 | Parent-only | 0.296 ± 0.063 | 19.3 | 1071.8 | 5/5 |
| max_lag=6 | Full | 0.573 ± 0.225 | 24.7 | 2736.4 | 5/5 |
| max_lag=6 | Parent-only | 0.620 ± 0.127 | 27.2 | 2736.4 | 5/5 |
| max_lag=24, min_lag=1 | Full | 2.807 ± 1.392 | 94.5 | 28596.6 | 5/5 |
| max_lag=24, min_lag=1 | Parent-only | 3.072 ± 1.543 | 130.3 | 28596.6 | 5/5 |
| max_lag=60 | Full | 9.029 ± 4.212 | 403.4 | 173254.8 | 5/5 |
| max_lag=60 | Parent-only | 11.097 ± 4.588 | 646.2 | 173254.8 | 5/5 |
| min_lag=0 | Full | 3.029 ± 1.196 | 110.9 | 35722.8 | 5/5 |
| min_lag=0 | Parent-only | 3.746 ± 1.948 | 159.3 | 35722.8 | 5/5 |
| min_lag=6 | Full | 1.774 ± 0.737 | 64.8 | 16635.2 | 5/5 |
| min_lag=6 | Parent-only | 2.248 ± 1.267 | 87.2 | 16635.2 | 5/5 |
| min_lag=12 | Full | 1.148 ± 0.534 | 41.1 | 7866.2 | 5/5 |
| min_lag=12 | Parent-only | 1.283 ± 0.503 | 52.4 | 7866.2 | 5/5 |

![EX-4 runtimes](ex4_time.png)

![EX-4 RSS](ex4_memory.png)

![EX-4 output size](ex4_output.png)

## Artifacts and reproduction

- [All trials](trials.csv), [mechanism counts](metrics.csv), [structured summaries](report.json).
- [Frozen manifest](manifest.json): settings, input statistics/hashes, execution order, source and binary hashes, environment.
- [Raw records](records.jsonl): timing/counter processes, statuses, resource limits and equality checks.
- Full compressed outputs, input files, per-process logs, binaries and source snapshots: `runs/taimma-20261129-ex34-v1/` (local, gitignored).
- `python3 experiments/run/taimma_experiments.py --run-id taimma-NEW` after building both release workers.
- `--report-only` rebuilds tables/figures; `--resume` requires unchanged frozen sources, binaries and config.

Failure records are retained, including resource limit and stderr. No threshold or pattern cap is changed to hide a failure. See the implementation documentation for exact build commands and counter definitions.

## Measurement interruptions

55 timing trials overlapped the declared manuscript compilation/verification interval or showed a difference exceeding 5 seconds between civil elapsed time and the monotonic execution clock. They were repeated after the main run with the same frozen binary, inputs and settings. All original trials are retained in [original_records.jsonl](original_records.jsonl); the primary tables use the replacement for every affected job, selected solely by these timing-integrity rules. The counter runs remain unchanged. The [selection ledger](remeasurements.json) and [replacement trials](replacement_records.jsonl) record this adjustment.

## Output audit

The [audit record](audit.json) verifies complete compressed outputs, input statistics, timing selection, counter accounting, parameter monotonicity and paired per-size candidate counts. Its hashes identify the audited records and audit script.
