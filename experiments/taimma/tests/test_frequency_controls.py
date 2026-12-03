"""The current paper omits shuffling; historical suites still audit it."""
import pytest

from experiments.taimma.runner import frequency_controls, key


def test_suite_without_shuffled_control_is_supported():
    inputs = {key(dict(T=10, N=2, profile='localized', seed=1)): {}}
    assert frequency_controls(inputs, 10, 2, [1]) == []


def test_shuffled_control_still_requires_equal_marginals():
    original = dict(item_counts=[2, 3], basket_size_histogram={'0': 5, '1': 5})
    inputs = {key(dict(T=10, N=2, profile=p, seed=1)): original.copy()
              for p in ('localized', 'shuffled')}
    assert frequency_controls(inputs, 10, 2, [1]) == [
        dict(seed=1, exact_item_counts_and_basket_sizes=True)]
    inputs[key(dict(T=10, N=2, profile='shuffled', seed=1))]['item_counts'] = [1, 4]
    with pytest.raises(RuntimeError, match='did not preserve marginals'):
        frequency_controls(inputs, 10, 2, [1])
