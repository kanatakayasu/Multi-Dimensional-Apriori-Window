"""Same-task comparison implementations for ICCDE EX-1/EX-2.

These are experimental constructions, not implementations of named external
papers. Only the independent reference.py is used as a correctness oracle.
"""
from bisect import bisect_left, bisect_right
from collections import defaultdict

from .common import make_record_from_ranges, normalize_input, sort_records
from .ordinary_prototype import dense_itemsets


def _parents(left, right):
    for side, items in enumerate((left, right)):
        if len(items) > 1:
            for i in range(len(items)):
                reduced = items[:i] + items[i + 1:]
                yield (reduced, right) if side == 0 else (left, reduced)


def _matches(left, right, params):
    """One earliest witness per antecedent, with a monotone right pointer."""
    result, j = [], 0
    for t in left:
        while j < len(right) and right[j] - t < params.min_lag:
            j += 1
        if j == len(right):
            break
        if right[j] - t <= params.max_lag:
            result.append((t, right[j]))
    return result


def _search(times, items, params, right_times=None):
    """Apriori growth based solely on support in the supplied posting domain."""
    left_items = [item for item in items if len(times((item,))) >= params.threshold]
    right_times = times if right_times is None else right_times
    right_items = [item for item in items if right_times((item,))]
    candidates = {((a,), (b,)) for a in left_items for b in right_items}
    size = 2
    limit = params.max_length or 2 * len(items)
    while candidates and size <= limit:
        level = set()
        for left, right in sorted(candidates):
            matches = _matches(times(left), right_times(right), params)
            if len(matches) >= params.threshold:
                level.add((left, right))
                yield (left, right), matches
        candidates = set()
        for left, right in level:
            candidates.update((left + (i,), right) for i in left_items if i > left[-1])
            candidates.update((left, right + (i,)) for i in right_items if i > right[-1])
        candidates = {key for key in candidates if all(p in level for p in _parents(*key))}
        size += 1


def _localize(matches, params):
    events = defaultdict(int)
    for t, _ in matches:
        events[max(0, t - params.window_span)] += 1
        events[t + 1] -= 1
    ranges, previous, count = [], None, 0
    for point, delta in sorted(events.items()):
        if previous is not None and count >= params.threshold:
            if ranges and ranges[-1][1] + 1 == previous:
                ranges[-1][1] = point - 1
            else:
                ranges.append([previous, point - 1])
        count += delta
        previous = point
    return ranges


def localize_candidates(baskets, params, candidates):
    """Filter an external candidate superset; do not generate missing pairs."""
    baskets = normalize_input(baskets, params)
    cache, records = {}, []
    for left, right in sorted({(tuple(sorted(set(a))), tuple(sorted(set(b)))) for a,b in candidates}):
        if not left or not right:
            raise ValueError('candidate sides must be nonempty')
        if params.max_length is not None and len(left) + len(right) > params.max_length:
            continue
        for items in [left, right]:
            if items not in cache:
                cache[items] = [t for t,basket in enumerate(baskets) if set(items) <= basket]
        ranges = _localize(_matches(cache[left], cache[right], params), params)
        if ranges:
            records.append(make_record_from_ranges(left, right, params, ranges))
    return sort_records(records)


def mine(baskets, params, *, method):
    """Window-Apriori, Global-Match + Localize, or fixed-lag tagging."""
    if method not in {"window-apriori", "global-localize", "fixed-tag"}:
        raise ValueError("unknown comparison method")
    baskets = normalize_input(baskets, params)
    if method == "fixed-tag" and params.min_lag != params.max_lag:
        raise ValueError("fixed-tag requires a single lag")
    anchors = len(baskets) - params.min_lag
    if anchors <= 0 or params.threshold > min(anchors, params.window_span + 1):
        return []
    items = sorted(set().union(*baskets))
    if method == "fixed-tag":
        n = len(items)
        ids = {item: i for i, item in enumerate(items)}
        tagged = [{ids[i] for i in baskets[t]}
                  | {n + ids[i] for i in baskets[t + params.min_lag]}
                  for t in range(anchors)]
        found = dense_itemsets(tagged, params.window_span,
                              params.threshold, params.max_length)
        records = []
        for tags, ranges in found.items():
            left = [items[i] for i in tags if i < n]
            right = [items[i - n] for i in tags if i >= n]
            if left and right:
                records.append(make_record_from_ranges(left, right, params, ranges))
        return sort_records(records)

    cache = {(i,): [t for t, basket in enumerate(baskets) if i in basket] for i in items}

    def times(key):
        if key not in cache:
            right = set(cache[(key[-1],)])
            cache[key] = [t for t in times(key[:-1]) if t in right]
        return cache[key]

    records = []
    if method == "global-localize":
        for (left, right), matches in _search(times, items, params):
            # The search retains globally frequent parents even if localization
            # is empty. Reuse these matches instead of matching a second time.
            ranges = _localize(matches, params)
            if ranges:
                records.append(make_record_from_ranges(left, right, params, ranges))
    else:
        found = defaultdict(list)
        for s in range(anchors):
            def local_times(key):
                ts = times(key)
                return ts[bisect_left(ts, s):bisect_right(ts, s + params.window_span)]
            # Only antecedents are restricted to the observation window.
            for key, _ in _search(local_times, items, params, right_times=times):
                ranges = found[key]
                if ranges and ranges[-1][1] + 1 == s:
                    ranges[-1][1] = s
                else:
                    ranges.append([s, s])
        records = [make_record_from_ranges(*key, params, ranges) for key, ranges in found.items()]
    return sort_records(records)
