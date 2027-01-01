"""Finite counterexample search accompanying the mathematical proof review.

Run from the repository root:
    python3 paper/3_ICCDE2027/doc/proof_review_20261204_verify.py

This is not a formal proof or a performance experiment. It checks the printed
stride equations and the existing Python algorithms against direct definitions.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from apriori_window_pair.python.common import CooccurrenceParameters, RangeParameters
from apriori_window_pair.python.ordinary_prototype import mine as ordinary_mine
from apriori_window_pair.python.range_prototype import _matching_starts, mine as lag_mine


def subsets(items, include_empty=False):
    return [tuple(c) for k in range(0 if include_empty else 1, len(items) + 1)
            for c in combinations(items, k)]


def components(points):
    result = []
    for t in sorted(points):
        if result and result[-1][1] + 1 == t:
            result[-1][1] = t
        else:
            result.append([t, t])
    return result


def paper_stride(times, W, theta, allowed, dense, stats):
    """Literal printed updates, asserting every classified block individually."""
    result = set()
    for a, b in allowed:
        s = a
        while s <= b:
            i, j = bisect_left(times, s), bisect_right(times, s + W)
            c = j - i
            if c >= theta:
                nxt = min(b + 1, times[i + c - theta] + 1)
                stats['dense_steps'] += 1
            else:
                q = j + theta - c - 1
                assert q == i + theta - 1
                nxt = (min(b + 1, max(s + 1, times[q] - W))
                       if q < len(times) else b + 1)
                stats['sparse_steps'] += 1
            assert s < nxt <= b + 1
            block = set(range(s, nxt))
            assert (block <= dense) if c >= theta else not (block & dense)
            if c >= theta:
                result.update(block)
            s = nxt
    return result


def check_records(rows, expected, W, directed):
    actual = {}
    for row in rows:
        key = ((tuple(row['left']), tuple(row['right'])) if directed else tuple(row['items']))
        assert key not in actual
        assert key in expected, (key, 'unexpected pattern')
        ranges = components(expected[key])
        assert row['dense_start_ranges'] == ranges, (key, row, ranges)
        assert row['intervals'] == [[a, b + W] for a, b in ranges]
        actual[key] = row
    assert actual.keys() == expected.keys(), ('pattern mismatch', actual.keys(), expected.keys())


def main():
    sources = [
        'paper/3_ICCDE2027/jpn/sec/03_problem_definition.tex',
        'paper/3_ICCDE2027/jpn/sec/04_proposed_method.tex',
        'paper/3_ICCDE2027/jpn/main.tex', 'paper/3_ICCDE2027/doc/formalization.md',
        'apriori_window_pair/python/range_prototype.py',
        'apriori_window_pair/python/ordinary_prototype.py',
        'apriori_window_pair/python/common.py', 'apriori_window_1d/src/apriori.rs',
        'apriori_window_pair/src/range.rs', 'apriori_window_pair/src/ordinary.rs',
    ]
    snapshot = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}
    stats = Counter()
    for T in range(7):
        ranges = [(set(R), components(R)) for R in subsets(tuple(range(T + 1)), True)]
        for L in subsets(tuple(range(T)), True):
            for W, theta in product(range(T + 2), range(1, T + 3)):
                dense = {s for s in range(T + 1) if sum(s <= t <= s + W for t in L) >= theta}
                for R, allowed in ranges:
                    assert paper_stride(L, W, theta, allowed, dense, stats) == dense & R
                    stats['stride_cases'] += 1
    print('Stride equations:', stats['stride_cases'], 'cases passed.', flush=True)

    # All streams over two possible items up to length 3, and three up to length 2.
    for N, max_T in ((2, 3), (3, 2)):
        universe = tuple(range(N))
        baskets = [frozenset(x) for x in subsets(universe, True)]
        for T in range(max_T + 1):
            for data in product(baskets, repeat=T):
                stats['streams'] += 1
                observed = tuple(sorted(set().union(*data)))
                itemsets = subsets(observed)
                occurrence = {X: tuple(t for t, D in enumerate(data) if set(X) <= D) for X in itemsets}
                pairs = list(product(itemsets, repeat=2))
                for W in range(T + 2):
                    ordinary_support = {
                        X: [{t for t in range(T) if s <= t <= s + W and set(X) <= data[t]}
                            for s in range(T + 1)] for X in itemsets
                    }
                    for theta in range(1, T + 3):
                        expected = {X: {s for s, support in enumerate(v) if len(support) >= theta}
                                    for X, v in ordinary_support.items()}
                        expected = {X: starts for X, starts in expected.items() if starts}
                        check_records(ordinary_mine(data, CooccurrenceParameters(W, theta)), expected, W, False)
                        stats['ordinary_enumerations'] += 1
                    for lo in range(T + 2):
                        for hi in range(lo, T + 2):
                            witnesses = {
                                (X, Y): {t for t in range(T) if set(X) <= data[t] and any(
                                    set(Y) <= data[u] and lo <= u - t <= hi for u in range(T))}
                                for X, Y in pairs
                            }
                            support = {P: [times & set(range(s, s + W + 1)) for s in range(T + 1)]
                                       for P, times in witnesses.items()}
                            for X, Y in pairs:
                                matched = _matching_starts(occurrence[X], occurrence[Y], RangeParameters(W, 1, lo, hi))
                                assert set(matched) == witnesses[X, Y] and len(matched) == len(set(matched))
                                for s, S in enumerate(support[X, Y]):
                                    assert S == {t for t in matched if s <= t <= s + W}
                                    assert S <= ordinary_support[X][s]
                                    if S:
                                        assert s <= T - 1 - lo
                                    for X1, Y1 in product(subsets(X), subsets(Y)):
                                        assert S <= support[X1, Y1][s]
                                    stats['support_set_checks'] += 1
                            for theta in range(1, T + 3):
                                expected = {P: {s for s, S in enumerate(v) if len(S) >= theta}
                                            for P, v in support.items()}
                                expected = {P: starts for P, starts in expected.items() if starts}
                                params = RangeParameters(W, theta, lo, hi)
                                check_records(lag_mine(data, params), expected, W, True)
                                stats['lag_enumerations'] += 1
        print('Enumeration and support checks passed for', N, 'possible items.', flush=True)

    for name, digest in snapshot.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, ('source changed', name)
    result = dict(date='2026-12-04', source_sha256=snapshot,
                  verifier_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  counts=dict(stats), failures=0,
                  stride_scope='All L subsets of [0,T-1], all R subsets of [0,T], T=0..6; W=0..T+1; theta=1..T+2',
                  enumeration_scope='All streams over N=2 items for T=0..3 and N=3 for T=0..2; W=0..T+1; theta=1..T+2; all 0<=g_min<=g_max<=T+1',
                  proof_status='Finite checks are supporting evidence only; mathematical reasoning is in the review.',
                  paper_and_implementation_unchanged=True, experiments_rerun=False)
    out = Path(__file__).with_name('proof_review_20261204_checks.json')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(stats)), flush=True)


if __name__ == '__main__':
    main()
