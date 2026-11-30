# iccde-20261130-ex2-pilot-v1

33 selected trials; statuses: {'ok': 33}.
Complete-output equality: 12 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.

| Profile | T | G | Method | Seconds | Max RSS MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.002659 ± 0.000000 | 2.84 | 89 |
| localized | 1000 | [1,12] | window-apriori | 0.135632 ± 0.000000 | 2.78 | 89 |
| localized | 1000 | [1,12] | global-localize | 0.013890 ± 0.000000 | 4.64 | 89 |
| localized | 10000 | [1,12] | full | 0.103032 ± 0.000000 | 8.27 | 2935 |
| localized | 10000 | [1,12] | window-apriori | 8.793647 ± 0.000000 | 6.31 | 2935 |
| localized | 10000 | [1,12] | global-localize | 0.516002 ± 0.000000 | 33.53 | 2935 |
| misaligned | 1000 | [1,12] | full | 0.013677 ± 0.000000 | 3.86 | 632 |
| misaligned | 1000 | [1,12] | window-apriori | 1.229363 ± 0.000000 | 3.61 | 632 |
| misaligned | 1000 | [1,12] | global-localize | 0.053991 ± 0.000000 | 6.50 | 632 |
| misaligned | 10000 | [1,12] | full | 0.081563 ± 0.000000 | 7.50 | 2435 |
| misaligned | 10000 | [1,12] | window-apriori | 7.294863 ± 0.000000 | 5.64 | 2435 |
| misaligned | 10000 | [1,12] | global-localize | 0.431559 ± 0.000000 | 30.08 | 2435 |
| fragmented | 1000 | [1,12] | full | 0.007366 ± 0.000000 | 3.38 | 343 |
| fragmented | 1000 | [1,12] | window-apriori | 0.500037 ± 0.000000 | 3.28 | 343 |
| fragmented | 1000 | [1,12] | global-localize | 0.030029 ± 0.000000 | 5.30 | 343 |
| fragmented | 10000 | [1,12] | full | 0.060709 ± 0.000000 | 5.62 | 888 |
| fragmented | 10000 | [1,12] | window-apriori | 6.162775 ± 0.000000 | 4.72 | 888 |
| fragmented | 10000 | [1,12] | global-localize | 0.645025 ± 0.000000 | 36.33 | 888 |
| dense | 1000 | [1,12] | full | 0.169500 ± 0.000000 | 14.11 | 6780 |
| dense | 1000 | [1,12] | window-apriori | 21.633241 ± 0.000000 | 10.44 | 6780 |
| dense | 1000 | [1,12] | global-localize | 1.146926 ± 0.000000 | 66.41 | 6780 |
| dense | 10000 | [1,12] | full | 1.666970 ± 0.000000 | 57.56 | 27183 |
| dense | 10000 | [1,12] | window-apriori | 300.571413 ± 0.000000 | 32.98 | 27183 |
| dense | 10000 | [1,12] | global-localize | 33.699469 ± 0.000000 | 1112.38 | 27183 |
| localized | 100000 | [1,12] | full | 1.035458 ± 0.000000 | 29.00 | 7776 |
| localized | 100000 | [1,12] | window-apriori | 115.404322 ± 0.000000 | 22.22 | 7776 |
| localized | 100000 | [1,12] | global-localize | 8.953373 ± 0.000000 | 260.84 | 7776 |
| localized | 10000 | [1,1] | full | 0.012140 ± 0.000000 | 4.00 | 115 |
| localized | 10000 | [1,1] | fixed-tag | 0.013816 ± 0.000000 | 4.81 | 115 |
| localized | 10000 | [6,6] | full | 0.012629 ± 0.000000 | 4.06 | 113 |
| localized | 10000 | [6,6] | fixed-tag | 0.013106 ± 0.000000 | 4.69 | 113 |
| localized | 10000 | [12,12] | full | 0.011779 ± 0.000000 | 3.98 | 100 |
| localized | 10000 | [12,12] | fixed-tag | 0.012141 ± 0.000000 | 4.67 | 100 |
