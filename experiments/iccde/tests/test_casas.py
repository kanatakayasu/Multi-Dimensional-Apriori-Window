"""CASAS timestamp and binary-presence contracts, independent of mining."""
import numpy as np
import pytest

from experiments.iccde.casas import prepare_house, settings


def test_preparation_sorts_and_preserves_empty_minutes_and_split(tmp_path):
    source = tmp_path / 'example.csv'
    source.write_text('2020-01-01,00:00:01.123,A,ON\n'
                      '2020-01-01,00:02:00,B,ON\n'
                      '2020-01-01,00:00:59,A,ON\n'
                      '2020-01-01,00:01:00,A,OFF\n')
    meta = prepare_house(source, tmp_path / 'prepared', pilot_minutes=2)
    assert np.load(tmp_path / 'prepared/all.npy').tolist() == [1, 0, 2]
    assert (tmp_path / 'prepared/pilot.txt').read_text() == '1\n\n'
    assert (tmp_path / 'prepared/evaluation.txt').read_text() == '2\n'
    assert meta['segments']['evaluation']['origin'] == '2020-01-01T00:02:00'
    assert meta['on_events'] == 3 and meta['out_of_order_rows'] == 1


def test_invalid_timestamp_is_not_silently_discarded(tmp_path):
    source = tmp_path / 'bad.csv'
    source.write_text('not-a-date,00:00:00,A,ON\n')
    with pytest.raises(ValueError):
        prepare_house(source, tmp_path / 'prepared', pilot_minutes=1)


def test_sensitivity_deduplicates_base_condition():
    cfg = dict(base=dict(window_span=359, threshold=12, min_lag=1, max_lag=30),
               sensitivity=dict(window_span=[119, 359, 719], threshold=[6, 12, 24],
                                lag=[[1, 5], [1, 15], [1, 30], [0, 30]]))
    assert len(settings(cfg)) == 8


def test_analysis_curves_match_direct_windows_at_boundaries():
    from experiments.iccde.casas_report import directed_curve, literal_support, ordinary_curve
    # Three antecedents can share one consequent; the last window is partial.
    left = np.array([1, 1, 1, 0, 0, 1], dtype=bool)
    right = np.array([0, 0, 0, 1, 0, 1], dtype=bool)
    for width in [0, 1, 3, 9]:
        for lower, upper in [(0, 0), (0, 3), (1, 3), (2, 6)]:
            actual = directed_curve(left, right, width, lower, upper)
            expected = [literal_support(left, right, s, width, lower, upper) for s in range(len(left))]
            assert actual.tolist() == expected
        assert ordinary_curve(left, width).tolist() == [int(sum(left[s:s+width+1])) for s in range(len(left))]
    assert directed_curve(left, right, 3, 1, 3)[0] == 3


def test_analysis_keeps_separate_start_components():
    from experiments.iccde.casas_report import components
    assert components(np.array([0, 2, 2, 1, 2, 0]), 2) == [[1, 2], [4, 4]]
    assert components(np.array([], dtype=int), 2) == []


def test_antecedent_window_allows_outside_and_long_lag_witnesses():
    from experiments.iccde.casas_report import directed_curve, literal_support, peak_witnesses
    left = np.array([1, 1, 0, 0, 0], dtype=bool)
    right = np.array([0, 0, 0, 0, 1], dtype=bool)
    assert directed_curve(left, right, 1, 3, 4).tolist() == [2, 1, 0, 0, 0]
    assert literal_support(left, right, 0, 1, 3, 4) == 2
    assert peak_witnesses(left, right, 0, 1, 3, 4) == [[0, 4], [1, 4]]
    # Zero-width windows can also count antecedents with a positive lag.
    assert directed_curve(left, right, 0, 3, 4).tolist() == [1, 1, 0, 0, 0]


def test_random_current_support_curves_match_independent_literal_counting():
    from experiments.iccde.casas_report import directed_curve, literal_support
    rng = np.random.default_rng(20261203)
    for length in (1, 3, 12):
        for _ in range(12):
            left, right = rng.random((2, length)) < .35
            for width in (0, 2, 20):
                for lower, upper in ((0, 0), (1, 3), (3, 7), (15, 30)):
                    assert directed_curve(left, right, width, lower, upper).tolist() == [
                        literal_support(left, right, s, width, lower, upper) for s in range(length)]


def test_ex4_prespecified_settings_include_lag_beyond_window_without_length_cap():
    import json
    from experiments.iccde.common import ROOT
    cfg = json.loads((ROOT / 'experiments/configs/iccde2027_ex4_v2.json').read_text())
    assert cfg['support_semantics'] == 'antecedent-window-v2'
    assert len(settings(cfg)) == 9
    assert any(p['min_lag'] > p['window_span'] for p in settings(cfg))
    assert cfg['houses'] == ['hh113', 'mv001']
    assert cfg['repetitions'] == 5
