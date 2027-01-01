# G-LSP common-symbol diagnostic

- 40 common inputs, 14,080 grid settings, 360 complete proposed-output checks.
- Both methods receive the same atomic encoding; the ground truth is independently regenerated.
- mincount1 uses the reconstructed native G-LSP criteria. mincount6 adds a native occurrence-count constraint.
- The added constraint is an adaptation, not a claim about the original algorithm.
- Best F1 is selected per input from the unchanged support/confidence grid, then averaged.

| Condition / counting | Mean F1 | Mean precision | Mean recall |
|---|---:|---:|---:|
| Lagged Apriori-Window/common-symbols | 1.000000 | 1.000000 | 1.000000 |
| G-LSP/common-symbols/mincount1/pairs-strict | 0.577129 | 0.469017 | 0.974359 |
| G-LSP/common-symbols/mincount6/pairs-strict | 0.980000 | 0.965812 | 1.000000 |
| G-LSP/common-symbols/mincount1/tail-strict | 0.526055 | 0.420312 | 0.948718 |
| G-LSP/common-symbols/mincount6/tail-strict | 0.941667 | 0.948718 | 0.935897 |

Precision/recall means omit undefined denominators; all cases remain in the F1 mean.
The old itemset-task F1 values are preserved separately; the score changes here reflect a different common task.
The two native counting interpretations remain separate. No proposed-density or GT-based output filter is applied.
Per-process wall/CPU time and peak RSS, plus per-query timings, are in the raw run directory.
These single-trial reconstruction measurements do not establish original-algorithm runtime rankings.
