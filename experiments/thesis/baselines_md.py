"""Multidimensional thesis baselines with explicit output semantics.

Coordinates are (time, spatial axis 1, ...). Separate input rows remain separate
transactions, including rows with identical coordinates. Tensor methods receive
one count per distinct item in a row. Their native block item sets induce every
nonempty subset, with region equal to the Cartesian product of coordinate sets.
``_compact_output`` preserves that same prediction symbolically, without a
pattern-length limit or an exponentially large intermediate power set.

Colocation implements spatial clique table instances and participation index
(Shekhar and Huang, SSTD 2001), after projection onto the spatial axes. Its
native output has no region. ST-DBSCAN and LISA are conditional region methods;
only they accept known_patterns, and neither claims to discover itemsets.
"""
from __future__ import annotations

from collections import Counter, deque
from itertools import combinations, product
from math import isfinite
from numbers import Integral

from experiments.run import denseblock_wrappers as native


class BaselineUnavailable(RuntimeError):
    """A named method cannot currently be reproduced faithfully."""

    status = 'unavailable'
    reason_code = 'unverified_method_specification'


STCP_UNAVAILABLE = (
    "STCP-Miner requires the weighted sliding-window method of Qian et al. "
    "(2009), DOI 10.1109/ICICISYS.2009.5358192. The repository's legacy "
    "disjoint, unweighted time-slice approximation does not implement that "
    "method. A verified implementation/algorithm specification is unavailable; "
    "no approximate result is reported under its name."
)


def _events(events):
    rows = []
    n_dims = None
    for coordinates, items in events:
        coordinates = tuple(coordinates)
        items = tuple(items)
        if n_dims is None:
            n_dims = len(coordinates)
        if len(coordinates) != n_dims or n_dims < 2:
            raise ValueError("MD events require a consistent time plus spatial dimensions")
        if any(not isinstance(x, Integral) or x < 0 for x in coordinates):
            raise ValueError("coordinates must be nonnegative integers")
        if any(not isinstance(item, Integral) for item in items):
            raise ValueError("item IDs must be integers")
        rows.append((coordinates, frozenset(items)))
    return rows, n_dims


def _positive(value, name, *, zero=False):
    value = float(value)
    if not isfinite(value) or value < 0 or (value == 0 and not zero):
        raise ValueError(f"{name} must be {'nonnegative' if zero else 'positive'} and finite")
    return value


def _integer(value, name, minimum=1):
    if not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _block_output(blocks, compact):
    blocks = [block for block in blocks
              if block['c_set'] and all(block['spatial_sets'])]
    if compact:
        return {'blocks': blocks}
    patterns, regions = set(), {}
    for block in blocks:
        items = sorted(block['c_set'])
        cells = set(product(*block['spatial_sets']))
        for size in range(1, len(items) + 1):
            for pattern in combinations(items, size):
                patterns.add(pattern)
                regions.setdefault(pattern, set()).update(cells)
    return {'patterns': patterns, 'regions': regions}


def _dbscan_labels(coordinates, eps_time, eps_space, min_pts):
    """DBSCAN with separate temporal and Euclidean spatial neighborhoods.

    Neighborhoods include the point itself and each duplicate row. The spatial
    tree is only an exact index; no observations or returned cells are sampled.
    """
    import numpy as np
    from scipy.spatial import cKDTree

    points = np.asarray(coordinates, dtype=float)
    if not len(points):
        return np.empty(0, dtype=int)
    tree = cKDTree(points[:, 1:])
    labels = np.full(len(points), -1, dtype=int)
    visited = np.zeros(len(points), dtype=bool)

    def neighbors(index):
        return [int(j) for j in sorted(tree.query_ball_point(points[index, 1:], eps_space))
                if abs(points[j, 0] - points[index, 0]) <= eps_time]

    cluster = 0
    for index in range(len(points)):
        if visited[index]:
            continue
        visited[index] = True
        near = neighbors(index)
        if len(near) < min_pts:
            continue
        labels[index] = cluster
        pending = deque(near)
        queued = set(near)
        while pending:
            other = pending.popleft()
            if not visited[other]:
                visited[other] = True
                other_near = neighbors(other)
                if len(other_near) >= min_pts:
                    for j in other_near:
                        if j not in queued:
                            pending.append(j)
                            queued.add(j)
            # A point previously marked as noise can become a border point.
            if labels[other] == -1:
                labels[other] = cluster
        cluster += 1
    return labels


def _stdbscan(events, params, known_patterns):
    eps_time = _positive(params.get('eps_time', 2), 'eps_time', zero=True)
    eps_space = _positive(params.get('eps_space', 1), 'eps_space', zero=True)
    min_pts = _integer(params.get('min_pts', 5), 'min_pts')
    regions = {}
    for pattern in known_patterns:
        itemset = frozenset(pattern)
        coordinates = [coord for coord, items in events if itemset <= items]
        labels = _dbscan_labels(coordinates, eps_time, eps_space, min_pts)
        # Native cluster-member coordinates; no bounding box or window dilation.
        regions[tuple(sorted(itemset))] = {
            coord for coord, label in zip(coordinates, labels) if label >= 0}
    return {'regions': regions}


def _grid_neighbors(shape, weight):
    """Full Cartesian lattice weights, including unoccupied cells."""
    cells = list(product(*(range(size) for size in shape)))
    ids = {cell: index for index, cell in enumerate(cells)}
    if weight in ('knn3', 'knn5'):
        import numpy as np
        from libpysal.weights import KNN
        count = min(int(weight[-1]), len(cells) - 1)
        if not count:
            return cells, {0: []}
        weights = KNN.from_array(np.asarray(cells, dtype=float), k=count)
        return cells, weights.neighbors
    if weight == 'rook':
        offsets = [tuple(direction if axis == d else 0 for axis in range(len(shape)))
                   for d in range(len(shape)) for direction in (-1, 1)]
    elif weight == 'queen':
        offsets = [delta for delta in product((-1, 0, 1), repeat=len(shape)) if any(delta)]
    else:
        raise ValueError(f"unknown LISA weight: {weight}")
    return cells, {
        index: [ids[neighbor] for delta in offsets
                if (neighbor := tuple(c + d for c, d in zip(cell, delta))) in ids]
        for index, cell in enumerate(cells)
    }


def _lisa(events, n_dims, params, known_patterns):
    import numpy as np
    from esda import Moran_Local
    from libpysal.weights import W

    permutations = _integer(params.get('permutations', 999), 'permutations')
    seed = _integer(params.get('seed', 42), 'seed', minimum=0)
    alpha = _positive(params.get('alpha', .05), 'alpha')
    if alpha > 1:
        raise ValueError('alpha must be <= 1')
    if not events:
        return {'regions': {tuple(sorted(set(p))): set() for p in known_patterns}}
    observed_shape = tuple(max(coord[d] for coord, _ in events) + 1 for d in range(1, n_dims))
    shape = tuple(params.get('spatial_shape', observed_shape))
    if len(shape) != n_dims - 1:
        raise ValueError('spatial_shape must contain every spatial axis')
    for size, observed in zip(shape, observed_shape):
        _integer(size, 'spatial_shape')
        if size < observed:
            raise ValueError('spatial_shape excludes observed coordinates')
    cells, neighbors = _grid_neighbors(shape, params.get('weight', 'queen'))
    weights = W(neighbors, id_order=list(range(len(cells))), silence_warnings=True)
    # Spatial LISA has no temporal localization. Its spatial output is repeated
    # over the input's complete zero-based time domain, including empty ticks.
    times = range(max(coord[0] for coord, _ in events) + 1)
    regions = {}
    for pattern in known_patterns:
        itemset = frozenset(pattern)
        counts = Counter(coord[1:] for coord, items in events if itemset <= items)
        values = np.asarray([counts.get(cell, 0) for cell in cells], dtype=float)
        if len(values) < 2 or np.var(values) == 0:
            regions[tuple(sorted(itemset))] = set()
            continue
        moran = Moran_Local(values, weights, permutations=permutations,
                            seed=seed, n_jobs=1, keep_simulations=False)
        significant = [cells[i] for i in range(len(cells))
                       if moran.q[i] == 1 and moran.p_sim[i] <= alpha]
        regions[tuple(sorted(itemset))] = {
            (time, *cell) for time in times for cell in significant}
    return {'regions': regions}


def _colocation(events, params):
    """Exact spatial clique participation, with no pattern-size cap.

    Equal spatial locations are compressed with multiplicity, solely because
    they have identical neighborhood relations. Every feature occurrence still
    contributes to its participation-ratio denominator and numerator.
    """
    import numpy as np
    from scipy.spatial import cKDTree

    radius = _positive(params.get('radius', params.get('eps_space', 1)), 'radius', zero=True)
    min_pi = _positive(params.get('min_pi', params.get('tau', .1)), 'min_pi', zero=True)
    if min_pi > 1:
        raise ValueError('min_pi must be <= 1')
    instances = {}
    for coordinates, items in events:
        for item in items:
            instances.setdefault(item, Counter())[coordinates[1:]] += 1
    features = sorted(instances)
    if params.get('_compact_output', False) and features:
        # At each shared coordinate, one instance of every feature forms a
        # clique (distance zero). All copies at that coordinate participate.
        # This is a lower bound on the full feature set's participation index.
        common = set(instances[features[0]])
        for item in features[1:]:
            common.intersection_update(instances[item])
        witness_pi = min(sum(counts[cell] for cell in common) / sum(counts.values())
                         for counts in instances.values())
        if witness_pi >= min_pi:
            # PI is antimonotone: a prevalent full feature set proves that
            # EVERY nonempty subset is prevalent, with no further candidates.
            return {'pattern_sets': [tuple(features)]}
    locations = {item: sorted(instances[item]) for item in features}
    multiplicities = {item: [instances[item][cell] for cell in locations[item]] for item in features}
    totals = {item: sum(multiplicities[item]) for item in features}
    trees = {item: cKDTree(np.asarray(locations[item], dtype=float)) for item in features}
    pair_neighbors = {}

    def near(left, right):
        key = left, right
        if key not in pair_neighbors:
            pair_neighbors[key] = [set(indices) for indices in
                                   trees[left].query_ball_tree(trees[right], radius)]
        return pair_neighbors[key]

    # A row contains one spatial-location ID for each distinct feature type.
    tables = {(item,): [(index,) for index in range(len(locations[item]))]
              for item in features}
    patterns = set(tables)
    size = 2
    while tables:
        previous = sorted(tables)
        next_tables = {}
        for left_idx, left in enumerate(previous):
            for right in previous[left_idx + 1:]:
                if left[:-1] != right[:-1]:
                    continue
                candidate = left + (right[-1],)
                if not all(subset in tables for subset in combinations(candidate, size - 1)):
                    continue
                rows, participating = [], [set() for _ in candidate]
                new_feature = candidate[-1]
                # Join each prior clique with locations neighboring EVERY type.
                for row in tables[left]:
                    possible = None
                    for feature, location in zip(left, row):
                        neighbors = near(feature, new_feature)[location]
                        possible = set(neighbors) if possible is None else possible & neighbors
                        if not possible:
                            break
                    for location in sorted(possible or ()):
                        result = row + (location,)
                        rows.append(result)
                        for index, value in enumerate(result):
                            participating[index].add(value)
                pi = min(sum(multiplicities[item][j] for j in participating[i]) / totals[item]
                         for i, item in enumerate(candidate))
                if pi >= min_pi:
                    next_tables[candidate] = rows
                    patterns.add(candidate)
        tables = next_tables
        size += 1
    return {'patterns': patterns}


def run(method, events, params, known_patterns=None):
    """Run one uncapped native or conditional baseline parameter setting.

    STCP-Miner raises BaselineUnavailable instead of silently evaluating the
    legacy approximation. Dependency/runtime errors likewise propagate.
    """
    if method in ('STCP', 'STCP-Miner'):
        raise BaselineUnavailable(STCP_UNAVAILABLE)
    rows, n_dims = _events(events)
    params = dict(params)
    if method in ('ST-DBSCAN', 'LISA'):
        if known_patterns is None:
            raise ValueError(f'{method} requires explicitly supplied known_patterns')
        known_patterns = [tuple(sorted(set(pattern))) for pattern in known_patterns]
        if any(not pattern for pattern in known_patterns):
            raise ValueError('known_patterns must be nonempty itemsets')
        if method == 'ST-DBSCAN':
            return _stdbscan(rows, params, known_patterns)
        return _lisa(rows, n_dims, params, known_patterns)
    if method in ('Colocation', 'Co-location'):
        return _colocation(rows, params)
    density = params.get('density_measure', 'geo')
    top_k = _integer(params.get('top_k', 3), 'top_k')
    if density not in ('geo', 'ari', 'susp'):
        raise ValueError('density_measure must be geo, ari or susp')
    if method in ('MZoom', 'M-Zoom', 'MZoom_dD', 'M-Biz'):
        detector = native.collect_mbiz_blocks_official if method == 'M-Biz' else native.collect_mzoom_blocks_official
        blocks = detector(rows, n_dims, top_k, density_measure=density)
    elif method in ('D-Cube', 'DCube'):
        policy = params.get('policy', 'density')
        if policy not in ('density', 'cardinality'):
            raise ValueError('D-Cube policy must be density or cardinality')
        mass_threshold = _positive(params.get('mass_threshold', 1.), 'mass_threshold')
        if mass_threshold < 1:
            raise ValueError('D-Cube mass_threshold must be >= 1')
        blocks = native.collect_dcube_blocks_official(
            rows, n_dims, top_k, density_measure=density,
            policy=policy, mass_threshold=mass_threshold)
    elif method == 'CatchCore':
        blocks = native.collect_catchcore_blocks_official(
            rows, n_dims, hs=_integer(params.get('hs', 2), 'hs'),
            p=_positive(params.get('p', .01), 'p'),
            cons=_positive(params.get('cons', 10), 'cons'),
            etas=_positive(params.get('etas', 5), 'etas'),
            eps=_positive(params.get('eps', 1e-6), 'eps'))
    else:
        raise ValueError(f'unknown multidimensional baseline: {method}')
    return _block_output(blocks, params.get('_compact_output', False))
