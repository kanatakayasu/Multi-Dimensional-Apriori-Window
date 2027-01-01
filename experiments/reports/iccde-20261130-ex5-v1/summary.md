# iccde-20261130-ex5-v1

80 selected trials; {'ok': 80}; 16 exact-output groups.

Mean ± sample SD across fresh processes on the same fixed input (not across datasets).

| House | W | θ | G | Mining seconds | Max RSS MiB | Patterns |
|---|---:|---:|---|---:|---:|---:|
| hh113 | 359 | 12 | [1,30] | 0.5436 ± 0.0098 | 41.5 | 3,629 |
| hh113 | 119 | 12 | [1,30] | 0.4779 ± 0.0070 | 40.5 | 3,452 |
| hh113 | 719 | 12 | [1,30] | 0.5678 ± 0.0025 | 41.3 | 3,660 |
| hh113 | 359 | 6 | [1,30] | 0.7325 ± 0.0096 | 48.5 | 7,730 |
| hh113 | 359 | 24 | [1,30] | 0.3787 ± 0.0025 | 37.7 | 1,432 |
| hh113 | 359 | 12 | [1,5] | 0.2905 ± 0.0032 | 38.5 | 1,526 |
| hh113 | 359 | 12 | [1,15] | 0.4273 ± 0.0061 | 39.8 | 2,895 |
| hh113 | 359 | 12 | [0,30] | 0.5814 ± 0.0084 | 42.4 | 4,032 |
| mv001 | 359 | 12 | [1,30] | 3.2501 ± 0.0240 | 113.4 | 11,829 |
| mv001 | 119 | 12 | [1,30] | 2.5255 ± 0.0325 | 107.0 | 10,781 |
| mv001 | 719 | 12 | [1,30] | 3.4588 ± 0.0221 | 114.4 | 11,865 |
| mv001 | 359 | 6 | [1,30] | 4.3916 ± 0.0305 | 145.2 | 14,097 |
| mv001 | 359 | 24 | [1,30] | 2.1695 ± 0.0212 | 95.0 | 8,879 |
| mv001 | 359 | 12 | [1,5] | 1.8314 ± 0.0119 | 96.1 | 8,423 |
| mv001 | 359 | 12 | [1,15] | 2.6718 ± 0.0270 | 108.4 | 10,783 |
| mv001 | 359 | 12 | [0,30] | 3.7205 ± 0.0243 | 121.5 | 12,475 |

## Prespecified cases

| House | Group/rank | X → Y | Dense starts | Forward dense, union not dense | At peak: X / Y / union / forward / reverse |
|---|---|---|---:|---:|---|
| hh113 | singleton/1 | Bathroom → Bedroom | 502,045 | 472,023 | 119 / 105 / 25 / 110 / 101 |
| hh113 | singleton/2 | Bathroom → Kitchen | 379,338 | 368,457 | 119 / 109 / 22 / 106 / 78 |
| hh113 | singleton/3 | Bathroom → DiningRoom | 351,305 | 343,739 | 119 / 44 / 18 / 91 / 41 |
| hh113 | multi-item/1 | Bathroom → DiningRoom, Kitchen | 337,456 | 332,035 | 119 / 40 / 16 / 91 / 37 |
| hh113 | multi-item/2 | Bathroom → Bedroom, Kitchen | 293,211 | 292,509 | 101 / 11 / 4 / 90 / 9 |
| hh113 | multi-item/3 | Bathroom → Bedroom, DiningRoom | 223,011 | 223,009 | 83 / 25 / 11 / 83 / 23 |
| mv001 | singleton/1 | Bathroom → Bedroom | 1,075,737 | 930,379 | 152 / 92 / 60 / 152 / 90 |
| mv001 | singleton/2 | Bathroom → LaundryRoom | 1,041,782 | 870,240 | 152 / 61 / 60 / 151 / 60 |
| mv001 | singleton/3 | Bathroom → LivingRoom | 975,587 | 850,731 | 152 / 110 / 58 / 152 / 108 |
| mv001 | multi-item/1 | Bathroom → Bedroom, LaundryRoom | 967,282 | 850,357 | 152 / 55 / 54 / 151 / 54 |
| mv001 | multi-item/2 | Bathroom → Bedroom, LivingRoom | 959,406 | 873,122 | 152 / 77 / 53 / 152 / 75 |
| mv001 | multi-item/3 | Bathroom → LaundryRoom, LivingRoom | 689,652 | 621,004 | 152 / 49 / 48 / 151 / 48 |
