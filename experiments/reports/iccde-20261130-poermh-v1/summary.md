# iccde-20261130-poermh-v1

150 selected trials; statuses: {'ok': 150}.
Complete-output equality: 25 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.
Pipeline includes JVM startup, input conversion/native reread, native candidates, transfer, and Rust localization. Compare worker_wall_seconds including I/O for both workers; mining_seconds has unequal I/O boundaries.

Store sampled aggregate RSS and sum of parent/Java kernel peaks as a conservative upper bound; the sum is not simultaneous peak RSS.


| Profile | T | G | Method | Worker wall seconds | Max RSS upper bound MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.017496 ± 0.010810 | 4.92 | 760.6 |
| localized | 1000 | [1,12] | poermh-localize | 0.329610 ± 0.093879 | 252.28 | 760.6 |
| misaligned | 1000 | [1,12] | full | 0.008384 ± 0.006165 | 4.11 | 359.6 |
| misaligned | 1000 | [1,12] | poermh-localize | 0.215986 ± 0.068731 | 200.25 | 359.6 |
| fragmented | 1000 | [1,12] | full | 0.008889 ± 0.000422 | 3.53 | 366.6 |
| fragmented | 1000 | [1,12] | poermh-localize | 0.208765 ± 0.012646 | 154.22 | 366.6 |
| dense | 1000 | [1,12] | full | 0.207853 ± 0.049117 | 21.02 | 7806 |
| dense | 1000 | [1,12] | poermh-localize | 3.019788 ± 0.646560 | 2137.69 | 7806 |
| localized | 10000 | [1,12] | full | 0.124491 ± 0.064468 | 14.27 | 3403 |
| localized | 10000 | [1,12] | poermh-localize | 1.847175 ± 0.780598 | 1276.62 | 3403 |
