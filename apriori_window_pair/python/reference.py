"""Small-input oracle: enumerate X, Y and count directly in original windows.

No side-tag reduction, position intersections, Apriori or interval pruning.
"""

from itertools import combinations, product

from .common import (CooccurrenceParameters, Parameters, RangeParameters, consecutive_ranges,
                     make_itemset_record, make_record, normalize_input, sort_records)


def _nonempty_subsets(items):
    items = sorted(items)
    return [frozenset(part) for size in range(1, len(items) + 1)
            for part in combinations(items, size)]


def mine(baskets, params: Parameters | RangeParameters | CooccurrenceParameters):
    baskets = normalize_input(baskets, params)
    if isinstance(params, CooccurrenceParameters):
        records = []
        for items in _nonempty_subsets(set().union(*baskets)):
            if params.max_length is not None and len(items) > params.max_length:
                continue
            starts = [s for s in range(len(baskets))
                      if sum(items <= basket for basket in baskets[s:s + params.window_span + 1])
                      >= params.threshold]
            if starts:
                records.append(make_itemset_record(items, params, consecutive_ranges(starts)))
        return sorted(records, key=lambda row: row["items"])
    min_lag, max_lag = params.lag_bounds
    if min_lag >= len(baskets) or params.window_span < min_lag:
        return []
    left_items = set().union(*baskets[:len(baskets) - min_lag])
    right_items = set().union(*baskets[min_lag:])
    records = []
    for left, right in product(_nonempty_subsets(left_items), _nonempty_subsets(right_items)):
        if params.max_length is not None and len(left) + len(right) > params.max_length:
            continue
        starts = []
        for start in range(len(baskets)):
            count = sum(
                start <= time and left <= baskets[time]
                and any(right <= baskets[end] for end in range(
                    time + min_lag,
                    min(time + max_lag, start + params.window_span, len(baskets) - 1) + 1,
                ))
                for time in range(len(baskets) - min_lag)
            )
            if count >= params.threshold:
                starts.append(start)
        if starts:
            records.append(make_record(left, right, params, starts))
    return sort_records(records)
