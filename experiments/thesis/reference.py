"""Independent exact GT: global TID support plus forward box sums on integer grids."""
from itertools import product
import numpy as np
from apriori_window.python.multidim.exact_reference import iter_supported_patterns, start_components
from apriori_window.python.multidim.evaluation import covered_cells, window_bins


def dense_starts_array(occurrences, spans, dimensions):
    """Return support array for every nonnegative start, zero-padded at the right."""
    window_bins(spans)
    if len(dimensions) != len(spans) or any(type(n) is not int or n < 1 for n in dimensions):
        raise ValueError('grid dimensions must be positive integers matching the spans')
    grid = np.zeros(dimensions, dtype=np.int64)
    for coord in occurrences:
        coord = tuple(coord)
        if len(coord) != len(dimensions) or any(
            type(c) is not int or not 0 <= c < n for c, n in zip(coord, dimensions)
        ):
            raise ValueError('occurrence coordinates must be integer bins inside the grid')
        grid[coord] += 1
    cumulative = np.pad(grid, [(1, 0)] * len(dimensions))
    for axis in range(len(dimensions)):
        cumulative = cumulative.cumsum(axis=axis)
    result = np.zeros(dimensions, dtype=np.int64)
    lows = [np.arange(size) for size in dimensions]
    highs = [np.minimum(lows[j] + min(spans[j] + 1, dimensions[j]), dimensions[j])
             for j in range(len(spans))]
    for mask in product([0, 1], repeat=len(spans)):
        arrays = [lows[j] if low else highs[j] for j, low in enumerate(mask)]
        result += (-1) ** sum(mask) * cumulative[np.ix_(*arrays)]
    return result


def exact_truth(events, spans, threshold):
    """No proposed-miner outputs, temporal stride, or local subset regions used."""
    window_bins(spans)
    if type(threshold) is not int or threshold < 1:
        raise ValueError('threshold must be a positive integer')
    events = [(tuple(coords), tuple(items)) for coords, items in events]
    for coords, _ in events:
        if len(coords) != len(spans) or any(type(c) is not int or c < 0 for c in coords):
            raise ValueError('coordinates must be nonnegative integer bins matching the spans')
    if not events:
        return {}, {}
    dims = [max(c[j] for c, _ in events) + 1 for j in range(len(spans))]
    blocks = {}
    for pattern, tids in iter_supported_patterns((items for _, items in events), threshold):
        counts = dense_starts_array((events[t][0] for t in tids), spans, dims)
        starts = (tuple(int(c) for c in row) for row in np.argwhere(counts >= threshold))
        for origin, intervals in start_components(starts).items():
            blocks[pattern, origin] = intervals
    return blocks, covered_cells(blocks, spans)
