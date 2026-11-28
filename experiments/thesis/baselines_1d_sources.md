# 1D baseline definitions and provenance

`baselines_1d.py` is an independent implementation of the published LPFIM,
LPPM and recurring-pattern **output definitions**. It is not an invocation or
port of an optimized published miner. Pattern and interval recovery can be
compared with these adapters. Their measured runtime must not be described as
the runtime of the original Apriori/LP-Growth/RP-growth implementation.

All three use vertical transaction-ID intersections to enumerate observed
itemsets, without a maximum pattern length. This is the generic
`iter_supported_patterns` helper from `apriori_window_md/python/exact_reference.py`;
none of that module's AW density/ground-truth functions are called. Only
necessary global occurrence bounds are used: LPFIM needs at least two
occurrences if the minimum duration is positive; LPPM Algorithm 3 starts from
two actual occurrences; RPM needs at least `min_occurrences * min_recurrence`
occurrences. Rejection by a native interval condition never prunes a superset.
In particular, RPM recurrence is not anti-monotone (the original paper's
Example 10), and LPFIM's interval splitting can also destroy anti-monotonicity.

## Input and output contract

- One basket per nonnegative integer timestamp. Timestamps may be sparse and
  input order is normalized. Duplicate timestamps are rejected, not combined;
  this preserves basket co-occurrence and matches RPM's timestamp-unique input.
- Empty baskets are retained. They count in LPFIM's transaction denominator
  and set LPPM's last database timestamp. Missing timestamps are not invented.
- Duplicate item identifiers inside a basket count once. Singleton patterns
  are returned alongside all longer accepted patterns.
- `mine_intervals` returns native closed intervals, and `run` expands their
  union to integer `(time,)` cells. There is no AW window expansion, threshold
  filter, GT-guided pattern selection, or GT input argument.
- Parameter schemas are strict, including rejection of an added maximum
  pattern length. Time parameters use input timestamp units. LPFIM support is
  a fraction in `(0, 1]`; RPM support and recurrence are integer counts.

## LPFIM

A. Kakoti Mahanta, F. A. Mazarbhuiya and H. K. Baruah,
*Finding Locally and Periodically Frequent Sets and Periodic Association Rules*,
PReMI 2005, LNCS 3776, pp. 576–582.
[DOI: 10.1007/11590316_91](https://doi.org/10.1007/11590316_91).

Primary source: Sections 3 and 4.1, Algorithm 4.1.

- `max_gap` is the paper's `minthd1`. An interval extends exactly when
  `current - previous < max_gap`; equality starts a new interval.
- `min_duration` is `minthd2`; duration is `end - start`, with equality accepted.
- `min_support_rate` is the paper's percentage `sigma` divided by 100.
  Its numerator is the number of transactions containing the pattern within
  the closed interval; its denominator is the number of all database
  transactions in that interval, including empty baskets.
- Native output consists of qualifying maximal runs' first/last occurrences.

The source has typographical inconsistencies: Section 3 first defines support
as a ratio but subsequently combines the ratio and count formulas, and
Algorithm 4.1's running `transcount` can include transactions after `lastseen`
before closing an interval. This adapter follows the explicit **closed-interval
ratio definition**, not that trailing-counter artifact. It exhaustively
evaluates observed patterns rather than reproducing Algorithm 4.2's subset
interval pruning; that pruning can discard a locally accepted superset.
The previously stored project adapter used count support and a default length
cap of four, so it was not reused.

PDF source:
<https://link.springer.com/content/pdf/10.1007/11590316_91.pdf>.
Read from the repository's archived file
`f7ef52bf4250a9ada6cef5e62936d51e79d0a198:baselines/papers/lpfim_mahanta2005.pdf`.
SHA-256: `cdd4e7c3911987594b6d31bfdec9dda53ed319ed79ed2b07ec88ffc017c5fa6e`.

## LPPM

Philippe Fournier-Viger, Peng Yang, R. Uday Kiran, Sebastian Ventura and
José María Luna, *Mining Local Periodic Patterns in a Discrete Sequence*,
Information Sciences 544 (2021), pp. 519–548.
[DOI: 10.1016/j.ins.2020.09.044](https://doi.org/10.1016/j.ins.2020.09.044).

Primary source: Definitions 6–11 and Algorithm 3 (`time2interval`).

- `max_period`, `max_spill`, and `min_duration` correspond to `maxPer`,
  `maxSoPer`, and `minDur`.
- A run starts from two occurrences whose gap is `<= max_period`.
- Its initial spill is `max_spill`. Each period updates it as
  `max(0, spill + gap - max_period)`. Short gaps therefore replenish credit;
  summing only positive excess gaps is a different model.
- If spill exceeds the limit, the interval ends at the previous occurrence.
  At end of input, Algorithm 3 also evaluates the gap to the last database
  timestamp. A tolerated terminal gap extends the output to that timestamp;
  otherwise the interval ends at the last occurrence.
- Only intervals whose `end - start >= min_duration` are kept.

Tests reproduce the **complete** Table 4 result from Table 1's ten dated
transactions, and separately cover spill recovery, initialization and EOF.

PDF source:
<https://www.philippe-fournier-viger.com/2020_LOCAL_PERIODIC_PATTERNS.pdf>.
Read from the repository's archived file
`f7ef52bf4250a9ada6cef5e62936d51e79d0a198:baselines/papers/lppm_fournier2020.pdf`.
SHA-256: `b33b23a25769a7a1bae7dbbbb091faab403961c11f816518dfd65c7923956a5d`.

The author-maintained PAMI `LPPGrowth.__calculatePTL` was also inspected as a
cross-check (not copied or imported). It implements the same Algorithm 3.
[Inspected source blob](https://api.github.com/repos/UdayLab/PAMI/git/blobs/5ef267e0f39c3ffefe8fb9b68e6c44ce2f78d625)
has Git blob SHA `5ef267e0f39c3ffefe8fb9b68e6c44ce2f78d625` and file SHA-256
`de88e852013d84117ef57e7289ae6ac57e38674160e0cf0578b11edfd88894a3`.
PAMI is GPL-3.0-or-later; this adapter was independently written from the paper.

## RPM (recurring patterns)

R. Uday Kiran, Haichuan Shang, Masashi Toyoda and Masaru Kitsuregawa,
*Discovering Recurring Patterns in Time Series*, EDBT 2015, pp. 97–108.

Primary source: Definitions 5–9; Tables 1 and 2; Example 10.

- `max_period` is the paper's `per`: maximal occurrence runs allow consecutive
  gaps `<= max_period` (equality is accepted, unlike LPFIM).
- `min_occurrences` is `minPS`, the occurrence count **including the first
  occurrence**, not the number of gaps. Each run meeting this count produces
  a native closed interval between its first and last occurrences.
- `min_recurrence` is `minRec`, the minimum number of qualifying intervals.
  All qualifying intervals are returned if the recurrence test passes.
- Empty transactions do not alter its occurrence times; no EOF extension is
  performed. A pattern rejected by recurrence can have an accepted superset.

Tests reproduce the **complete** Table 2 result, including the paper's example
where `{c}` is rejected but `{c,d}` is accepted.

Author-hosted PDF, inspected 2026-11-19:
<https://www.tkl.iis.u-tokyo.ac.jp/new/uploads/publication_file/file/693/Paper%2023.pdf>.
SHA-256: `ff6fe34c7c0f8885217c202898cfe0e3d2762dc603fc563ea84cdde857110c6b`.

PAMI `RPGrowth._Tree.getSupportAndPeriod` was also inspected as a cross-check
(not copied or imported). It splits on gaps `> maxPer`, counts occurrences,
and returns each interval and its periodic support. Its reference identifies
the same EDBT 2015 paper.
[Inspected source blob](https://api.github.com/repos/UdayLab/PAMI/git/blobs/b9bc69e07f591bd2420b7beb534a51accf6f8782)
has Git blob SHA `b9bc69e07f591bd2420b7beb534a51accf6f8782` and file SHA-256
`365eb966458f4cfe6a5a56f859f8a4e40e3998837919ae3648757cd5e7a319f3`.
PAMI is GPL-3.0-or-later; this adapter was independently written from the paper.

The JSS 2017 paper *Discovering partial periodic-frequent patterns in a
transactional database* is **PPFPM**, not the recurring-pattern model above.
Legacy bibliography labels that identify that paper as RPM must not determine
which method this adapter represents.
