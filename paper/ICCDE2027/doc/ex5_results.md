# EX-5 results

Run: `iccde-20261130-ex5-v1`; [protocol](ex5_protocol.md),
[full report](../../../experiments/reports/iccde-20261130-ex5-v1/summary.md).

All 80 main trials succeeded without clock exclusions; complete output agrees
in 16 groups. Five analysis/preprocessing tests pass. The 12 cases selected by
the frozen ranking rule have exactly matching forward and reverse dense-start
components; 990 windows per direction also match independent direct counting.

Base setting W=359, θ=12, G=[1,30], one-minute ON-event presence:

| Home | Evaluation T | Mean ± repetition SD (s) | Max RSS MiB | Pairs |
|---|---:|---:|---:|---:|
| hh113 | 723,430 | 0.5436 ± 0.0098 | 41.5 | 3,629 |
| mv001 | 2,075,404 | 3.2501 ± 0.0240 | 113.4 | 11,829 |

The displayed hh113 multi-item pair is Bathroom → {DiningRoom, Kitchen}.
At its earliest maximum-support window, X/Y/union/forward/reverse counts are
119/40/16/91/37. Of 337,456 dense starts, 332,035 do not have a dense union.
The second-ranked pair Bathroom → {Bedroom, Kitchen} has counts
101/11/4/90/9, illustrating why RHS θ-density is unsafe.

For mv001, Bathroom → {Bedroom, LaundryRoom} has counts 152/55/54/151/54
at the selected window. Of 967,282 dense starts, 850,357 lack a dense union.

These are descriptive event-presence examples, not occupancy/activity labels,
transition probabilities, causal findings, or predictive validation. The
earliest maximum window and top-count ranking are display selection rules;
they should not be interpreted as representative randomly sampled windows.
All outputs, including self/shared-side pairs, remain archived.

The pilot is separate (`iccde-20261130-ex5-pilot-v1`, 16 successful trials).
Preprocessing is archived under `runs/iccde-20261130-casas-v1`; both sources
reproduce the existing 15-minute files exactly after reaggregation. See main
manifest for source hashes, room dictionaries, split timestamps, and full stats.
