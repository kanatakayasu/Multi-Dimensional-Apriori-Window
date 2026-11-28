"""Fixed-lag API using the same ordinary-left prepass and directed miner."""

from .common import Parameters, RangeParameters
from .range_prototype import mine as mine_range


def mine(baskets, params: Parameters):
    params.validate()
    records = mine_range(baskets, RangeParameters(
        params.window_span, params.threshold, params.lag, params.lag, params.max_length))
    return [{"left": row["left"], "right": row["right"], "lag": params.lag,
             "dense_start_ranges": row["dense_start_ranges"], "intervals": row["intervals"]}
            for row in records]
