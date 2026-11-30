# iccde-20261130-poermh-pilot-v1

10 selected trials; statuses: {'ok': 10}.
Complete-output equality: 5 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.
Pipeline includes JVM startup, input conversion/native reread, native candidates, transfer, and Rust localization. Compare worker_wall_seconds including I/O for both workers; mining_seconds has unequal I/O boundaries.

Store sampled aggregate RSS and sum of parent/Java kernel peaks as a conservative upper bound; the sum is not simultaneous peak RSS.


| Profile | T | G | Method | Worker wall seconds | Max RSS upper bound MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.003789 ± 0.000000 | 2.83 | 89 |
| localized | 1000 | [1,12] | poermh-localize | 0.171415 ± 0.000000 | 132.03 | 89 |
| misaligned | 1000 | [1,12] | full | 0.018774 ± 0.000000 | 3.81 | 632 |
| misaligned | 1000 | [1,12] | poermh-localize | 0.286530 ± 0.000000 | 190.94 | 632 |
| fragmented | 1000 | [1,12] | full | 0.008371 ± 0.000000 | 3.34 | 343 |
| fragmented | 1000 | [1,12] | poermh-localize | 0.218276 ± 0.000000 | 151.38 | 343 |
| dense | 1000 | [1,12] | full | 0.174461 ± 0.000000 | 14.08 | 6780 |
| dense | 1000 | [1,12] | poermh-localize | 2.397005 ± 0.000000 | 1022.62 | 6780 |
| localized | 10000 | [1,12] | full | 0.103580 ± 0.000000 | 8.30 | 2935 |
| localized | 10000 | [1,12] | poermh-localize | 1.725530 ± 0.000000 | 587.47 | 2935 |
