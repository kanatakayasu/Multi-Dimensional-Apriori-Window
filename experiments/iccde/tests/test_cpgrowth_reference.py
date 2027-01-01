"""Definition checks, not experiment results or validation of the original miner."""

from itertools import combinations, product

import pytest

from experiments.iccde.cpgrowth_reference import mine, periodic_components


def key(row):
    return frozenset((e['item'], e['offset']) for e in row['items'])


def test_published_bc_example():
    # CP-growth definitions 6--11: TS(bc)={2,4,5,8,10,16}, per=2, minPS=2.
    assert periodic_components([2, 4, 5, 8, 10, 16], 2, 2) == [
        dict(start=2, end=5, support=3), dict(start=8, end=10, support=2)]


def test_recurring_superset_can_have_nonrecurring_subset():
    # Item 1 connects the two periods of {1,2}. Pruning it on Rec=1 would be wrong.
    data = [[1, 2], [1, 2], [1], [1], [1, 2], [1, 2]]
    rows = {key(row): row for row in mine(data, 1, 1, 2, 2)}
    assert frozenset({(1, 0)}) not in rows
    pair = rows[frozenset({(1, 0), (2, 0)})]
    assert pair['support'] == 4
    assert pair['periodic_intervals'] == [
        dict(start=0, end=1, support=2), dict(start=4, end=5, support=2)]


def test_fixed_offsets_empty_timestamps_and_duplicate_items():
    rows = {key(row): row for row in mine([[1, 1], [], [2], [1], [], [2]], 3, 3, 2, 1)}
    row = rows[frozenset({(1, 0), (2, 2)})]
    assert row['support'] == 2
    assert row['periodic_intervals'] == [dict(start=0, end=3, support=2)]
    assert frozenset({(1, 0), (2, 1)}) not in rows


def brute_patterns(data, width, per, min_ps, min_rec):
    """Power-set / raw-basket oracle; interval boundaries use adjacent-gap cuts."""
    tags = [(item, offset) for item in sorted(set().union(*map(set, data)))
            for offset in range(width)]
    accepted = set()
    for size in range(1, len(tags) + 1):
        for tags_subset in combinations(tags, size):
            hits = [t for t in range(len(data))
                    if all(t + d < len(data) and x in data[t + d] for x, d in tags_subset)]
            cuts = [0] + [i for i in range(1, len(hits)) if hits[i] - hits[i-1] > per] + [len(hits)]
            rec = sum(cuts[i+1] - cuts[i] >= min_ps for i in range(len(cuts)-1))
            if rec >= min_rec:
                accepted.add(frozenset(tags_subset))
    return accepted


def test_all_two_item_sequences_of_length_three():
    alphabet = [[], [1], [2], [1, 2]]
    for data in product(alphabet, repeat=3):
        for width, per, min_ps, min_rec in product([1, 2], [1, 2], [1, 2], [1, 2]):
            assert {key(r) for r in mine(data, width, per, min_ps, min_rec)} == brute_patterns(
                data, width, per, min_ps, min_rec)


@pytest.mark.parametrize('params', [(0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 0, 1), (1, 1, 1, 0)])
def test_invalid_parameters(params):
    with pytest.raises(ValueError):
        mine([[1]], *params)


def test_empty_input():
    assert mine([], 3, 2, 2, 2) == []
