# iccde-20261203-ex4-v2

90 selected trials; {'ok': 90}; 18 exact-output groups.

Mean ± sample SD across fresh processes on the same fixed input (not across datasets).

| House | W | θ | G | Mining seconds | Max RSS MiB | Patterns |
|---|---:|---:|---|---:|---:|---:|
| hh113 | 359 | 12 | [1,30] | 0.2083 ± 0.0021 | 37.3 | 3,640 |
| hh113 | 119 | 12 | [1,30] | 0.2028 ± 0.0026 | 36.8 | 3,464 |
| hh113 | 719 | 12 | [1,30] | 0.2081 ± 0.0031 | 36.2 | 3,660 |
| hh113 | 359 | 6 | [1,30] | 0.2843 ± 0.0035 | 42.0 | 7,730 |
| hh113 | 359 | 24 | [1,30] | 0.1532 ± 0.0020 | 33.3 | 1,432 |
| hh113 | 359 | 12 | [1,5] | 0.1552 ± 0.0028 | 33.0 | 1,526 |
| hh113 | 359 | 12 | [1,15] | 0.1910 ± 0.0011 | 35.1 | 2,899 |
| hh113 | 359 | 12 | [0,30] | 0.2124 ± 0.0031 | 38.0 | 4,032 |
| hh113 | 359 | 12 | [360,420] | 0.1700 ± 0.0014 | 34.6 | 1,553 |
| mv001 | 359 | 12 | [1,30] | 0.9830 ± 0.0091 | 105.9 | 11,829 |
| mv001 | 119 | 12 | [1,30] | 0.8924 ± 0.0083 | 102.5 | 10,781 |
| mv001 | 719 | 12 | [1,30] | 0.9637 ± 0.0100 | 104.0 | 11,865 |
| mv001 | 359 | 6 | [1,30] | 1.2496 ± 0.0113 | 135.7 | 14,097 |
| mv001 | 359 | 24 | [1,30] | 0.7638 ± 0.0046 | 86.1 | 8,879 |
| mv001 | 359 | 12 | [1,5] | 0.8325 ± 0.0228 | 87.6 | 8,423 |
| mv001 | 359 | 12 | [1,15] | 0.9359 ± 0.0078 | 101.0 | 10,783 |
| mv001 | 359 | 12 | [0,30] | 1.0031 ± 0.0107 | 110.9 | 12,475 |
| mv001 | 359 | 12 | [360,420] | 0.8026 ± 0.0059 | 92.7 | 8,527 |

## Prespecified cases

| House | Group/rank | X → Y | Dense starts | Forward dense, union not dense | At peak: X / Y / union / forward / reverse |
|---|---|---|---:|---:|---|
| hh113 | singleton/1 | Bathroom → Bedroom | 512,324 | 482,302 | 119 / 104 / 25 / 110 / 101 |
| hh113 | singleton/2 | Bathroom → Kitchen | 385,790 | 374,909 | 119 / 108 / 22 / 106 / 78 |
| hh113 | singleton/3 | Bathroom → DiningRoom | 357,654 | 350,088 | 119 / 43 / 18 / 91 / 41 |
| hh113 | multi-item/1 | Bathroom → DiningRoom, Kitchen | 343,967 | 338,546 | 119 / 39 / 16 / 91 / 37 |
| hh113 | multi-item/2 | Bathroom → Bedroom, Kitchen | 300,116 | 299,414 | 100 / 10 / 3 / 90 / 9 |
| hh113 | multi-item/3 | Bathroom → Bedroom, DiningRoom | 228,388 | 228,386 | 83 / 24 / 11 / 83 / 23 |
| mv001 | singleton/1 | Bathroom → Bedroom | 1,090,127 | 944,768 | 152 / 91 / 60 / 152 / 90 |
| mv001 | singleton/2 | Bathroom → LaundryRoom | 1,056,871 | 885,327 | 151 / 60 / 59 / 151 / 60 |
| mv001 | singleton/3 | Bathroom → LivingRoom | 989,089 | 864,231 | 152 / 109 / 58 / 152 / 108 |
| mv001 | multi-item/1 | Bathroom → Bedroom, LaundryRoom | 983,981 | 867,054 | 151 / 54 / 53 / 151 / 54 |
| mv001 | multi-item/2 | Bathroom → Bedroom, LivingRoom | 973,984 | 887,700 | 152 / 76 / 53 / 152 / 75 |
| mv001 | multi-item/3 | Bathroom → LaundryRoom, LivingRoom | 704,688 | 636,040 | 151 / 48 / 47 / 151 / 48 |
