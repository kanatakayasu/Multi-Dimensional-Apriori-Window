"""Enumerate FITI's frequent intertransaction itemset definition, not optimized FITI.

Tung et al. (2003), definitions 2.2--2.6 and section 3, subproblem 1.
Each nonempty input timestamp is a transaction; gaps remain on the time axis.
All original transaction anchors, including those near the end, are retained.
This reference deliberately does not claim to implement FILT/FIT tables.
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path


def mine(baskets, maxspan, min_support):
    """Return all frequent tagged itemsets containing at least one offset-0 item."""
    if type(maxspan) is not int or maxspan < 1:
        raise ValueError('maxspan must be a positive integer')
    threshold = Fraction(str(min_support))
    if not 0 < threshold <= 1:
        raise ValueError('min_support must be a fraction in (0,1]')
    data = [frozenset(b) for b in baskets]
    anchors = [t for t, basket in enumerate(data) if basket]
    count = len(anchors)
    if not count:
        return []
    required = (threshold.numerator * count + threshold.denominator - 1) // threshold.denominator
    # Definition 2.3: each window is a set of (item, relative offset) literals.
    mega = [frozenset((x, d) for d in range(min(maxspan, len(data) - t))
                      for x in data[t + d]) for t in anchors]
    tags = sorted(set().union(*mega), key=lambda tag: (tag[1], tag[0]))
    tids = {tag: frozenset(i for i, transaction in enumerate(mega) if tag in transaction)
            for tag in tags}
    results = []

    def visit(prefix, occurrences, first):
        for i in range(first, len(tags)):
            tag = tags[i]
            # Once offset-0 tags have passed, an unanchored set cannot become valid.
            if not prefix and tag[1] != 0:
                break
            hits = tids[tag] if occurrences is None else occurrences & tids[tag]
            if len(hits) < required:
                continue
            pattern = prefix + (tag,)
            results.append(dict(items=[dict(item=x, offset=d) for x, d in pattern],
                                support_count=len(hits), support_denominator=count,
                                support=str(Fraction(len(hits), count))))
            visit(pattern, hits, i + 1)

    visit((), None, 0)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True, help='JSON list of baskets')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--maxspan', type=int, required=True)
    parser.add_argument('--min-support', required=True, help='Exact fraction or decimal')
    args = parser.parse_args()
    patterns = mine(json.loads(args.input.read_text()), args.maxspan, args.min_support)
    with args.output.open('x') as out:
        json.dump(dict(implementation='FITI-definition-reference', original_algorithm=False,
                       output_scope='frequent intertransaction itemsets; no rule generation',
                       timestamp_origin=0, transaction_policy='nonempty timestamps; gaps preserved',
                       parameters=dict(maxspan=args.maxspan, min_support=args.min_support),
                       patterns=patterns), out, ensure_ascii=False, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
