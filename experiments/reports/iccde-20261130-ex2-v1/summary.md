# iccde-20261130-ex2-v1

315 selected trials; statuses: {'ok': 315}.
Complete-output equality: 40 groups; audit passed.

Mean ± sample SD across seeds after averaging repetitions within each seed.

| Profile | T | G | Method | Seconds | Max RSS MiB | Mean patterns |
|---|---:|---|---|---:|---:|---:|
| localized | 1000 | [1,12] | full | 0.016269 ± 0.009718 | 4.94 | 760.6 |
| localized | 1000 | [1,12] | window-apriori | 1.633438 ± 1.371695 | 4.38 | 760.6 |
| localized | 1000 | [1,12] | global-localize | 0.069898 ± 0.052089 | 12.36 | 760.6 |
| misaligned | 1000 | [1,12] | full | 0.007649 ± 0.005905 | 4.08 | 359.6 |
| misaligned | 1000 | [1,12] | window-apriori | 0.569097 ± 0.703915 | 3.72 | 359.6 |
| misaligned | 1000 | [1,12] | global-localize | 0.028235 ± 0.027067 | 8.30 | 359.6 |
| fragmented | 1000 | [1,12] | full | 0.008176 ± 0.000454 | 3.55 | 366.6 |
| fragmented | 1000 | [1,12] | window-apriori | 0.487225 ± 0.042934 | 3.58 | 366.6 |
| fragmented | 1000 | [1,12] | global-localize | 0.030195 ± 0.006148 | 6.62 | 366.6 |
| dense | 1000 | [1,12] | full | 0.196113 ± 0.049168 | 21.02 | 7806 |
| dense | 1000 | [1,12] | window-apriori | 24.488005 ± 3.777979 | 14.03 | 7806 |
| dense | 1000 | [1,12] | global-localize | 1.285839 ± 0.239941 | 99.70 | 7806 |
| localized | 10000 | [1,12] | full | 0.118579 ± 0.062021 | 14.28 | 3403 |
| localized | 10000 | [1,12] | window-apriori | 11.205673 ± 6.538574 | 10.88 | 3403 |
| localized | 10000 | [1,12] | global-localize | 0.695466 ± 0.369283 | 70.73 | 3403 |
| localized | 10000 | [1,1] | full | 0.012626 ± 0.002342 | 4.27 | 99.6 |
| localized | 10000 | [1,1] | fixed-tag | 0.013996 ± 0.002725 | 4.94 | 99.6 |
| localized | 10000 | [6,6] | full | 0.012713 ± 0.002345 | 4.27 | 95.8 |
| localized | 10000 | [6,6] | fixed-tag | 0.013369 ± 0.002642 | 4.95 | 95.8 |
| localized | 10000 | [12,12] | full | 0.012158 ± 0.002047 | 4.22 | 87.8 |
| localized | 10000 | [12,12] | fixed-tag | 0.012061 ± 0.001764 | 4.91 | 87.8 |
