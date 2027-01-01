# EX-5: CASAS protocol

Frozen after pilot `iccde-20261130-ex5-pilot-v1`, before evaluation mining.
Configuration: `experiments/configs/iccde2027_ex5.json`.

- hh113 and mv001: ON messages only, binary room-label presence in each minute;
  empty minutes retained. These are event presences, not continuous occupancy.
- Sort source timestamps; no timezone/DST inference. Origin is the hour containing
  the first ON. Reaggregation to 15-minute bins exactly reproduces both archived inputs.
- First 10,080 minutes (seven days) are pilot only. Evaluation restarts its clock
  at the split; cross-split matches/windows are not included.
- Pilot: two houses × eight one-axis settings × one process, all successful
  with mining time below 0.024 s. Retain every setting.
- Main: same two houses × eight settings × five fresh serial processes.
  W=359 (360 minute positions), θ=12, G=[1,30] is the base.
  Sensitivity: W∈{119,359,719}, θ∈{6,12,24},
  G∈{[1,5],[1,15],[1,30],[0,30]}, varying one factor from base.
- No pattern-size cap; shared items and self-transitions remain in raw outputs.
  Full includes the ordinary Apriori-Window prepass. Resource limits are 600 s,
  8 GiB, one thread; trials are shuffled with seed 20261130.
- Report mean and sample SD across five repetitions of each fixed dataset,
  not across independent datasets. Audit complete archived output and hashes.
- Display selection uses base positive lag and disjoint sides: top three pairs
  by total dense-start count separately for singleton/singleton and multi-item
  pairs, breaking ties by lexicographic item IDs. Save every selected case.
- Plot first-ranked multi-item pair per home (fallback singleton), centered at
  the earliest maximum forward-support start. Compare raw event presence,
  ordinary left/union support, forward support and reverse support. Report
  antecedent counts so unequal bases are not mistaken for directional strength.
- Validate support curves against direct raw-window counting and verify the
  full forward dense components against the Rust output. Retain coverage beyond
  the observed end according to the stated finite-stream semantics.

The 15-minute reconstruction is a preprocessing bridge to AROB, not a second
performance experiment. Descriptive cases do not establish causality, activity
recognition accuracy, or predictive generalization.
