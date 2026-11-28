"""Ordinary Apriori-Window prepass on the original, unshifted baskets.

The prototype scans surviving window starts directly. Rust reuses the existing
1D Full miner, including its scan skipping, and converts coverage back to starts.
"""

from bisect import bisect_left, bisect_right
from itertools import combinations

from .common import (CooccurrenceParameters, consecutive_ranges,
                     make_itemset_record, normalize_input)


def dense_itemsets(baskets, window_span, threshold, max_length=None):
    """Return itemset -> dense-start ranges; callers supply validated baskets."""
    if threshold > min(len(baskets), window_span + 1):
        return {}
    postings = {}
    for time, basket in enumerate(baskets):
        for item in basket:
            postings.setdefault(item, set()).add(time)

    def dense_starts(times, allowed):
        times = sorted(times)
        return {
            start for start in allowed
            if bisect_right(times, start + window_span) - bisect_left(times, start)
            >= threshold
        }

    starts_by_pattern = {}
    for item, times in sorted(postings.items()):
        starts = dense_starts(times, range(len(baskets)))
        if starts:
            starts_by_pattern[(item,)] = starts
    level = sorted(starts_by_pattern)
    limit = len(postings) if max_length is None else min(max_length, len(postings))
    for size in range(2, limit + 1):
        if not level:
            break
        previous = set(level)
        candidates = set()
        for first, second in combinations(level, 2):
            if first[:-1] == second[:-1]:
                candidate = first + (second[-1],)
                if all(part in previous for part in combinations(candidate, size - 1)):
                    candidates.add(candidate)
        next_level = []
        for candidate in sorted(candidates):
            allowed = set.intersection(*(
                starts_by_pattern[part] for part in combinations(candidate, size - 1)
            ))
            if not allowed:
                continue
            times = set.intersection(*(postings[item] for item in candidate))
            starts = dense_starts(times, allowed)
            if starts:
                starts_by_pattern[candidate] = starts
                next_level.append(candidate)
        level = next_level
    return {items: [tuple(pair) for pair in consecutive_ranges(starts)]
            for items, starts in starts_by_pattern.items()}


def mine(baskets, params: CooccurrenceParameters):
    baskets = normalize_input(baskets, params)
    ordinary = dense_itemsets(baskets, params.window_span, params.threshold, params.max_length)
    return [make_itemset_record(items, params, ranges)
            for items, ranges in sorted(ordinary.items())]
