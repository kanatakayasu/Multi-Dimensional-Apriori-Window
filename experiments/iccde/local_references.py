"""Explicit definition reconstructions for exploratory local-pattern comparison.

These are NOT implementations of TW-Apriori or the LP-tree algorithm. SSPMTW
uses all block-aligned intervals, relaxing its unspecified merge order. G-LSP
uses Section 1's interval definition for one-symbol sides, with exact basket
records as symbols. See paper/3_ICCDE2027/doc/ex1_local_protocol.md before use.
No proposed ground truth, W, theta, or proposed window test enters mining.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations, product

import numpy as np


def itemsets(baskets):
    """All observed nonempty simultaneous subsets, without a size cutoff."""
    return sorted({part for b in baskets for k in range(1, len(b) + 1)
                   for part in combinations(sorted(set(b)), k)})


def interval_counts(present):
    prefix = np.r_[0, np.cumsum(present, dtype=np.int32)]
    return prefix[1:][None, :] - prefix[:-1][:, None]


def pair_counts(left, right, min_lag=1, max_lag=None):
    """Number of timestamp pairs wholly inside each inclusive interval."""
    n = len(left)
    lag = np.arange(n)[None, :] - np.arange(n)[:, None]
    edges = left[:, None] & right[None, :] & (lag >= min_lag)
    if max_lag is not None:
        edges &= lag <= max_lag
    prefix = np.pad(edges.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    s, e = np.indices((n, n))
    return prefix[e+1, e+1] - prefix[s, e+1] - prefix[e+1, s] + prefix[s, s]


def ssp_counts(left, right, mode):
    n = len(left)
    s, e = np.indices((n, n))
    if mode == 'nonoverlap':
        # Greedy earliest-finishing length-two episodes; no shared endpoints.
        counts = np.zeros((n, n), dtype=np.int32)
        for start in range(n):
            pending = False
            count = 0
            for end in range(start, n):
                if right[end] and pending:
                    count += 1
                    pending = False
                elif left[end]:
                    pending = True
                counts[start, end] = count
        return counts
    if mode == 'head':
        latest = np.maximum.accumulate(np.where(right, np.arange(n), -1))
        prefix = np.r_[0, np.cumsum(left, dtype=np.int32)]
        return np.maximum(0, prefix[np.maximum(0, latest)][None, :] - prefix[s])
    if mode == 'tail':
        earliest = np.minimum.accumulate(np.where(left, np.arange(n), n)[::-1])[::-1]
        prefix = np.r_[0, np.cumsum(right, dtype=np.int32)]
        return np.maximum(0, prefix[e+1] - prefix[np.minimum(n, earliest+1)][:, None])
    raise ValueError(mode)


def glsp_counts(left, right, max_lag, mode):
    if mode == 'pairs-strict':
        return pair_counts(left, right, 1, max_lag)
    if mode not in ('tail-inclusive', 'tail-strict'):
        raise ValueError(mode)
    n = len(left)
    latest = np.maximum.accumulate(np.where(left, np.arange(n), -n-1))
    if mode == 'tail-strict':
        latest = np.r_[-n-1, latest[:-1]]
    # For each start s, a B is counted once iff a suitable A remains inside s..B.
    eligible = (right & (np.arange(n)-latest <= max_lag))[None, :] & (
        latest[None, :] >= np.arange(n)[:, None])
    return np.cumsum(eligible, axis=1, dtype=np.int32)


def _frontier(s, e, count, denominator, antecedent_count, extra=None):
    """Lossless support/confidence frontier for pattern-existence queries.

    Each retained point has one real witness interval and exact integer counts.
    Removing dominated intervals cannot change whether ANY interval passes two
    lower thresholds. It is not a reconstruction of the original output windows.
    """
    records = {}
    valid = np.flatnonzero((count > 0) & (antecedent_count > 0))
    numerators = count if extra is None else np.minimum(count, extra)
    # Repeated counts/lengths have identical thresholds; retain one witness.
    keys = np.column_stack((count[valid], numerators[valid], denominator[valid], antecedent_count[valid]))
    _, unique = np.unique(keys, axis=0, return_index=True)
    for i in valid[unique]:
        numerator = int(count[i]) if extra is None else min(int(count[i]), int(extra[i]))
        support = Fraction(numerator, int(denominator[i]))
        confidence = Fraction(int(count[i]), int(antecedent_count[i]))
        records.setdefault((support, confidence), dict(
            start=int(s[i]), end=int(e[i]), count=int(count[i]),
            support_numerator=numerator, denominator=int(denominator[i]),
            antecedent_count=int(antecedent_count[i]),
            support=str(support), confidence=str(confidence)))
    result, best_confidence = [], Fraction(-1)
    for (support, confidence), row in sorted(records.items(), reverse=True):
        if confidence > best_confidence:
            result.append(row)
            best_confidence = confidence
    return result


def ssp_frontiers(baskets, minwin, mode):
    """SSPMTW-inspired aligned-interval reconstruction (merge-order relaxation)."""
    if minwin < 1:
        raise ValueError('minwin must be positive')
    n = len(baskets)
    subsets = itemsets(baskets)
    data = list(map(set, baskets))
    present = {x: np.array([set(x) <= b for b in data]) for x in subsets}
    boundaries = list(range(0, n, minwin)) + [n]
    intervals = [(s, stop-1) for s, stop in combinations(boundaries, 2) if stop-s >= minwin]
    if not intervals:
        return []
    s, e = np.array(intervals).T
    length = e-s+1
    counts = {x: interval_counts(p)[s, e] for x, p in present.items()}
    result = []
    for x, y in product(subsets, repeat=2):
        if set(x) & set(y):  # Definition 9.
            continue
        c = ssp_counts(present[x], present[y], mode)[s, e]
        # Both sides AND the sequence must satisfy the same local support.
        points = _frontier(s, e, c, length, counts[x], np.minimum(counts[x], counts[y]))
        if points:
            result.append(dict(left=list(x), right=list(y), frontier=points))
    return result


def glsp_frontiers(baskets, max_lag, mode):
    """Section-1 definition, exact-record alphabet, all inclusive intervals.

    For one-symbol B, the original duration parameter equals max_lag + 1.
    Multi-symbol contiguous strings cannot denote simultaneous sets; their
    output is not projected to pairs of simultaneous itemsets.
    """
    if max_lag < 0:
        raise ValueError('max_lag must be nonnegative')
    symbols = list(map(lambda b: tuple(sorted(set(b))), baskets))
    alphabet = sorted(set(symbols)-{()})
    present = {x: np.array([b == x for b in symbols]) for x in alphabet}
    s, e = np.triu_indices(len(baskets))
    length = e-s+1
    counts = {x: interval_counts(p)[s, e] for x, p in present.items()}
    result = []
    for x, y in product(alphabet, repeat=2):
        c = glsp_counts(present[x], present[y], max_lag, mode)[s, e]
        points = _frontier(s, e, c, length, counts[x])
        if points:
            result.append(dict(left=list(x), right=list(y), frontier=points))
    return result


def select(frontiers, support, confidence):
    support, confidence = Fraction(support), Fraction(confidence)
    return {(tuple(r['left']), tuple(r['right'])) for r in frontiers
            if any(Fraction(p['support']) >= support and Fraction(p['confidence']) >= confidence
                   for p in r['frontier'])}
