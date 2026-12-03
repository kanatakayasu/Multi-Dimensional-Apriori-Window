"""Deterministic Bernoulli backgrounds and planted simultaneous directed pairs."""
from __future__ import annotations

from pathlib import Path
import numpy as np

MOTIFS = [([0], [1]), ([2, 3], [4]), ([5], [6, 7]), ([8, 9], [10, 11])]


def generate(length, items, seed, profile='localized', planted_lag=(1, 12)):
    if length < 1 or items < 12:
        raise ValueError('require T >= 1 and N >= 12')
    if profile not in {'localized', 'misaligned', 'fragmented', 'dense', 'shuffled'}:
        raise ValueError('unknown profile')
    lag_low, lag_high = planted_lag
    if not 0 <= lag_low <= lag_high:
        raise ValueError('require 0 <= planted lag minimum <= maximum')
    # Separate streams preserve prefixes when T changes at fixed N.
    rng = lambda stream: np.random.default_rng(np.random.SeedSequence([seed, stream]))
    data = np.zeros((length, items), dtype=np.bool_)
    for item in range(items):
        data[:, item] = rng(item).random(length) < 1 / items
    times = np.arange(length)
    motifs = MOTIFS
    if profile == 'misaligned':
        # Reserved A,B,C have no background. Their two directed parents and
        # their simultaneous AB antecedent occupy separated phases.
        data[:, :3] = False
        phase = rng(1000).integers(6000)
        within = (times + phase) % 6000
        for index, (left, right, low, high) in enumerate([
            ([0], [2], 0, 1200), ([1], [2], 2000, 3200),
            ([0, 1], [], 4000, 5200),
        ]):
            active = (within >= low) & (within < high)
            starts = times[active & (rng(1100 + index).random(length) < .2)]
            data[np.ix_(starts, left)] = True
            if right:
                # Draw one lag per timestamp, keeping prefix invariance.
                ends = starts + rng(1200 + index).integers(lag_low, lag_high + 1, length)[starts]
                data[np.ix_(ends[ends < length], right)] = True
        motifs = MOTIFS[2:]
    for index, (left, right) in enumerate(motifs):
        active_length, period, probability = (60, 300, .2) if profile == 'fragmented' else (1200, 6000, .2)
        phase = rng(2000 + index).integers(period)
        active = np.ones(length, dtype=bool) if profile == 'dense' else (times + phase) % period < active_length
        starts = times[active & (rng(2100 + index).random(length) < probability)]
        ends = starts + rng(2200 + index).integers(lag_low, lag_high + 1, length)[starts]
        data[np.ix_(starts, left)] = True
        data[np.ix_(ends[ends < length], right)] = True
    if profile == 'shuffled':
        # Permute whole baskets: exact item counts AND basket-size histogram.
        data = data[rng(3000).permutation(length)]
    return data


def write_input(path, data):
    """Keep a newline for every timestamp, including the final empty basket."""
    path = Path(path)
    with path.open('w') as out:
        for offset in range(0, len(data), 10000):
            out.writelines(' '.join(map(str, np.flatnonzero(row))) + '\n'
                           for row in data[offset:offset + 10000])
    sizes = data.sum(axis=1)
    return dict(T=len(data), N=data.shape[1], occurrences=int(sizes.sum()),
                nonempty=int(np.count_nonzero(sizes)), mean_basket_size=float(sizes.mean()),
                max_basket_size=int(sizes.max()),
                item_counts=data.sum(axis=0).tolist(),
                basket_size_histogram=np.bincount(sizes.astype(int)).tolist())
