# iccde-20261130-poermh-pilot-v2

10 selected trials; statuses: {'ok': 10}.
Complete-output equality: 5 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.
Pipeline includes JVM startup, input conversion/native reread, native candidates, transfer, and Rust localization. Compare worker_wall_seconds including I/O for both workers; mining_seconds has unequal I/O boundaries.

Store sampled aggregate RSS and sum of parent/Java kernel peaks as a conservative upper bound; the sum is not simultaneous peak RSS.


| Profile | T | G | Method | Worker wall seconds | Max RSS upper bound MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.004146 ± 0.000000 | 2.84 | 89 |
| localized | 1000 | [1,12] | poermh-localize | 0.152948 ± 0.000000 | 131.56 | 89 |
| misaligned | 1000 | [1,12] | full | 0.014092 ± 0.000000 | 3.81 | 632 |
| misaligned | 1000 | [1,12] | poermh-localize | 0.244828 ± 0.000000 | 172.25 | 632 |
| fragmented | 1000 | [1,12] | full | 0.008196 ± 0.000000 | 3.31 | 343 |
| fragmented | 1000 | [1,12] | poermh-localize | 0.201961 ± 0.000000 | 144.84 | 343 |
| dense | 1000 | [1,12] | full | 0.173987 ± 0.000000 | 14.09 | 6780 |
| dense | 1000 | [1,12] | poermh-localize | 1.719103 ± 0.000000 | 1021.00 | 6780 |
| localized | 10000 | [1,12] | full | 0.102792 ± 0.000000 | 8.30 | 2935 |
| localized | 10000 | [1,12] | poermh-localize | 1.329678 ± 0.000000 | 561.38 | 2935 |
