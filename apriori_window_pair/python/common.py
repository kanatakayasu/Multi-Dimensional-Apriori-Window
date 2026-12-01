"""Input contracts and output representation shared by the Python tools."""

from dataclasses import dataclass

I64_MAX = (1 << 63) - 1
I64_MIN = -(1 << 63)
USIZE_MAX = (1 << 64) - 1


@dataclass(frozen=True)
class Parameters:
    """Count antecedents in [s, s+window_span]; consequents may lie beyond it."""

    window_span: int
    threshold: int
    lag: int = 1
    max_length: int | None = None

    @property
    def lag_bounds(self):
        return self.lag, self.lag

    def validate(self):
        for name, minimum, maximum in (
            ("window_span", 0, I64_MAX),
            ("threshold", 1, USIZE_MAX),
            ("lag", 0, I64_MAX),
        ):
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f"{name} must be an integer in [{minimum}, {maximum}]")
        if self.max_length is not None and (
            type(self.max_length) is not int or not 2 <= self.max_length <= USIZE_MAX
        ):
            raise ValueError("max_length must be at least 2, or None for no limit")


@dataclass(frozen=True)
class RangeParameters:
    """Count each start once if a simultaneous consequent occurs within the lag bounds."""

    window_span: int
    threshold: int
    min_lag: int
    max_lag: int
    max_length: int | None = None

    @property
    def lag_bounds(self):
        return self.min_lag, self.max_lag

    def validate(self):
        Parameters(self.window_span, self.threshold, self.min_lag, self.max_length).validate()
        if type(self.max_lag) is not int or not self.min_lag <= self.max_lag <= I64_MAX:
            raise ValueError("max_lag must be an integer >= min_lag and <= I64_MAX")


@dataclass(frozen=True)
class CooccurrenceParameters:
    """Ordinary simultaneous itemsets, with a size bound on the union itself."""

    window_span: int
    threshold: int
    max_length: int | None = None

    def validate(self):
        Parameters(self.window_span, self.threshold).validate()
        if self.max_length is not None and (
            type(self.max_length) is not int or not 1 <= self.max_length <= USIZE_MAX
        ):
            raise ValueError("max_length must be at least 1, or None for no limit")


def normalize_input(baskets, params):
    params.validate()
    result = []
    for basket in baskets:
        items = set()
        for item in basket:
            if type(item) is not int or not I64_MIN <= item <= I64_MAX:
                raise ValueError("item IDs must be signed 64-bit integers")
            items.add(item)
        result.append(frozenset(items))
    if params.window_span + len(result) > I64_MAX:
        raise ValueError("window_span plus input length exceeds signed 64-bit coordinates")
    return result


def read_baskets(path):
    """One whitespace-separated basket per line; blank lines retain positions."""
    result = []
    with open(path, encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            try:
                result.append([int(item) for item in line.split()])
            except ValueError as error:
                raise ValueError(f"line {line_number}: invalid integer item ID") from error
    return result


def make_record(left, right, params, starts):
    return make_record_from_ranges(left, right, params, consecutive_ranges(starts))


def consecutive_ranges(starts):
    ranges = []
    for start in sorted(starts):
        if ranges and start == ranges[-1][1] + 1:
            ranges[-1][1] = start
        else:
            ranges.append([start, start])
    return ranges


def make_itemset_record(items, params, ranges):
    return {
        "items": sorted(items),
        "dense_start_ranges": [[a, b] for a, b in ranges],
        "intervals": [[a, b + params.window_span] for a, b in ranges],
    }


def make_record_from_ranges(left, right, params, ranges):
    lag_fields = ({"min_lag": params.min_lag, "max_lag": params.max_lag}
                  if isinstance(params, RangeParameters) else {"lag": params.lag})
    return {
        "left": sorted(left),
        "right": sorted(right),
        **lag_fields,
        "dense_start_ranges": [[a, b] for a, b in ranges],
        "intervals": [[a, b + params.window_span] for a, b in ranges],
    }


def sort_records(records):
    return sorted(records, key=lambda row: (row["left"], row["right"]))
