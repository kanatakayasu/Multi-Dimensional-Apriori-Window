# POERMH candidate-generation adaptation

SPMF archive and native source hashes: `research/poermh_source.json`.
The native algorithm is unmodified. `PoermhBridge.java` performs conversion,
sets parameters, discards a native debug print, and exports candidate pairs.
It does not generate candidates itself. Rust then computes exact local outputs
from these candidates; it does not add missing pairs or run Full to repair them.

## Completeness argument

For positive lags, use explicit timestamps t+1, XSpan=YSpan=1,
and Winlen=min(gmax,W)+1. This forces simultaneous sides and includes the
effective upper lag. The localizer imposes gmin and the common window.
Let M be the largest singleton occurrence count, theta the local threshold,
and A the global occurrence count of any antecedent. A <= M.
Choose c just below min(1/theta, theta/M), using Math.nextDown.
Native antecedent minSupport is theta. Then A*c <= theta, so any locally
dense pair and all of its right-side subsets pass native rule confidence;
theta*c <= 1 retains even a single qualifying consequent during preprocessing.
Every valid antecedent and its subsets have global support >= theta.
Thus all target pairs are in the native candidate superset.
Before transfer, discard a native rule if its reported global head support
is below theta. This additional safe filter removes candidates that cannot be
dense anywhere; it does not alter native mining or repair missing candidates.

When gmin=0, use left tags at 2t+1 and right tags at 2t+2. A lag d maps to
2d+1; Winlen=2*min(gmax,W)+2 includes the endpoint. Keep only pure-left to
pure-right rules and remove tags. This includes zero lag, self-transitions,
and shared items without modifying native strict ordering. Empty timestamps
are never compressed. Original item IDs are mapped to native int IDs and
restored, including signed-64-bit extremes in the correctness cases.

## Verification

`iccde-20261130-poermh-check-v3` uses all 49,318 archived EX-1 inputs and
their independently enumerated oracles. There are zero missing candidates,
and both Python and Rust localizers produce identical complete output in
all cases (98,636 comparisons). Of these cases, 24,595 use the tagged path.
Repeated candidate-generation requests with identical normalized input,
theta, effective upper lag, and zero-lag mode are cached only in this
correctness check, never in timing trials.

The earlier v1 check remains archived; it used the weaker safe bound T
instead of M and also passed. v2 uses M; v3 additionally filters the native
global support before transfer. All three versions pass. The initial timing
run `iccde-20261130-poermh-v1` (150 successful trials, 25 equal-output groups)
remains archived; its large candidate-transfer counts motivated the filter.
The filtered adapter is measured separately as `iccde-20261130-poermh-v2`.
This implementation improvement changes neither target output nor data scope.

## Performance protocol

Use exactly EX-2's five range-lag settings: four regimes at T=1,000 and
localized T=10,000, N=24, W=120, theta=10, G=[1,12]. No pattern-size cap.
Pilot seed 202700, one repetition; main seeds 202701--202705, three repetitions.
Run Full and POERMH + Localize in seeded random order, serial fresh processes,
600 s / 8 GiB process-tree limit. No hidden warmup. Keep resource failures.
The JVM uses OpenJDK 23.0.2, one active processor, Serial GC, 32 MiB initial
and 7 GiB maximum heap; native mining itself uses one algorithm thread.

For cross-language comparison, report worker wall time including input/output
for both methods. The adapter time includes Java process startup, conversion,
native input rereading and candidate mining, candidate transfer, and Rust
localization. Also report native mining and localization components; do not
attribute the end-to-end ratio solely to search algorithms. Full reuses the
frozen release binary from EX-2; its original source archive is identified.

Memory records include sampled aggregate process-tree RSS, native Java kernel
peak RSS, and the sum of parent/Java kernel peaks as a conservative upper bound.
The enclosing-worker high-water mark may already include a child's peak, so
the sum may overcount. It is not a simultaneous peak and cannot justify a precise auxiliary
space comparison. JVM runtime overhead is included. Exact full output is
compared for every input across methods and repetitions before aggregation.
