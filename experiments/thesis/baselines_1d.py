"""Definition-based 1D baselines, independent of Apriori-Window ground truth.

These adapters reproduce native LPFIM, LPPM and recurring-pattern interval
semantics. They use exhaustive vertical transaction-ID enumeration instead of
the publications' optimized candidate/tree search; their runtimes therefore
do not represent the original implementations. See baselines_1d_sources.md.
"""

from bisect import bisect_left, bisect_right
from fractions import Fraction
from math import isfinite

from apriori_window.python.multidim.exact_reference import iter_supported_patterns


def _normalize_events(events):
    normalized = []
    for coords, basket in events:
        if len(coords) != 1 or type(coords[0]) is not int or coords[0] < 0:
            raise ValueError("1D baseline coordinates must be nonnegative integer timestamps")
        if any(type(item) is not int for item in basket):
            raise ValueError("item identifiers must be integers")
        normalized.append((coords[0], tuple(sorted(set(basket)))))
    normalized.sort(key=lambda event: event[0])
    if any(a[0] == b[0] for a, b in zip(normalized, normalized[1:])):
        raise ValueError("1D baselines require one basket per timestamp; do not merge baskets")
    return normalized


def _integer(params, name, minimum):
    value = params[name]
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _parameters(method, params):
    schemas = {
        "LPFIM": {"min_support_rate", "max_gap", "min_duration"},
        "LPPM": {"max_period", "max_spill", "min_duration"},
        "RPM": {"max_period", "min_occurrences", "min_recurrence"},
    }
    method = method.upper()
    if method not in schemas:
        raise ValueError(f"unknown 1D baseline: {method}")
    expected = schemas[method]
    if set(params) != expected:
        missing = sorted(expected - set(params))
        extra = sorted(set(params) - expected)
        raise ValueError(f"{method} parameters: missing={missing}, unexpected={extra}")
    if method == "LPFIM":
        rate = params["min_support_rate"]
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not isfinite(rate):
            raise ValueError("min_support_rate must be finite and in (0, 1]")
        if not 0 < rate <= 1:
            raise ValueError("min_support_rate must be finite and in (0, 1]")
        # Decimal parameter text avoids floating-point boundary misclassification.
        parsed = {
            "min_support_rate": Fraction(str(rate)),
            "max_gap": _integer(params, "max_gap", 1),
            "min_duration": _integer(params, "min_duration", 0),
        }
        minimum_support = 2 if parsed["min_duration"] else 1
    elif method == "LPPM":
        parsed = {
            "max_period": _integer(params, "max_period", 1),
            "max_spill": _integer(params, "max_spill", 0),
            "min_duration": _integer(params, "min_duration", 0),
        }
        # Algorithm 3 starts an interval from two actual occurrences. The
        # terminal database timestamp only closes an already started interval.
        minimum_support = 2
    else:
        parsed = {
            "max_period": _integer(params, "max_period", 1),
            "min_occurrences": _integer(params, "min_occurrences", 1),
            "min_recurrence": _integer(params, "min_recurrence", 1),
        }
        minimum_support = parsed["min_occurrences"] * parsed["min_recurrence"]
    return method, parsed, minimum_support


def _lpfim_intervals(times, database_times, min_support_rate, max_gap, min_duration):
    """Mahanta et al. Section 3 / Algorithm 4.1, closed-interval support."""
    result = []
    first = 0
    for stop in range(1, len(times) + 1):
        if stop < len(times) and times[stop] - times[stop - 1] < max_gap:
            continue
        start, end = times[first], times[stop - 1]
        if end - start >= min_duration:
            count = stop - first
            total = bisect_right(database_times, end) - bisect_left(database_times, start)
            if count * min_support_rate.denominator >= total * min_support_rate.numerator:
                result.append((start, end))
        first = stop
    return result


def _lppm_intervals(times, database_end, max_period, max_spill, min_duration):
    """Fournier-Viger et al. Algorithm 3 (time2interval)."""
    result = []
    start = None
    spill = 0
    previous = times[0]
    for current in times[1:]:
        gap = current - previous
        if start is None and gap <= max_period:
            start = previous
            spill = max_spill
        if start is not None:
            spill = max(0, spill + gap - max_period)
            if spill > max_spill:
                if previous - start >= min_duration:
                    result.append((start, previous))
                start = None
        previous = current
    if start is not None:
        spill = max(0, spill + database_end - previous - max_period)
        end = previous if spill > max_spill else database_end
        if end - start >= min_duration:
            result.append((start, end))
    return result


def _rpm_intervals(times, max_period, min_occurrences, min_recurrence):
    """Kiran et al. Definitions 5--9: maximal runs, support, recurrence."""
    result = []
    first = 0
    for stop in range(1, len(times) + 1):
        if stop < len(times) and times[stop] - times[stop - 1] <= max_period:
            continue
        if stop - first >= min_occurrences:
            result.append((times[first], times[stop - 1]))
        first = stop
    return result if len(result) >= min_recurrence else []


def mine_intervals(method, events, params):
    """Return {pattern: native closed intervals}, without any ground truth.

    Input has one basket per nonnegative integer timestamp. Empty baskets are
    retained: they count as transactions for LPFIM, and determine the final
    database timestamp for LPPM. Missing timestamps are not fabricated.
    Duplicate items within a basket are normalized; duplicate timestamps are
    rejected rather than merged into false co-occurrences. Singleton patterns
    are returned, and no upper bound on pattern length is imposed.
    """
    method, parsed, minimum_support = _parameters(method, params)
    normalized = _normalize_events(events)
    if not normalized:
        return {}
    database_times = [time for time, _ in normalized]
    result = {}
    # Only a global support lower bound is used. In particular, a rejected
    # LPFIM/RPM pattern must not prune its extensions: neither acceptance
    # criterion is safely anti-monotone under native interval splitting.
    for pattern, tids in iter_supported_patterns(
        (basket for _, basket in normalized), minimum_support
    ):
        times = sorted(database_times[tid] for tid in tids)
        if method == "LPFIM":
            intervals = _lpfim_intervals(times, database_times, **parsed)
        elif method == "LPPM":
            intervals = _lppm_intervals(times, database_times[-1], **parsed)
        else:
            intervals = _rpm_intervals(times, **parsed)
        if intervals:
            result[pattern] = intervals
    return result


def run(method, events, params):
    """Return patterns and native interval unions as integer (time,) cells.

    This is the common thesis baseline interface. Region conversion never
    applies an AW window, AW threshold, or ground-truth pattern selection.
    """
    intervals = mine_intervals(method, events, params)
    return {
        "patterns": set(intervals),
        "regions": {
            pattern: {(time,) for start, end in blocks for time in range(start, end + 1)}
            for pattern, blocks in intervals.items()
        },
    }
