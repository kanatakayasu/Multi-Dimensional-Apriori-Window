"""Lag-range Apriori with simultaneous itemset postings and endpoint sweeps.

Ordinary dense left itemsets bound the search before two-sided parent pruning.
A rare consequent can support many starts, so right frequency cannot prune it.
"""

from bisect import bisect_left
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


def _candidate_ranges(left, right, ordinary, level, anchors):
    allowed = _intersect_ranges(ordinary.get(left, []), [(0, anchors - 1)])
    for parent in _parents(left, right):
        allowed = _intersect_ranges(allowed, level.get(parent, []))
        if not allowed:
            break
    return allowed


def _dense_ranges(left_times, right_times, params, allowed):
    events = defaultdict(int)
    allowed_ends = [hi for _, hi in allowed]
    end_index = 0
    max_lag = min(params.max_lag, params.window_span)
    for start in left_times:
        while end_index < len(right_times) and right_times[end_index] - start < params.min_lag:
            end_index += 1
        if end_index == len(right_times):
            break
        end = right_times[end_index]
        if end - start > max_lag:
            continue
        # Each distinct start contributes once on [end-W, start]. Intersect
        # with the parent candidate ranges before counting event endpoints.
        lo = max(0, end - params.window_span)
        i = bisect_left(allowed_ends, lo)
        while i < len(allowed) and allowed[i][0] <= start:
            a, b = max(lo, allowed[i][0]), min(start, allowed[i][1])
            events[a] += 1
            events[b + 1] -= 1
            i += 1
    result = []
    count = 0
    previous = None
    for point, delta in sorted(events.items()):
        if previous is not None and count >= params.threshold:
            if result and result[-1][1] + 1 == previous:
                result[-1] = (result[-1][0], point - 1)
            else:
                result.append((previous, point - 1))
        count += delta
        previous = point
    return result


def mine(baskets, params: RangeParameters):
    baskets = normalize_input(baskets, params)
    anchors = len(baskets) - params.min_lag
    if anchors <= 0 or params.window_span < params.min_lag:
        return []
    if params.threshold > min(anchors, params.window_span - params.min_lag + 1):
        return []

    # Every counted start is an ordinary occurrence of the full left itemset
    # in this same window. A nonempty right side needs at least one size slot.
    left_limit = None if params.max_length is None else params.max_length - 1
    ordinary = dense_itemsets(baskets, params.window_span, params.threshold, left_limit)
    if not ordinary:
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

    left_items = sorted(items[0] for items in ordinary if len(items) == 1)
    right_items = sorted(item for item, ts in singleton.items() if ts[-1] >= params.min_lag)
    level = {}
    records = []

    def evaluate(left, right, allowed):
        ranges = _dense_ranges(times(left), times(right), params, allowed)
        if ranges:
            records.append(make_record_from_ranges(left, right, params, ranges))
        return ranges

    for a, b in product(left_items, right_items):
        key = ((a,), (b,))
        allowed = _candidate_ranges(*key, ordinary, level, anchors)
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
                              if item > left[-1] and left + (item,) in ordinary)
            candidates.update((left, right + (item,)) for item in right_items if item > right[-1])
        next_level = {}
        for left, right in sorted(candidates):
            allowed = _candidate_ranges(left, right, ordinary, level, anchors)
            if allowed:
                ranges = evaluate(left, right, allowed)
                if ranges:
                    next_level[left, right] = ranges
        level = next_level
        size += 1
    return sort_records(records)
