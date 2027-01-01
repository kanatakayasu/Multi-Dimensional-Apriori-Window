"""All ablations must preserve the independent raw-window answer."""
from itertools import product
import random

import pytest

from apriori_window.python.lagged.common import RangeParameters
from apriori_window.python.lagged.range_prototype import mine
from apriori_window.python.lagged.reference import mine as reference

VARIANTS = ("full", "left-only", "parent-only", "no-interval", "start-scan", "no-interval-no-skip")


def test_all_variants_on_exhaustive_small_sequences():
    alphabet = ([], [1], [2], [1, 2])
    for length in range(4):
        for baskets in product(alphabet, repeat=length):
            for width, threshold, (lo, hi) in product(
                    (0, 1, 3), (1, 2, 3), ((0, 0), (0, 2), (1, 1), (1, 3), (2, 3))):
                params = RangeParameters(width, threshold, lo, hi)
                expected = reference(baskets, params)
                for variant in VARIANTS:
                    assert mine(baskets, params, variant=variant) == expected, (baskets, params, variant)


def test_all_variants_on_random_sequences():
    rng = random.Random(20261129)
    for _ in range(100):
        baskets = [[i for i in (-3, 0, 7, 9) if rng.random() < .45]
                   for _ in range(rng.randrange(1, 15))]
        lo = rng.randrange(4)
        params = RangeParameters(rng.randrange(8), rng.randrange(1, 5), lo,
                                 rng.randrange(lo, 7), rng.choice((None, 2, 3, 4)))
        expected = reference(baskets, params)
        for variant in VARIANTS:
            assert mine(baskets, params, variant=variant) == expected


@pytest.mark.parametrize("variant", ("parent-only", "no-interval", "no-interval-no-skip"))
def test_no_left_pruning_never_runs_ordinary_prepass(monkeypatch, variant):
    from apriori_window.python.lagged import range_prototype
    def forbidden(*args):
        pytest.fail("ordinary prepass must not run in this variant")
    monkeypatch.setattr(range_prototype, "dense_itemsets", forbidden)
    baskets = [[1], [1], [1], [2]]
    params = RangeParameters(3, 3, 1, 3)
    assert mine(baskets, params, variant=variant) == reference(baskets, params)


def test_unknown_variant_rejected():
    with pytest.raises(ValueError, match="variant"):
        mine([], RangeParameters(3, 1, 1, 2), variant="invalid")


def test_no_interval_no_skip_preserves_outside_window_witness_without_skipping(monkeypatch):
    from apriori_window.python.lagged import range_prototype

    def forbidden(*args):
        pytest.fail("neither ordinary prepass nor stride skipping may run")

    monkeypatch.setattr(range_prototype, "dense_itemsets", forbidden)
    monkeypatch.setattr(range_prototype, "_stride_ranges", forbidden)
    baskets = [[0], [0], [], [], [1], [], [0], [], [1]]
    params = RangeParameters(1, 2, 3, 4)
    expected = reference(baskets, params)
    assert any(r['left'] == [0] and r['right'] == [1] for r in expected)
    assert mine(baskets, params, variant="no-interval-no-skip") == expected
