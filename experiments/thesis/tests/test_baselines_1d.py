"""Published examples and scientifically significant 1D baseline boundaries."""

import pytest

from experiments.thesis.baselines_1d import mine_intervals, run


def sequence(occurrences, end=None, pattern=(1,)):
    end = max(occurrences) if end is None else end
    return [((time,), pattern if time in occurrences else ()) for time in range(end + 1)]


LPFIM = {"min_support_rate": 0.5, "max_gap": 3, "min_duration": 1}
LPPM = {"max_period": 3, "max_spill": 2, "min_duration": 1}
RPM = {"max_period": 2, "min_occurrences": 3, "min_recurrence": 1}


def test_lpfim_closed_interval_support_includes_empty_transactions():
    events = sequence({0, 2, 4}, end=20)
    assert mine_intervals("LPFIM", events, dict(LPFIM, min_support_rate=0.6)) == {
        (1,): [(0, 4)]
    }
    assert mine_intervals("LPFIM", events, dict(LPFIM, min_support_rate=0.61)) == {}


def test_lpfim_equal_gap_splits_and_equal_duration_passes():
    assert mine_intervals("LPFIM", sequence({0, 2, 5, 7}), dict(LPFIM, min_duration=2)) == {
        (1,): [(0, 2), (5, 7)]
    }


def test_lpfim_denominator_counts_records_not_elapsed_time():
    sparse = [((0,), (1,)), ((3,), ()), ((10,), (1,))]
    assert mine_intervals("LPFIM", sparse, dict(LPFIM, max_gap=11, min_support_rate=0.6)) == {
        (1,): [(0, 10)]
    }


def test_lpfim_nonaccepted_subset_does_not_prune_accepted_superset():
    # Item 1 bridges two regions and has support 7/11 < .7. The joint pattern
    # splits into two fully supported regions, so its rejection is unsound.
    events = [((t,), (1, 2) if t in {0, 1, 2, 8, 9, 10} else (1,) if t == 5 else ())
              for t in range(11)]
    result = mine_intervals("LPFIM", events, dict(LPFIM, max_gap=4, min_support_rate=0.7))
    assert (1,) not in result
    assert result[(1, 2)] == [(0, 2), (8, 10)]


def test_lppm_published_table_4_complete_pattern_and_interval_output():
    # Fournier-Viger et al., Table 1; June day values are actual timestamps.
    rows = [(6, "abce"), (7, "abcd"), (9, "abe"), (10, "ce"), (12, "bde"),
            (15, "bce"), (18, "bcde"), (22, "ac"), (23, "abd"), (25, "b")]
    events = [((time,), tuple(ord(item) - ord("a") + 1 for item in basket))
              for time, basket in rows]
    assert mine_intervals("LPPM", events, dict(LPPM, min_duration=7)) == {
        (2,): [(6, 25)], (2, 5): [(6, 18)], (3,): [(6, 18)], (5,): [(6, 18)]
    }


def test_lppm_short_gaps_replenish_spillover_credit():
    # Gaps 1, 1, 5, 1, 5. Both long gaps are tolerated because the intervening
    # short gap reduces spillover; summing only positive surplus would split.
    assert mine_intervals("LPPM", sequence({0, 1, 2, 7, 8, 13}), LPPM) == {
        (1,): [(0, 13)]
    }


def test_lppm_initial_spill_is_maximum_not_zero():
    # The first period of length 3 leaves spill at 2; length 4 then exceeds it.
    assert mine_intervals("LPPM", sequence({0, 3, 7}), LPPM) == {(1,): [(0, 3)]}


def test_lppm_eof_extension_and_late_terminal_gap():
    assert mine_intervals("LPPM", sequence({0, 1}, end=4), LPPM) == {(1,): [(0, 4)]}
    assert mine_intervals("LPPM", sequence({0, 1}, end=20), LPPM) == {(1,): [(0, 1)]}
    assert mine_intervals("LPPM", sequence({0}, end=2), LPPM) == {}


def test_rpm_published_table_2_including_nonmonotone_recurrence():
    # Kiran et al., EDBT 2015 Table 1; Table 2 uses per=2, minPS=3, minRec=2.
    rows = [(1, "abg"), (2, "acd"), (3, "abef"), (4, "abcd"), (5, "cdefg"),
            (6, "efg"), (7, "abcg"), (9, "cd"), (10, "cdef"),
            (11, "abef"), (12, "abcdefg"), (14, "abg")]
    events = [((time,), tuple(ord(item) - ord("a") + 1 for item in basket))
              for time, basket in rows]
    result = mine_intervals("RPM", events, dict(RPM, min_recurrence=2))
    assert result == {
        (1,): [(1, 4), (11, 14)], (2,): [(1, 4), (11, 14)],
        (4,): [(2, 5), (9, 12)], (5,): [(3, 6), (10, 12)],
        (6,): [(3, 6), (10, 12)], (1, 2): [(1, 4), (11, 14)],
        (3, 4): [(2, 5), (9, 12)], (5, 6): [(3, 6), (10, 12)],
    }
    assert (3,) not in result and (3, 4) in result


def test_rpm_counts_occurrences_not_gaps_and_requires_recurrence():
    events = sequence({1, 3, 5, 10, 12, 14}, end=30)
    assert mine_intervals("RPM", events, dict(RPM, min_recurrence=2)) == {
        (1,): [(1, 5), (10, 14)]
    }
    assert mine_intervals("RPM", events, dict(RPM, min_recurrence=3)) == {}


@pytest.mark.parametrize("method,params", [("LPFIM", LPFIM), ("LPPM", LPPM), ("RPM", RPM)])
def test_all_methods_uncapped_and_native_region_conversion(method, params):
    pattern = tuple(range(1, 8))
    output = run(method, sequence({0, 1, 2}, pattern=pattern), params)
    assert pattern in output["patterns"]
    assert len(output["patterns"]) == 2 ** len(pattern) - 1
    assert output["regions"][pattern] == {(0,), (1,), (2,)}
    assert output["patterns"] == set(output["regions"])


@pytest.mark.parametrize("method,params", [("LPFIM", LPFIM), ("LPPM", LPPM), ("RPM", RPM)])
def test_duplicate_items_do_not_create_occurrences(method, params):
    repeated = sequence({0, 1, 2}, pattern=(1, 1, 1))
    assert run(method, repeated, params) == run(method, sequence({0, 1, 2}), params)


@pytest.mark.parametrize("method,params", [("LPFIM", LPFIM), ("LPPM", LPPM), ("RPM", RPM)])
def test_same_timestamp_separate_baskets_are_rejected_not_unioned(method, params):
    with pytest.raises(ValueError, match="one basket per timestamp"):
        run(method, [((0,), (1,)), ((0,), (2,))], params)


@pytest.mark.parametrize("method,params", [("LPFIM", LPFIM), ("LPPM", LPPM), ("RPM", RPM)])
def test_empty_input_and_actual_timestamp_order(method, params):
    assert run(method, [], params) == {"patterns": set(), "regions": {}}
    events = sequence({0, 1, 2})
    shifted = [((coords[0] + 100,), basket) for coords, basket in reversed(events)]
    assert mine_intervals(method, shifted, params) == {(1,): [(100, 102)]}


@pytest.mark.parametrize("extra", ["max_pattern_length", "ground_truth", "aw_threshold"])
def test_unknown_parameters_cannot_silently_cap_or_use_ground_truth(extra):
    with pytest.raises(ValueError, match="unexpected"):
        run("RPM", [], dict(RPM, **{extra: 4}))


@pytest.mark.parametrize("rate", [0, -0.1, 1.01, float("inf"), float("nan"), True])
def test_lpfim_requires_fractional_support_rate(rate):
    with pytest.raises(ValueError, match="min_support_rate"):
        run("LPFIM", [], dict(LPFIM, min_support_rate=rate))


@pytest.mark.parametrize("coords", [(), (1, 2), (-1,), (1.0,), (True,)])
def test_invalid_coordinates(coords):
    with pytest.raises(ValueError, match="coordinates"):
        run("RPM", [(coords, (1,))], RPM)
