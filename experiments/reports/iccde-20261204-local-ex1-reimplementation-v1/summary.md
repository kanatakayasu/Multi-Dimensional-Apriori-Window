# EX-1 paper-procedure reconstruction results

Self-written Python procedures with declared assumptions, not verified author code.

- 40 fixed inputs; 70,400 grid configurations; 360 complete proposed-output checks.
- Pattern F1 is maximized per input within the fixed grid, then averaged.
- Counting interpretations are reported separately; none is selected using F1.
- No external runtime comparison. LP-tree optimization is not reproduced.

| Procedure / interpretation | Mean F1 | Min | Max |
|---|---:|---:|---:|
| Lagged Apriori-Window | 1.000000 | 1.000000 | 1.000000 |
| SSPMTW-paper-procedure/nonoverlap | 0.955072 | 0.666667 | 1.000000 |
| SSPMTW-paper-procedure/head | 0.932124 | 0.750000 | 1.000000 |
| SSPMTW-paper-procedure/tail | 0.890882 | 0.594595 | 1.000000 |
| G-LSP-paper-procedure/pairs-strict | 0.253354 | 0.117647 | 0.357143 |
| G-LSP-paper-procedure/tail-strict | 0.249901 | 0.117647 | 0.357143 |

SSPMTW uses forward window extension with explicit pseudocode repairs.
G-LSP uses whole-basket symbols, candidate B-periods and backward extension.
Low G-LSP F1 includes this representation difference; it is not evidence of runtime inferiority.
The earlier all-interval definition reference remains a separate result.
EX-1 numerical results have not been inserted into the manuscript.

Protocol: `paper/ICCDE2027/doc/ex1_reimplementation.md`.
