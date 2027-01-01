"""Exact interval evaluation for the common-atomic-input EX-1 protocol.

Mining never receives ground truth. Native periods are retained; clipping and
union are applied only to the temporal-coverage evaluation.
"""
from fractions import Fraction
from itertools import product

from experiments.iccde.f1_grid import score
from experiments.iccde.local_paper_methods import forward_windows


def atomic_sequence(baskets):
    if any(len(b) > 1 for b in baskets):
        raise ValueError('Expected common atomic baskets')
    return [b[0] if b else None for b in baskets]


def ssp_atomic_evidence(baskets, minwin, support, mode):
    """Independent Python counting on the actual candidate periods, not T² tables.

With one symbol per timestamp all simultaneous sets of size >1 are empty.
This is an exact specialization of the documented SSPMTW reconstruction.
"""
    symbols = atomic_sequence(baskets)
    alphabet = sorted(set(symbols) - {None})
    periods = {x: forward_windows([s == x for s in symbols], minwin, support)
               for x in alphabet}
    support = Fraction(support)
    if mode not in ('nonoverlap', 'head', 'tail'):
        raise ValueError(mode)
    result = []
    for x, y in product(alphabet, repeat=2):
        if x == y:
            continue
        windows = sorted({(max(a, c), min(b, d)) for a, b in periods[x]
                          for c, d in periods[y] if min(b, d)-max(a, c)+1 >= minwin})
        evidence = []
        for a, b in windows:
            left = [t for t in range(a, b+1) if symbols[t] == x]
            right = [t for t in range(a, b+1) if symbols[t] == y]
            if mode == 'head':
                count = sum(any(t < u for u in right) for t in left)
            elif mode == 'tail':
                count = sum(any(t < u for t in left) for u in right)
            else:
                pending, count = False, 0
                for s in symbols[a:b+1]:
                    if s == y and pending:
                        count += 1
                        pending = False
                    elif s == x:
                        pending = True
            length = b-a+1
            if left and min(Fraction(n, length) for n in (len(left), len(right), count)) >= support:
                evidence.append(dict(start=a, end=b, count=count,
                    antecedent_count=len(left), consequent_count=len(right), denominator=length,
                    support=str(Fraction(count, length)), confidence=str(Fraction(count, len(left)))))
        if evidence:
            result.append(dict(left=[x], right=[y], windows=evidence))
    return result


def period_mask(start, end, length):
    start, end = max(0, start), min(length-1, end)
    return ((1 << (end-start+1))-1) << start if start <= end else 0


def pattern_key(row):
    return tuple(row['left']), tuple(row['right'])


def coverage(rows, length, *, proposed=False):
    result = {}
    for row in rows:
        mask = 0
        periods = row['intervals'] if proposed else [(w['start'], w['end']) for w in row['windows']]
        for a, b in periods:
            mask |= period_mask(a, b, length)
        result[pattern_key(row)] = mask
    return result


def prepare(evidence, length):
    """Parse rational thresholds once, preserving every native period."""
    return [(pattern_key(row), [(Fraction(w.get('threshold_support', w['support'])),
                                Fraction(w['confidence']), w['count'],
                                period_mask(w['start'], w['end'], length))
                               for w in row['windows']]) for row in evidence]


def select_coverage(prepared, support, confidence, minimum=1):
    support, confidence = Fraction(support), Fraction(confidence)
    result = {}
    for key, windows in prepared:
        bits, passed = 0, False
        for s, c, count, mask in windows:
            if s >= support and c >= confidence and count >= minimum:
                bits |= mask
                passed = True
        if passed:
            result[key] = bits
    return result


def select_periods(evidence, support, confidence, minimum=1):
    support, confidence = Fraction(support), Fraction(confidence)
    result = []
    for row in evidence:
        windows = [w for w in row['windows']
                   if Fraction(w.get('threshold_support', w['support'])) >= support
                   and Fraction(w['confidence']) >= confidence and w['count'] >= minimum]
        if windows:
            result.append(dict(left=row['left'], right=row['right'], windows=windows))
    return result


def integer_evidence(rows):
    """Canonical full periods and counts, independent of rational display text."""
    fields = ('start', 'end', 'count', 'antecedent_count', 'consequent_count',
              'denominator', 'candidate_start', 'candidate_count')
    return [dict(left=r['left'], right=r['right'], windows=[
        {k: w[k] for k in fields if k in w and w[k] is not None} for w in r['windows']]) for r in rows]


def metrics(predicted, truth):
    row = score(set(predicted), set(truth))
    per_pattern = [Fraction((bits & predicted.get(p, 0)).bit_count(),
                            (bits | predicted.get(p, 0)).bit_count()) for p, bits in truth.items()]
    mean = sum(per_pattern, Fraction()) / len(per_pattern) if per_pattern else None
    keys = set(truth) | set(predicted)
    intersection = sum((truth.get(p, 0) & predicted.get(p, 0)).bit_count() for p in keys)
    union = sum((truth.get(p, 0) | predicted.get(p, 0)).bit_count() for p in keys)
    joint = Fraction(intersection, union) if union else Fraction(1)
    return row | dict(jaccard=float(mean) if mean is not None else None,
                      jaccard_exact=str(mean) if mean is not None else None,
                      joint_jaccard=float(joint), joint_jaccard_exact=str(joint))


def selection_key(row):
    return Fraction(row['f1_exact']), Fraction(row['jaccard_exact'] or '0'), -row['grid_index']


def encode_coverage(masks):
    return [dict(left=list(x), right=list(y), coverage_hex=hex(bits))
            for (x, y), bits in sorted(masks.items())]
