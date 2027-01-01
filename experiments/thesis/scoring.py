"""Exact scoring of compact outputs, without enumerating a 40-item power set."""
from itertools import product
from apriori_window.python.multidim.evaluation import pattern_scores, scores


def union_power_sets_count(item_sets):
    """Cardinality of the union of nonempty power sets by aggregated intersections.

    Equal/subsumed native blocks are removed. Terms remain signed exact Python
    integers; no size limit or sampling is used.
    """
    maximal = []
    for items in sorted({frozenset(s) for s in item_sets}, key=lambda s: (-len(s), sorted(s))):
        if items and not any(items <= existing for existing in maximal):
            maximal.append(items)
    terms = {}
    for items in maximal:
        changes = {items: 1}
        for previous, weight in terms.items():
            intersection = previous & items
            if intersection:
                changes[intersection] = changes.get(intersection, 0) - weight
        for intersection, weight in changes.items():
            terms[intersection] = terms.get(intersection, 0) + weight
            if terms[intersection] == 0:
                del terms[intersection]
    return sum(weight * (2 ** len(items) - 1) for items, weight in terms.items())


def _score_pattern_sets(item_sets, truth):
    """Score the exact union of nonempty powersets, without region claims."""
    count = union_power_sets_count(item_sets)
    tp = sum(any(set(pattern) <= items for items in item_sets) for pattern in truth)
    precision = tp / count if count else float(not truth)
    recall = tp / len(truth) if truth else float(count == 0)
    f1 = 2 * tp / (count + len(truth)) if count or truth else 1.
    return dict(precision=precision, recall=recall, f1=f1,
                predicted_count=count, true_positives=tp)


def score_output(output, truth):
    if 'blocks' not in output:
        result = {}
        if 'pattern_sets' in output:
            result['pattern'] = _score_pattern_sets([set(items) for items in output['pattern_sets']], truth)
        elif 'patterns' in output:
            result['pattern'] = pattern_scores(output['patterns'], truth)
            result['pattern']['predicted_count'] = len(output['patterns'])
        if 'regions' in output:
            result['region'] = {'mean_jaccard': scores(output['regions'], truth)['mean_jaccard']}
        return result
    blocks = [b for b in output['blocks'] if all(b['spatial_sets'])]
    item_sets = [set(b['c_set']) for b in blocks]
    # Only GT patterns are needed for mean Jaccard; false positives are fully
    # counted above by symbolic cardinality, never dropped from precision.
    predicted = {}
    for pattern in truth:
        cells = set()
        for block, items in zip(blocks, item_sets):
            if set(pattern) <= items:
                cells.update(product(*block['spatial_sets']))
        predicted[pattern] = cells
    return dict(pattern=_score_pattern_sets(item_sets, truth),
                region={'mean_jaccard': scores(predicted, truth)['mean_jaccard']})
