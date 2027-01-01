"""Exact, small-input evaluation conventions for the thesis (integer bins).

Starts are nonnegative; unobserved cells are empty. Covered windows are not
clipped to the observed extent. Cell expansion is an oracle, not a large-data
benchmark implementation.
"""
from itertools import combinations, product


def window_bins(spans):
    """Convert closed-window spans W to bin counts B=W+1."""
    if not spans or any(type(w) is not int or w < 0 for w in spans) or spans[0] < 1:
        raise ValueError("time span must be >=1; spatial spans must be >=0")
    return tuple(w + 1 for w in spans)


def candidate_starts(covered_sources, span):
    """Intersect dense starts, never covered windows, preserving singletons."""
    sets = [{s for a, e in source for s in range(a, e - span + 1)}
            for source in covered_sources]
    return set.intersection(*sets) if sets else set()


def covered_cells(blocks, spans):
    """Convert {(pattern, spatial_origin): dense-start components} to regions."""
    window_bins(spans)
    regions = {}
    for (pattern, origin), components in blocks.items():
        if len(origin) != len(spans) - 1:
            raise ValueError("dimension mismatch")
        cells = regions.setdefault(pattern, set())
        for a, b in components:
            cells.update(product(range(a, b + spans[0] + 1),
                                 *(range(s, s + w + 1) for s, w in zip(origin, spans[1:]))))
    return {p: r for p, r in regions.items() if r}


def pattern_scores(predicted, truth):
    """Score native pattern outputs without requiring region annotations."""
    detected, expected = set(predicted), set(truth)
    tp = len(detected & expected)
    precision = tp / len(detected) if detected else float(not expected)
    recall = tp / len(expected) if expected else float(not detected)
    f1 = 2 * tp / (len(detected) + len(expected)) if detected or expected else 1.0
    return dict(precision=precision, recall=recall, f1=f1)


def scores(predicted, truth):
    """Map patterns to covered-cell sets. Missing mean Jaccard is None (NA)."""
    predicted = {p: set(r) for p, r in predicted.items() if r}
    truth = {p: set(r) for p, r in truth.items() if r}
    overlap = [len(predicted.get(p, set()) & r) / len(predicted.get(p, set()) | r)
               for p, r in truth.items()]
    return dict(**pattern_scores(predicted, truth),
                mean_jaccard=sum(overlap) / len(overlap) if overlap else None,
                gt_patterns=len(truth))


def select_best_reconstruction(trials, truth):
    """Select separate F1/Jaccard optima from a declared parameter grid.

    Each trial has parameters, and optionally patterns and/or regions.
    patterns must be native discoveries, never injected GT patterns. regions
    may be conditional on known patterns; omit patterns for those methods.
    One parameter setting applies to every pattern in a trial. Keep every
    score; exact ties select the first declared setting. Empty GT gives NA for
    region selection. This measures best agreement on this GT, not held-out
    generalization. Region values must be covered-cell sets, not dense starts.
    """
    truth = {p: r for p, r in truth.items() if r}
    best_pattern, best_region = None, None
    records = []
    for trial in trials:
        record = {'parameters': trial['parameters']}
        if 'patterns' in trial:
            record['pattern'] = pattern_scores(trial['patterns'], truth)
            if best_pattern is None or record['pattern']['f1'] > best_pattern['score']['f1']:
                best_pattern = dict(parameters=trial['parameters'], score=record['pattern'])
        if 'regions' in trial:
            record['region'] = {'mean_jaccard': scores(trial['regions'], truth)['mean_jaccard']}
            score = record['region']['mean_jaccard']
            if score is not None and (best_region is None or score > best_region['score']['mean_jaccard']):
                best_region = dict(parameters=trial['parameters'], score=record['region'])
        records.append(record)
    return dict(best_pattern=best_pattern, best_region=best_region, trials=records)


def block_reconstruction(blocks, dimensions):
    """Native tensor blocks -> patterns and covered coordinate cells, without GT.

    spatial_sets contains all coordinate axes (including time); c_set is the
    item axis. No cap or sampling is applied to items or coordinate products.
    """
    regions = {}
    for block in blocks:
        axes = block['spatial_sets']
        if len(axes) != dimensions:
            raise ValueError('block dimension mismatch')
        cells = set(product(*axes))
        if not cells:
            continue
        items = sorted(block['c_set'])
        for size in range(1, len(items) + 1):
            for pattern in combinations(items, size):
                regions.setdefault(pattern, set()).update(cells)
    return dict(patterns=set(regions), regions=regions)
