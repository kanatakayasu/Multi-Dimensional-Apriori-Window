"""Declared grids, fixed before observing any thesis rerun results."""
from itertools import product


def grid(**axes):
    return [dict(zip(axes, values)) for values in product(*axes.values())]


CONFIG = dict(
    schema_version=1, seeds=[42, 55, 68], repeats=3, warmups=1, threads=1,
    timeout_seconds=180, reference_timeout_seconds=600, generation_timeout_seconds=180,
    memory_limit_bytes=6 * 1024**3,
    window_units='closed span W; B=W+1', pattern_length_limit=None,
    batch_time='after input parsing through mining return',
    stream_time='sum of push/watermark/finish call durations; parsing and output excluded',
    rss='kernel maximum RSS of measured process; sampled tree RSS additionally logged',
    dimension_comparison='deferred: existing settings retained; no pure dimension-causality claim',
    grids_1d={
        'LPFIM': grid(min_support_rate=[.1,.2,.3], max_gap=[10,30,100], min_duration=[10,100,1000]),
        'LPPM': grid(max_period=[5,10,25,50], min_duration=[5,25,100,500,1000], max_spill=[5,25,100,500]),
        'RPM': grid(max_period=[5,10,25,50,100,250], min_occurrences=[10], min_recurrence=[1]),
    },
    grids_md={
        'Colocation': grid(min_pi=[.1,.2,.3,.4,.5,.6,.7,.8,.9], radius=[1]),
        # A single explicit unavailable record until the weighted-window
        # specification can be verified; the legacy tau/window_t approximation
        # is not a parameterization of a reproduced STCP-Miner implementation.
        'STCP-Miner': [{}],
        'MZoom': grid(density_measure=['geo','ari','susp'], top_k=[1,2,3,5]),
        'D-Cube': grid(density_measure=['geo','ari','susp'], top_k=[1,2,3,5], policy=['density'], mass_threshold=[1.,1.2]),
        'CatchCore': grid(hs=[2,3], p=[.001,.01], cons=[10.,20.], etas=[5.,10.]),
        'ST-DBSCAN': grid(eps_time=[1,2,3], eps_space=[1,2,4,8], min_pts=[2,3,5]),
        'LISA': grid(weight=['queen','rook','knn3','knn5'], permutations=[999], seed=[42]),
    },
)
