"""Validate declared reconstruction choices, not undocumented author behavior."""
from fractions import Fraction
from itertools import product

import numpy as np
import pytest

from experiments.iccde.local_paper_methods import (
    forward_windows, frequent_status_itemsets, glsp_procedure_evidence,
    select_procedure, ssp_procedure_evidence,
)
from experiments.iccde.local_references import select, ssp_frontiers


def test_forward_extension_failure_eof_and_short_tail():
    assert forward_windows([1, 1, 0, 0, 0, 0, 1, 1], 2, "3/4") == [(0, 1), (6, 7)]
    assert forward_windows([1, 1, 0, 0, 1], 2, "1/2") == [(0, 4)]
    assert forward_windows([1], 2, "1/2") == []
    # Forward scanning does not backfill an earlier failed block.
    assert forward_windows([0, 0, 1, 1], 2, "1/2") == [(2, 3)]


def test_published_table5_count_support_and_confidence():
    data = [[1], [2], [1], [2], [1]]
    for mode in ("nonoverlap", "head", "tail"):
        rows = ssp_procedure_evidence(data, 5, "2/5", count_mode=mode)
        a_to_b = next(r for r in rows if r["left"] == [1] and r["right"] == [2])
        assert a_to_b["windows"] == [
            dict(start=0, end=4, count=2, antecedent_count=3, consequent_count=2,
                 denominator=5, support="2/5", confidence="2/3")]
        assert ((1,), (2,)) in select_procedure(rows, "2/5", "2/3")
        assert ((1,), (2,)) not in select_procedure(rows, "2/5", "3/4")


def test_shared_consequent_interpretations_remain_separate():
    data = [[1], [1], [2]]
    selected = {}
    for mode in ("nonoverlap", "head", "tail"):
        evidence = ssp_procedure_evidence(data, 3, "1/4", count_mode=mode)
        selected[mode] = select_procedure(evidence, "1/4", "3/4")
    assert ((1,), (2,)) in selected["head"]
    assert ((1,), (2,)) not in selected["nonoverlap"] | selected["tail"]


def test_itemset_join_uses_union_and_parent_window_intersection():
    data = [[1, 2], [1, 2], [], [], [1], [1]]
    windows, _ = frequent_status_itemsets(data, 2, "3/4")
    assert windows[(1, 2)] == [(0, 1)]
    assert windows[(1,)] == [(0, 1), (4, 5)]
    assert windows[(2,)] == [(0, 1)]


def test_ssp_procedure_outputs_satisfy_full_aligned_definition():
    rng = np.random.default_rng(8230706)
    for _ in range(5):
        data = [list(np.flatnonzero(rng.random(3) < .55) + 1) for _ in range(8)]
        for mode, minwin, support in product(
                ["nonoverlap", "head", "tail"], [2, 3], ["1/4", "1/2"]):
            rows = ssp_procedure_evidence(data, minwin, support, count_mode=mode)
            direct = ssp_frontiers(data, minwin, mode)
            for confidence in ["1/3", "2/3", "1"]:
                assert select_procedure(rows, support, confidence) <= select(direct, support, confidence)
            for row in rows:
                assert not set(row["left"]) & set(row["right"])


def test_glsp_backward_extension_and_counting_difference():
    data = [[1], [1], [2]]
    pairs = glsp_procedure_evidence(data, 2, count_mode="pairs-strict")
    tails = glsp_procedure_evidence(data, 2, count_mode="tail-strict")
    pair = next(r for r in pairs if r["left"] == [1] and r["right"] == [2])["windows"][0]
    assert (pair["start"], pair["end"], pair["candidate_start"]) == (0, 2, 2)
    assert (pair["count"], pair["support"], pair["confidence"]) == (2, "2/3", "1")
    assert ((1,), (2,)) in select_procedure(pairs, "1/2", "3/4")
    assert ((1,), (2,)) not in select_procedure(tails, "1/2", "3/4")


def test_glsp_candidate_periods_are_not_all_intervals():
    rows = glsp_procedure_evidence([[1], [2], [], [], [2]], 1, count_mode="pairs-strict")
    windows = next(r for r in rows if r["left"] == [1] and r["right"] == [2])["windows"]
    assert [(w["start"], w["end"]) for w in windows] == [(0, 1), (0, 4)]
    # A whole basket is one symbol; it is not expanded into its subsets.
    rows = glsp_procedure_evidence([[1, 3], [], [2]], 2, count_mode="pairs-strict")
    assert select_procedure(rows, "1/3", "1") == {((1, 3), (2,))}


def test_glsp_evidence_matches_independent_explicit_pairs():
    rng = np.random.default_rng(2003)
    for _ in range(8):
        data = [tuple(np.flatnonzero(rng.random(3) < .4) + 1) for _ in range(7)]
        alphabet = set(data) - {()}
        for mode in ["pairs-strict", "tail-strict"]:
            got = glsp_procedure_evidence(data, 3, count_mode=mode)
            actual = {(tuple(r["left"]), tuple(r["right"]), w["candidate_start"], w["end"]): w
                      for r in got for w in r["windows"]}
            expected = {}
            for x, y in product(alphabet, repeat=2):
                for sp, end in product(range(7), repeat=2):
                    if sp > end or data[sp] != y or data[end] != y:
                        continue
                    start = max(0, sp-3)
                    matches = [(a, b) for a, b in product(range(start, end+1), repeat=2)
                               if data[a] == x and data[b] == y and b >= sp and 1 <= b-a <= 3]
                    count = len(matches) if mode == "pairs-strict" else len({b for a, b in matches})
                    if not count:
                        continue
                    a = sum(data[t] == x for t in range(start, end+1))
                    b = sum(data[t] == y for t in range(sp, end+1))
                    expected[(x, y, sp, end)] = (start, count, a,
                        min(Fraction(b, end-sp+1), Fraction(count, end-start+1)))
            assert actual.keys() == expected.keys()
            for key, (start, count, a, support) in expected.items():
                row = actual[key]
                assert (row["start"], row["count"], row["antecedent_count"]) == (start, count, a)
                assert Fraction(row["threshold_support"]) == support
                assert Fraction(row["confidence"]) == Fraction(count, a)


def test_empty_inputs_zero_lag_and_invalid_parameters():
    assert ssp_procedure_evidence([], 2, "1/2", count_mode="head") == []
    assert glsp_procedure_evidence([[1], [2]], 0, count_mode="pairs-strict") == []
    with pytest.raises(ValueError):
        ssp_procedure_evidence([[1]], 0, "1/2", count_mode="head")
    with pytest.raises(ValueError):
        glsp_procedure_evidence([[1]], 1, count_mode="tail-inclusive")
