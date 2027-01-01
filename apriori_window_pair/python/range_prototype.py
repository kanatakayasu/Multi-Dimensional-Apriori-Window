"""Lag-range Apriori with antecedent postings and Scan Stride Skipping.

Ordinary dense left itemsets bound the search before two-sided parent pruning.
A rare consequent can support many starts, so right frequency cannot prune it.
"""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product

from .common import RangeParameters, make_record_from_ranges, normalize_input, sort_records
from .ordinary_prototype import dense_itemsets


def _intersect_ranges(first, second):
    result = []
    i = j = 0
    while i < len(first) and j < len(second):
        lo, hi = max(first[i][0], second[j][0]), min(first[i][1], second[j][1])
        if lo <= hi:
            result.append((lo, hi))
        if first[i][1] < second[j][1]:
            i += 1
        else:
            j += 1
    return result


def _parents(left, right):
    if len(left) > 1:
        for i in range(len(left)):
            yield left[:i] + left[i + 1:], right
    if len(right) > 1:
        for i in range(len(right)):
            yield left, right[:i] + right[i + 1:]


def _candidate_ranges(left, right, ordinary, level, anchors, parent_pruning=True):
    allowed = [(0, anchors - 1)]
    if ordinary is not None:
        allowed = _intersect_ranges(ordinary.get(left, []), allowed)
    for parent in _parents(left, right):
        if parent not in level:
            return []
        if parent_pruning:
            allowed = _intersect_ranges(allowed, level[parent])
        if not allowed:
            break
    return allowed


def _matching_starts(left_times, right_times, params):
    """Keep each antecedent once if an observed consequent satisfies the lag.

    Matching is independent of W: only the antecedent must be in the window.
    Intersect consequent itemsets before calling this function.
    """
    result = []
    end_index = 0
    for start in left_times:
        while end_index < len(right_times) and right_times[end_index] - start < params.min_lag:
            end_index += 1
        if end_index == len(right_times):
            break
        if right_times[end_index] - start <= params.max_lag:
            result.append(start)
    return result


def _append_range(result, lo, hi):
    if result and result[-1][1] + 1 == lo:
        result[-1] = (result[-1][0], hi)
    else:
        result.append((lo, hi))


def _stride_ranges(times, params, allowed):
    """Ordinary surplus/deficit skipping on sorted unique antecedent times.

    Each allowed component is scanned separately; skips never bridge its gaps.
    The same formulas also cover W=0 and a threshold of one.
    """
    result = []
    for lo, hi in allowed:
        start = lo
        while start <= hi:
            i = bisect_left(times, start)
            j = bisect_right(times, start + params.window_span)
            count = j - i
            if count >= params.threshold:
                end = min(times[j - params.threshold], hi)
                _append_range(result, start, end)
                start = end + 1
            else:
                q = j + params.threshold - count - 1
                if q >= len(times):
                    break
                start = max(start + 1, times[q] - params.window_span)
    return result


def _dense_ranges(left_times, right_times, params, allowed):
    return _stride_ranges(_matching_starts(left_times, right_times, params), params, allowed)


def _start_scan(left_times, right_times, params, allowed):
    """Evaluate every allowed start, with the same antecedent-only support."""
    times = _matching_starts(left_times, right_times, params)
    result = []
    for lo, hi in allowed:
        for start in range(lo, hi + 1):
            count = (bisect_right(times, start + params.window_span)
                     - bisect_left(times, start))
            if count >= params.threshold:
                _append_range(result, start, start)
    return result


def mine(baskets, params: RangeParameters, *, variant="full"):
    """Exact mining; experimental variants remove only specified mechanisms."""
    if variant not in {"full", "left-only", "parent-only", "no-interval", "start-scan", "no-interval-no-skip"}:
        raise ValueError("unknown mining variant")
    left_pruning = variant in {"full", "left-only", "start-scan"}
    parent_pruning = variant in {"full", "parent-only", "start-scan"}
    baskets = normalize_input(baskets, params)
    anchors = len(baskets) - params.min_lag
    if anchors <= 0:
        return []
    if params.threshold > min(anchors, params.window_span + 1):
        return []

    # Every counted start is an ordinary occurrence of the full left itemset
    # in this same window. A nonempty right side needs at least one size slot.
    left_limit = None if params.max_length is None else params.max_length - 1
    ordinary = (dense_itemsets(baskets, params.window_span, params.threshold, left_limit)
                if left_pruning else None)
    if left_pruning and not ordinary:
        return []

    singleton = defaultdict(list)
    for time, basket in enumerate(baskets):
        for item in basket:
            singleton[item].append(time)
    cache = {(item,): times for item, times in singleton.items()}

    def times(items):
        if items not in cache:
            # Intersect in the original time coordinate BEFORE matching lags.
            other = set(singleton[items[-1]])
            cache[items] = [t for t in times(items[:-1]) if t in other]
        return cache[items]

    left_items = (sorted(items[0] for items in ordinary if len(items) == 1)
                  if left_pruning else
                  sorted(item for item, ts in singleton.items() if len(ts) >= params.threshold))
    right_items = sorted(item for item, ts in singleton.items() if ts[-1] >= params.min_lag)
    level = {}
    records = []

    def evaluate(left, right, allowed):
        solver = _start_scan if variant in {"start-scan", "no-interval-no-skip"} else _dense_ranges
        ranges = solver(times(left), times(right), params, allowed)
        if ranges:
            records.append(make_record_from_ranges(left, right, params, ranges))
        return ranges

    for a, b in product(left_items, right_items):
        key = ((a,), (b,))
        allowed = _candidate_ranges(*key, ordinary, level, anchors, parent_pruning)
        if not allowed:
            continue
        ranges = evaluate(*key, allowed)
        if ranges:
            level[key] = ranges

    size = 2
    limit = params.max_length if params.max_length is not None else 2 * len(singleton)
    while level and size < limit:
        candidates = set()
        for left, right in level:
            candidates.update((left + (item,), right) for item in left_items
                              if item > left[-1]
                              and (not left_pruning or left + (item,) in ordinary))
            candidates.update((left, right + (item,)) for item in right_items if item > right[-1])
        next_level = {}
        for left, right in sorted(candidates):
            allowed = _candidate_ranges(left, right, ordinary, level, anchors, parent_pruning)
            if allowed:
                ranges = evaluate(left, right, allowed)
                if ranges:
                    next_level[left, right] = ranges
        level = next_level
        size += 1
    return sort_records(records)
