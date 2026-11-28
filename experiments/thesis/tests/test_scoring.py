"""Compare symbolic native block scoring with literal powerset expansion."""
from itertools import combinations, product
import random

import pytest

from experiments.thesis.scoring import score_output, union_power_sets_count


def explicit_output(blocks):
    regions = {}
    for block in blocks:
        cells = set(product(*block["spatial_sets"]))
        items = sorted(set(block["c_set"]))
        if not cells:
            continue
        for size in range(1, len(items) + 1):
            for pattern in combinations(items, size):
                regions.setdefault(pattern, set()).update(cells)
    return {"patterns": set(regions), "regions": regions}


def test_union_powerset_cardinality_matches_exhaustive_random_families():
    rng = random.Random(103)
    for _ in range(100):
        families = [set(i for i in range(7) if rng.random() < .55) for _ in range(rng.randrange(10))]
        expected = {pattern for items in families for size in range(1, len(items) + 1)
                    for pattern in combinations(sorted(items), size)}
        assert union_power_sets_count(families) == len(expected)


def test_union_powerset_exact_large_integer_and_subsumption():
    left, right = set(range(70)), set(range(35, 105))
    expected = 2 * (2**70 - 1) - (2**35 - 1)
    assert union_power_sets_count([left, right, left, set(), {1, 2}]) == expected
    assert union_power_sets_count([set(range(40))]) == 2**40 - 1


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
def test_compact_scoring_matches_independent_full_expansion(dimensions):
    rng = random.Random(203 + dimensions)
    for _ in range(25):
        blocks = [{"c_set": {i for i in range(6) if rng.random() < .6},
                   "spatial_sets": [{c for c in range(3) if rng.random() < .7}
                                    for _ in range(dimensions)]} for _ in range(5)]
        full = explicit_output(blocks)
        truth = {pattern: {tuple(rng.randrange(3) for _ in range(dimensions))}
                 for pattern in [(0,), (1, 2), (0, 1, 2), (9,)]}
        expected = score_output(full, truth)
        actual = score_output({"blocks": blocks}, truth)
        for key in ["precision", "recall", "f1", "predicted_count"]:
            assert actual["pattern"][key] == expected["pattern"][key]
        assert actual["pattern"]["true_positives"] == len(full["patterns"] & set(truth))
        assert actual["region"] == expected["region"]


def test_compact_false_positives_are_counted_and_block_coordinates_are_unioned():
    blocks = [
        {"c_set": {1, 2}, "spatial_sets": [{0, 1}, {4}]},
        {"c_set": {2, 3}, "spatial_sets": [{1, 2}, {4}]},
        {"c_set": {99}, "spatial_sets": [set(), {4}]},
    ]
    truth = {(2,): {(0, 4), (1, 4), (2, 4)}, (8,): {(5, 5)}}
    actual = score_output({"blocks": blocks}, truth)
    assert actual["pattern"] == {"precision": 1 / 5, "recall": 1 / 2,
                                  "f1": 2 / 7, "predicted_count": 5, "true_positives": 1}
    assert actual["region"]["mean_jaccard"] == .5


@pytest.mark.parametrize("blocks", [[], [{"c_set": {1}, "spatial_sets": [{0}]}]])
def test_compact_empty_truth_uses_same_convention_as_explicit_output(blocks):
    compact = score_output({"blocks": blocks}, {})
    expanded = score_output(explicit_output(blocks), {})
    for key in ["precision", "recall", "f1", "predicted_count"]:
        assert compact["pattern"][key] == expanded["pattern"][key]
    assert compact["region"] == expanded["region"] == {"mean_jaccard": None}


def test_pattern_only_and_conditional_region_only_scores_stay_separate():
    truth = {(1,): {(0,), (1,)}}
    assert score_output({"patterns": {(1,), (2,)}}, truth) == {
        "pattern": {"precision": .5, "recall": 1., "f1": 2 / 3, "predicted_count": 2}}
    assert score_output({"regions": {(1,): {(1,), (2,)}}}, truth) == {
        "region": {"mean_jaccard": 1 / 3}}


@pytest.mark.parametrize('families', [[], [()], [(1, 2), (2, 3), (1, 2)], [tuple(range(7))]])
@pytest.mark.parametrize('truth_patterns', [[], [(1,), (1, 2), (2, 3), (99,)]])
def test_pattern_sets_score_matches_explicit_union_without_region(families, truth_patterns):
    predictions = {pattern for items in families for size in range(1, len(items) + 1)
                   for pattern in combinations(sorted(items), size)}
    truth = {pattern: set() for pattern in truth_patterns}
    symbolic = score_output({'pattern_sets': families}, truth)
    literal = score_output({'patterns': predictions}, truth)
    for key in ('precision', 'recall', 'f1', 'predicted_count'):
        assert symbolic['pattern'][key] == literal['pattern'][key]
    assert symbolic['pattern']['true_positives'] == len(predictions & set(truth))
    assert 'region' not in symbolic
