"""Python reconstructions of the papers' window/candidate procedures for EX-1.

Scope: two simultaneous itemsets per rule, pattern F1, no runtime comparison.
Counting modes are mandatory. SSPMTW uses a declared forward window extension;
G-LSP uses Section 2 candidate periods and backward extension, not the all-period
Section 1 reference. See doc/ex1_reimplementation.md for repairs/assumptions.
Suffix-tree indexing is replaced by occurrence lists without changing the
one-symbol-side counts. These are our implementations, not author code.
"""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, product

import numpy as np

from experiments.iccde.local_references import ssp_counts


def threshold(value):
    result = Fraction(value)
    if not 0 < result <= 1:
        raise ValueError("threshold must be in (0, 1]")
    return result


def forward_windows(present, minwin, support):
    """Fig. 2 / Section 3.1: grow a frequent block to the right until failure.

    Emit the last passing interval on failure and at EOF. Reset both the trial
    and accepted windows on failure. A final short block can extend a preceding
    window, but is not an independent minwin-sized window.
    """
    support = threshold(support)
    if not isinstance(minwin, int) or minwin < 1:
        raise ValueError("minwin must be a positive integer")
    prefix = np.r_[0, np.cumsum(present, dtype=np.int64)]
    active = None
    result = []
    for start in range(0, len(present), minwin):
        end = min(len(present), start + minwin) - 1
        trial_start = active[0] if active is not None else start
        length = end - trial_start + 1
        count = int(prefix[end + 1] - prefix[trial_start])
        if length >= minwin and Fraction(count, length) >= support:
            active = (trial_start, end)
        else:
            if active is not None:
                result.append(active)
            active = None
    if active is not None:
        result.append(active)
    return result


def intersections(left, right, minwin):
    return sorted({(max(a, c), min(b, d)) for a, b in left for c, d in right
                   if min(b, d) - max(a, c) + 1 >= minwin})


def frequent_status_itemsets(baskets, minwin, support):
    """Figs. 2--4: grow itemsets and evaluate intersections of parent windows."""
    support = threshold(support)
    if not isinstance(minwin, int) or minwin < 1:
        raise ValueError("minwin must be a positive integer")
    data = list(map(set, baskets))
    alphabet = sorted(set().union(*data)) if data else []
    present = {(item,): np.array([item in b for b in data]) for item in alphabet}
    current = {x: forward_windows(p, minwin, support) for x, p in present.items()}
    current = {x: windows for x, windows in current.items() if windows}
    found = dict(current)
    k = 2
    while current:
        candidates = defaultdict(set)
        for x, y in combinations(sorted(current), 2):
            candidate = tuple(sorted(set(x) | set(y)))
            if len(candidate) == k:
                candidates[candidate].update(intersections(current[x], current[y], minwin))
        following = {}
        for x, windows in candidates.items():
            p = np.array([set(x) <= b for b in data])
            prefix = np.r_[0, np.cumsum(p, dtype=np.int64)]
            valid = [(a, b) for a, b in sorted(windows)
                     if Fraction(int(prefix[b+1]-prefix[a]), b-a+1) >= support]
            if valid:
                present[x] = p
                following[x] = valid
        found.update(following)
        current = following
        k += 1
    return found, present


def ssp_procedure_evidence(baskets, minwin, support, *, count_mode):
    """Figs. 5--6 for length-two rules; Definition 9 checks both sides in w.

    Time coverage filtering is disabled (mintcr=0), as fixed in EX-1. Longer
    sequences, strong rules and periodicity do not project to our target pairs.
    """
    support = threshold(support)
    if count_mode not in ("nonoverlap", "head", "tail"):
        raise ValueError("unknown SSPMTW counting interpretation")
    periods, present = frequent_status_itemsets(baskets, minwin, support)
    prefix = {x: np.r_[0, np.cumsum(p, dtype=np.int64)] for x, p in present.items()}
    result = []
    for x, y in product(sorted(periods), repeat=2):
        if set(x) & set(y):
            continue
        windows = intersections(periods[x], periods[y], minwin)
        if not windows:
            continue
        counts = ssp_counts(present[x], present[y], count_mode)
        evidence = []
        for start, end in windows:
            a = int(prefix[x][end+1]-prefix[x][start])
            b = int(prefix[y][end+1]-prefix[y][start])
            c = int(counts[start, end])
            length = end-start+1
            if a and min(Fraction(n, length) for n in (a, b, c)) >= support:
                evidence.append(dict(start=start, end=end, count=c, antecedent_count=a,
                                     consequent_count=b, denominator=length,
                                     support=str(Fraction(c, length)),
                                     confidence=str(Fraction(c, a))))
        if evidence:
            result.append(dict(left=list(x), right=list(y), windows=evidence))
    return result


def glsp_procedure_evidence(baskets, max_lag, *, count_mode):
    """Section 2.2/2.3 for one-symbol A and B; exact baskets are symbols.

    Candidate B-period endpoints are B occurrence positions. Extend the left
    endpoint by max_lag, clipping at the beginning of the observed sequence.
    Count only B occurrences in the candidate period, as in Section 2.3.
    'pairs-strict' follows its sum of preceding A counts; 'tail-strict' is the
    alternative counting interpretation, reported separately.
    """
    if not isinstance(max_lag, int) or max_lag < 0:
        raise ValueError("max_lag must be a nonnegative integer")
    if count_mode not in ("pairs-strict", "tail-strict"):
        raise ValueError("the Section 2 procedure requires strictly preceding A")
    symbols = [tuple(sorted(set(b))) for b in baskets]
    alphabet = sorted(set(symbols) - {()})
    n = len(symbols)
    present = {x: np.array([b == x for b in symbols]) for x in alphabet}
    prefix = {x: np.r_[0, np.cumsum(p, dtype=np.int64)] for x, p in present.items()}
    times = np.arange(n)
    result = []
    for x, y in product(alphabet, repeat=2):
        positions = np.flatnonzero(present[y]).tolist()
        before = prefix[x][times] - prefix[x][np.maximum(0, times-max_lag)]
        weights = present[y] * (before if count_mode == "pairs-strict" else before > 0)
        sums = np.r_[0, np.cumsum(weights, dtype=np.int64)]
        evidence = []
        for i, sp in enumerate(positions):
            start = max(0, sp-max_lag)
            for j in range(i, len(positions)):
                end = positions[j]
                count = int(sums[end+1]-sums[sp])
                a = int(prefix[x][end+1]-prefix[x][start])
                if not count or not a:
                    continue
                candidate_support = Fraction(j-i+1, end-sp+1)
                rule_support = Fraction(count, end-start+1)
                evidence.append(dict(start=start, end=end, candidate_start=sp,
                                     candidate_count=j-i+1, count=count,
                                     antecedent_count=a, denominator=end-start+1,
                                     candidate_support=str(candidate_support),
                                     support=str(rule_support),
                                     threshold_support=str(min(candidate_support, rule_support)),
                                     confidence=str(Fraction(count, a))))
        if evidence:
            result.append(dict(left=list(x), right=list(y), windows=evidence))
    return result


def select_procedure(evidence, support, confidence):
    support, confidence = threshold(support), threshold(confidence)
    return {(tuple(row["left"]), tuple(row["right"])) for row in evidence
            if any(Fraction(w.get("threshold_support", w["support"])) >= support
                   and Fraction(w["confidence"]) >= confidence for w in row["windows"])}


def threshold_frontiers(evidence):
    """Lossless index for repeated pattern-existence queries over saved windows.

    Keep support/confidence pairs that are not dominated by another window.
    This only accelerates threshold queries; all raw windows remain available.
    """
    result = {}
    for row in evidence:
        points = {(Fraction(w.get("threshold_support", w["support"])),
                   Fraction(w["confidence"])) for w in row["windows"]}
        frontier, best_confidence = [], Fraction(-1)
        for support, confidence in sorted(points, reverse=True):
            if confidence > best_confidence:
                frontier.append((support, confidence))
                best_confidence = confidence
        result[(tuple(row["left"]), tuple(row["right"]))] = frontier
    return result


def select_frontiers(frontiers, support, confidence):
    support, confidence = threshold(support), threshold(confidence)
    return {pattern for pattern, points in frontiers.items()
            if any(s >= support and c >= confidence for s, c in points)}
