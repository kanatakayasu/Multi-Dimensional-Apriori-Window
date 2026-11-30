# iccde-20261130-poermh-v2

150 selected trials; statuses: {'ok': 150}.
Complete-output equality: 25 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.
Pipeline includes JVM startup, input conversion/native reread, native candidates, transfer, and Rust localization. Compare worker_wall_seconds including I/O for both workers; mining_seconds has unequal I/O boundaries.

Store sampled aggregate RSS and sum of parent/Java kernel peaks as a conservative upper bound; the sum is not simultaneous peak RSS.


| Profile | T | G | Method | Worker wall seconds | Max RSS upper bound MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.017106 ± 0.009985 | 4.94 | 760.6 |
| localized | 1000 | [1,12] | poermh-localize | 0.276507 ± 0.068711 | 238.59 | 760.6 |
| misaligned | 1000 | [1,12] | full | 0.008569 ± 0.006610 | 4.12 | 359.6 |
| misaligned | 1000 | [1,12] | poermh-localize | 0.202021 ± 0.054045 | 182.72 | 359.6 |
| fragmented | 1000 | [1,12] | full | 0.008866 ± 0.000521 | 3.53 | 366.6 |
| fragmented | 1000 | [1,12] | poermh-localize | 0.195972 ± 0.008443 | 151.94 | 366.6 |
| dense | 1000 | [1,12] | full | 0.206170 ± 0.050287 | 20.88 | 7806 |
| dense | 1000 | [1,12] | poermh-localize | 1.991279 ± 0.379604 | 1609.84 | 7806 |
| localized | 10000 | [1,12] | full | 0.123048 ± 0.064926 | 14.25 | 3403 |
| localized | 10000 | [1,12] | poermh-localize | 1.407180 ± 0.461086 | 1279.44 | 3403 |
