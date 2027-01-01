"""Small Python prototype of 1D immediate-subset pruning (no stride skipping)."""
from itertools import combinations


def mine_1d(baskets, span, threshold):
    """Return covered intervals and the number of evaluated window starts."""
    items = sorted(set().union(*(set(b) for b in baskets)))
    starts = {}
    evaluations = 0
    for size in range(1, len(items) + 1):
        for pattern in combinations(items, size):
            if size == 1:
                allowed = set(range(len(baskets)))
            else:
                subsets = list(combinations(pattern, size - 1))
                if any(q not in starts for q in subsets):
                    continue
                allowed = set.intersection(*(starts[q] for q in subsets))
            dense = set()
            for left in sorted(allowed):
                evaluations += 1
                if sum(set(pattern) <= set(b) for b in baskets[left:left + span + 1]) >= threshold:
                    dense.add(left)
            if dense:
                starts[pattern] = dense
    result = {}
    for pattern, dense in starts.items():
        intervals = []
        for left in sorted(dense):
            if intervals and intervals[-1][1] - span + 1 == left:
                intervals[-1] = intervals[-1][0], left + span
            else:
                intervals.append((left, left + span))
        result[pattern] = intervals
    return result, evaluations
