from fractions import Fraction
from itertools import combinations, product

import pytest

from experiments.iccde.fiti_reference import mine


def key(row):
    return frozenset((e['item'], e['offset']) for e in row['items'])


def test_paper_figure_one_and_example_two_two():
    # Printed p.45, Fig.1: five transactions at 1,4,6,9,10 (a=1,...,j=10).
    data = [[1, 2, 5, 7, 10], [], [], [3, 6, 10], [], [1, 5, 4, 8],
            [], [], [1, 3, 5, 8], [2, 3, 6]]
    rows = {key(row): row for row in mine(data, 4, '2/5')}
    union = rows[frozenset({(1, 0), (5, 0), (3, 3)})]
    antecedent = rows[frozenset({(1, 0), (5, 0)})]
    assert union['support'] == '2/5'
    assert union['support_denominator'] == 5
    assert Fraction(union['support_count'], antecedent['support_count']) == Fraction(2, 3)


def test_end_anchors_are_not_discarded_and_gaps_not_compacted():
    rows = {key(row): row for row in mine([[1], [], [2]], 3, '1/2')}
    assert rows[frozenset({(2, 0)})]['support_denominator'] == 2
    assert frozenset({(1, 0), (2, 2)}) in rows
    assert frozenset({(1, 0), (2, 1)}) not in rows
    assert all(any(offset == 0 for _, offset in k) for k in rows)


def test_threshold_comparison_is_exact():
    data = [[1], [2], [2]]
    assert frozenset({(1, 0)}) in {key(r) for r in mine(data, 1, '1/3')}
    assert frozenset({(1, 0)}) not in {key(r) for r in mine(data, 1, '0.333333333333333334')}


def brute(data, width, minimum):
    tags = [(x, d) for x in sorted(set().union(*map(set, data))) for d in range(width)]
    anchors = [t for t, b in enumerate(data) if b]
    result = set()
    for size in range(1, len(tags) + 1):
        for pattern in combinations(tags, size):
            if not any(d == 0 for _, d in pattern):
                continue
            support = sum(all(t+d < len(data) and x in data[t+d] for x, d in pattern)
                          for t in anchors)
            if anchors and Fraction(support, len(anchors)) >= Fraction(minimum):
                result.add(frozenset(pattern))
    return result


def test_all_two_item_sequences_of_length_three():
    for data in product([[], [1], [2], [1, 2]], repeat=3):
        for width, minimum in product([1, 2], ['1/3', '1/2', '1']):
            assert {key(r) for r in mine(data, width, minimum)} == brute(data, width, minimum)


@pytest.mark.parametrize('width,minimum', [(0, '1/2'), (1, '0'), (1, '1.1')])
def test_invalid_parameters(width, minimum):
    with pytest.raises(ValueError):
        mine([[1]], width, minimum)


def test_empty_input():
    assert mine([], 2, '1/2') == []
