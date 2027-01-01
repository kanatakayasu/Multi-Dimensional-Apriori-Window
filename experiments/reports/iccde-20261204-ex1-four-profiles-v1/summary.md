# EX-1: four small-input arrangements

Completed and audited: 40 inputs, 88,000 grid settings, 9,640 native/reference checks. No cost experiment.

| Method | Pattern F1 | Temporal coverage Jaccard |
|---|---:|---:|
| Full | 1.000000 | 1.000000 |
| G-LSP/pairs-strict/min1 | 0.487638 | 0.607032 |
| SSPMTW/nonoverlap | 0.920000 | 0.638995 |

All inputs have nonempty ground truth. All proposed patterns and intervals equal independent enumeration.
G-LSP with an added minimum count of 6 reaches F1=1, Jaccard=0.721849; it is a labelled adaptation.
Input/evaluation parameters match the prior small EX-1. Only planted schedules change.
The localized control exactly reproduces the old single-burst inputs and all 80 method records.

![F1 and temporal coverage Jaccard](fig/ex1_heatmap.png)

[Japanese results and interpretation](../../../paper/3_ICCDE2027/doc/ex1_four_profiles_results.md)
| [Report](report.json) | [Audit](audit.json) | [Manifest](manifest.json).
Raw inputs, evidence, grids, selected outputs and frozen sources/binary are under `runs/iccde-20261204-ex1-four-profiles-v1/`.
