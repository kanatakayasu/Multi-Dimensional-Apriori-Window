"""Independent enumeration of CP-growth's published output definition.

This is NOT the authors' CP-growth algorithm or its optimized implementation.
Reference: Lorpunmanee & Kamonsantiroj (2019), definitions 6--11, section 4.1.
No proposed-miner output, ground-truth patterns, local window, or lag union is used.
"""

import argparse
import json
from pathlib import Path


def periodic_components(times, per, min_ps):
    """Maximal occurrence groups connected by gaps <= per, then minPS selection."""
    if per < 1 or min_ps < 1:
        raise ValueError('per and min_ps must be positive')
    groups = []
    for t in sorted(set(times)):
        if not groups or t - groups[-1][-1] > per:
            groups.append([t])
        else:
            groups[-1].append(t)
    return [dict(start=g[0], end=g[-1], support=len(g))
            for g in groups if len(g) >= min_ps]


def mine(baskets, extension_width, per, min_ps, min_rec):
    """Enumerate all nonempty relative-time-tagged patterns without a size cap.

    Source timestamps are t=0..T-1; offset j occurs at anchor t if the item is
    present at t+j. This is the paper's positive timestamps shifted down by 1.
    extension_width means offsets 0..extension_width-1, NOT our density window W.
    """
    if any(type(v) is not int or v < 1
           for v in (extension_width, per, min_ps, min_rec)):
        raise ValueError('all parameters must be positive integers')
    data = [frozenset(b) for b in baskets]
    items = sorted(set().union(*data)) if data else []
    if any(type(item) is not int for item in items):
        raise ValueError('item identifiers must be integers')
    vertical = []
    for offset in range(min(extension_width, len(data))):
        for item in items:
            tids = frozenset(t for t in range(len(data) - offset)
                             if item in data[t + offset])
            if len(tids) >= min_ps * min_rec:
                vertical.append(((item, offset), tids))
    results = []

    def visit(prefix, prefix_times, begin):
        for i in range(begin, len(vertical)):
            tag, tids = vertical[i]
            times = tids if prefix_times is None else prefix_times & tids
            # Recurrence itself is NOT anti-monotone: subsets can bridge periods.
            # Only this necessary bound on total support is used for pruning.
            if len(times) < min_ps * min_rec:
                continue
            pattern = prefix + (tag,)
            intervals = periodic_components(times, per, min_ps)
            if len(intervals) >= min_rec:
                results.append(dict(items=[dict(item=x, offset=d) for x, d in pattern],
                                    support=len(times), recurrence=len(intervals),
                                    periodic_intervals=intervals))
            visit(pattern, times, i + 1)

    visit((), None, 0)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='JSON list of baskets')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--extension-width', type=int, required=True)
    parser.add_argument('--per', type=int, required=True)
    parser.add_argument('--min-ps', type=int, required=True)
    parser.add_argument('--min-rec', type=int, required=True)
    args = parser.parse_args()
    results = mine(json.loads(args.input.read_text()), args.extension_width,
                   args.per, args.min_ps, args.min_rec)
    with args.output.open('x') as out:
        json.dump(dict(implementation='CP-growth-definition-reference',
                       original_algorithm=False, timestamp_origin=0,
                       parameters=dict(extension_width=args.extension_width,
                                       per=args.per, min_ps=args.min_ps, min_rec=args.min_rec),
                       patterns=results), out, ensure_ascii=False, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
