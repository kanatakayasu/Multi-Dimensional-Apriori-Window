# EX-1 exploratory reference results

This run uses definition reconstructions, not author implementations or faithful TW-Apriori/LP-tree reproductions.

- All 40 fixed inputs and 73,920 parameter configurations completed.
- 360 complete Rust outputs matched independent ground truth; mismatches: 0.
- Pattern F1 is grid-best per input, then averaged. Counting interpretations are reported separately.
- Old stopped run v1 remains intact. These results are not inserted into the manuscript.

| Reference interpretation | Mean F1 over 40 inputs | Min | Max |
|---|---:|---:|---:|
| Lagged Apriori-Window | 1.000000 | 1.000000 | 1.000000 |
| SSPMTW-aligned-reference/nonoverlap | 0.963393 | 0.750000 | 1.000000 |
| SSPMTW-aligned-reference/head | 0.942797 | 0.685714 | 1.000000 |
| SSPMTW-aligned-reference/tail | 0.903796 | 0.600000 | 1.000000 |
| G-LSP-definition-reference/tail-inclusive | 0.193533 | 0.071429 | 0.375000 |
| G-LSP-definition-reference/tail-strict | 0.259054 | 0.125000 | 0.400000 |
| G-LSP-definition-reference/pairs-strict | 0.260086 | 0.125000 | 0.400000 |

G-LSP maps whole baskets to exact symbols; low F1 includes this representation difference.
These numbers do not establish runtime superiority or the behavior of the original algorithms.
