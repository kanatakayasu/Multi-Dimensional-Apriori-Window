"""Declared thesis data generation. Coordinates are integer bins; empty rows remain."""
from pathlib import Path
import json
import numpy as np


def write_events(path, events):
    with open(path, 'w') as out:
        for coords, items in events:
            out.write('\t'.join(map(str, coords)) + '\t' + ','.join(map(str, sorted(set(items)))) + '\n')


def accuracy_1d(path, seed, length=10000, items=20):
    rng = np.random.default_rng(seed)
    baskets = rng.random((length, items)) < .05
    duration = length // 10
    intervals = []
    for index in range(5):
        left = index * (length // 5)
        right = left + duration
        planted = rng.random(right - left) < .8
        baskets[left:right, 2 * index] |= planted
        baskets[left:right, 2 * index + 1] |= planted
        intervals.append([left, right - 1, [2 * index + 1, 2 * index + 2]])
    write_events(path, (((t,), np.flatnonzero(b) + 1) for t, b in enumerate(baskets)))
    return dict(kind='accuracy_1d', seed=seed, length=length, items=items,
                background=.05, joint_probability=.8, operation='union', planted=intervals)


def accuracy_2d(path, seed, shape, side=100, items=40):
    rng = np.random.default_rng(seed)
    records = []
    width = side // (items // 2)
    for t in range(side):
        for x in range(side):
            basket = set(np.flatnonzero(rng.random(items) < .15) + 1)
            if not basket:
                basket.add(1)
            group, offset = divmod(x, width)
            active = (30 <= t <= 70)
            if shape == 'moving':
                # A one-cell band moves within each five-cell stripe.
                active = active and offset == min(width - 1, (t - 30) * width // 41)
            elif shape == 'intermittent':
                active = 15 <= t <= 35 or 65 <= t <= 85
            elif shape == 'expanding':
                active = 30 <= t <= 70 and offset < (1 if t <= 40 else 3 if t <= 55 else 5)
            elif shape != 'rectangle':
                raise ValueError(shape)
            if active and rng.random() < .25:
                basket.update([2 * group + 1, 2 * group + 2])
            records.append(((t, x), basket))
    write_events(path, records)
    return dict(kind='accuracy_2d', shape=shape, seed=seed, side=side, items=items,
                background=.15, planted_probability=.25, operation='union', empty_fill=1)


def scalability(path, dims, items=20, seed=42):
    rng = np.random.default_rng(seed)
    def rows():
        total = int(np.prod(dims))
        for begin in range(0, total, 10000):
            stop = min(total, begin + 10000)
            baskets = rng.random((stop - begin, items)) < .1
            coords = np.unravel_index(np.arange(begin, stop), dims)
            for offset, basket in enumerate(baskets):
                present = np.flatnonzero(basket) + 1
                yield tuple(axis[offset] for axis in coords), present if len(present) else [1]
    write_events(path, rows())
    return dict(kind='scalability', dims=dims, items=items, seed=seed, probability=.1, empty_fill=1)


def ablation(path, length=100000, items=48, seed=42):
    from experiments.run.thesis_ablation import synthetic
    baskets = synthetic(length, items, seed)
    write_events(path, (((t,), b) for t, b in enumerate(baskets)))
    return dict(kind='ablation_lcg', length=length, items=items, seed=seed)


def save_recipe(path, recipe):
    Path(str(path) + '.recipe.json').write_text(json.dumps(recipe, indent=2))
