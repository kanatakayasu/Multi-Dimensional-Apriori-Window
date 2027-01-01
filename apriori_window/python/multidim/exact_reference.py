"""Uncapped ground truth independent of the Rust miners.

Vertical transaction-ID intersections enumerate only globally supported
itemsets. Local support is counted by direct contributions to every containing
window start, without temporal stride or local subset-region pruning.
"""
from collections import Counter, defaultdict
from itertools import product
import json

try:
    from .evaluation import window_bins
except ImportError:
    from evaluation import window_bins


def read_tsv_events(path, dimensions):
    """Read rows separately at unit bin size (also retain empty transactions)."""
    import math
    events = []
    with open(path) as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip() or line.startswith('#'):
                continue
            fields = line.rstrip('\r\n').split('\t')
            if len(fields) != dimensions + 1:
                raise ValueError(f'line {line_number}: expected coordinates and one item field')
            raw = [float(c) for c in fields[:-1]]
            if any(not math.isfinite(c) or c < 0 for c in raw):
                raise ValueError(f'line {line_number}: invalid coordinates')
            coords = tuple(math.floor(c) for c in raw)
            basket = tuple(int(i.strip()) for i in fields[-1].split(',') if i.strip())
            events.append((coords, basket))
    return events


def iter_supported_patterns(baskets, threshold=1):
    """Yield (sorted pattern, transaction IDs) once, with no length cap.

    A locally dense pattern must occur in at least threshold distinct input
    transactions globally. Prefix extensions cannot increase that count.
    Duplicate items in a basket count once; duplicate rows remain distinct.
    """
    if type(threshold) is not int or threshold < 1:
        raise ValueError('threshold must be a positive integer')
    postings = defaultdict(set)
    for tid, basket in enumerate(baskets):
        for item in set(basket):
            postings[item].add(tid)
    roots = [(item, tids) for item, tids in sorted(postings.items()) if len(tids) >= threshold]
    # Explicit iterators avoid recursion limits on long baskets.
    stack = [((), roots, iter(range(len(roots))))]
    while stack:
        prefix, extensions, indices = stack[-1]
        idx = next(indices, None)
        if idx is None:
            stack.pop()
            continue
        item, tids = extensions[idx]
        pattern = prefix + (item,)
        yield pattern, tids
        children = []
        for other, other_tids in extensions[idx + 1:]:
            common = tids & other_tids
            if len(common) >= threshold:
                children.append((other, common))
        if children:
            stack.append((pattern, children, iter(range(len(children)))))


def dense_starts(occurrences, spans, threshold):
    """Direct support counting at every start that contains an occurrence."""
    window_bins(spans)
    if type(threshold) is not int or threshold < 1:
        raise ValueError('threshold must be a positive integer')
    counts = Counter()
    for coords in occurrences:
        if len(coords) != len(spans) or any(type(c) is not int or c < 0 for c in coords):
            raise ValueError('coordinates must be nonnegative integer bins of the given dimension')
        counts.update(product(*(range(max(0, c - w), c + 1) for c, w in zip(coords, spans))))
    return {start for start, count in counts.items() if count >= threshold}


def iter_exact_starts(events, spans, threshold):
    """Yield (pattern, all dense starts); never take a miner's output as GT."""
    window_bins(spans)
    events = [(tuple(c), tuple(b)) for c, b in events]
    for coords, _ in events:
        if len(coords) != len(spans) or any(type(c) is not int or c < 0 for c in coords):
            raise ValueError('invalid discretized coordinates')
    for pattern, tids in iter_supported_patterns((b for _, b in events), threshold):
        starts = dense_starts((events[tid][0] for tid in tids), spans, threshold)
        if starts:
            yield pattern, starts


def start_components(starts):
    """Group full start coordinates by spatial origin, retaining time gaps."""
    groups = defaultdict(list)
    for start in starts:
        groups[start[1:]].append(start[0])
    result = {}
    for origin, times in sorted(groups.items()):
        components = []
        for time in sorted(times):
            if components and components[-1][1] + 1 == time:
                components[-1] = components[-1][0], time
            else:
                components.append((time, time))
        result[origin] = components
    return result


def exact_blocks(events, spans, threshold):
    """Return {(pattern, spatial origin): dense-start components}."""
    return {(pattern, origin): blocks
            for pattern, starts in iter_exact_starts(events, spans, threshold)
            for origin, blocks in start_components(starts).items()}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, help='JSON list of [integer coordinates, basket]')
    parser.add_argument('--window-span', required=True, help='closed spans W, comma separated')
    parser.add_argument('--threshold', required=True, type=int)
    args = parser.parse_args()
    spans = [int(w) for w in args.window_span.split(',')]
    with open(args.input) as source:
        events = json.load(source)
    # Stream complete output by pattern; do not retain every pattern's region.
    for pattern, starts in iter_exact_starts(events, spans, args.threshold):
        for origin, blocks in start_components(starts).items():
            for a, b in blocks:
                print(json.dumps(dict(pattern=pattern, spatial_start=origin,
                                      start=a, end=b + spans[0])))


if __name__ == '__main__':
    main()
