"""Scientific input/output invariants for multidimensional comparisons."""
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from experiments.run import denseblock_wrappers as wrappers
from experiments.thesis import baselines_md as md


def test_tensor_preserves_duplicate_transactions_but_not_duplicate_items(tmp_path):
    events = [((0, 0), (1, 1, 2)), ((0, 0), (1,)), ((0, 0), (2,))]
    entries = wrappers._iter_entries(events)
    tensor = tmp_path / 'tensor.csv'
    wrappers._write_tensor_csv(entries, tensor)
    assert tensor.read_text().splitlines() == ['0,0,1,2', '0,0,2,2']


def test_native_predictions_are_all_subsets_and_ignore_ground_truth(monkeypatch):
    block = {'c_set': {1, 2, 3}, 'spatial_sets': [{0, 2}, {4, 5}]}
    monkeypatch.setattr(wrappers, 'collect_mzoom_blocks_official', lambda *a, **k: [block])
    output = md.run('MZoom', [((0, 0), (1,))], {}, known_patterns=[(99,)])
    assert output['patterns'] == {(1,), (2,), (3,), (1, 2), (1, 3), (2, 3), (1, 2, 3)}
    assert output['regions'][(1, 2, 3)] == {(0, 4), (0, 5), (2, 4), (2, 5)}
    assert (99,) not in output['patterns']


def test_compact_native_output_keeps_all_forty_items(monkeypatch):
    block = {'c_set': set(range(40)), 'spatial_sets': [{0}, {0}]}
    monkeypatch.setattr(wrappers, 'collect_mzoom_blocks_official', lambda *a, **k: [block])
    output = md.run('MZoom', [((0, 0), (1,))], {'_compact_output': True})
    assert output == {'blocks': [block]}


def test_stdbscan_uses_independent_temporal_and_spatial_thresholds():
    events = [((0, 0), (1,)), ((1, 0), (1,)), ((5, 0), (1,)), ((0, 3), (1,))]
    output = md.run('ST-DBSCAN', events, {'eps_time': 1, 'eps_space': 1, 'min_pts': 2}, [(1,)])
    assert 'patterns' not in output
    assert output['regions'] == {(1,): {(0, 0), (1, 0)}}


def test_stdbscan_duplicate_occurrences_count_as_distinct_points():
    events = [((0, 0), (1,)), ((0, 0), (1,))]
    output = md.run('ST-DBSCAN', events, {'eps_time': 0, 'eps_space': 0, 'min_pts': 2}, [(1,)])
    assert output['regions'][(1,)] == {(0, 0)}
    assert md.run('ST-DBSCAN', events[:1], {'min_pts': 2}, [(1,)])['regions'][(1,)] == set()


def test_conditional_baseline_does_not_merge_separate_baskets():
    events = [((0, 0), (1,)), ((0, 0), (2,))]
    output = md.run('ST-DBSCAN', events, {'min_pts': 1}, [(1, 2)])
    assert output['regions'][(1, 2)] == set()


def test_rook_and_queen_are_true_lattice_neighbors():
    cells, queen = md._grid_neighbors((3, 3), 'queen')
    _, rook = md._grid_neighbors((3, 3), 'rook')
    center = cells.index((1, 1))
    diagonal = cells.index((0, 0))
    assert len(queen[center]) == 8 and diagonal in queen[center]
    assert len(rook[center]) == 4 and diagonal not in rook[center]


def test_lisa_includes_zero_cells_and_preserves_count_and_time_domain(monkeypatch):
    import esda
    captured = {}

    def moran(values, weights, **kwargs):
        captured.update(values=values, weights=weights, **kwargs)
        return SimpleNamespace(q=np.array([1, 2, 2, 2]), p_sim=np.array([.01, .2, .2, .2]))

    monkeypatch.setattr(esda, 'Moran_Local', moran)
    events = [((1, 0, 0), (1,)), ((1, 0, 0), (1,)), ((2, 1, 1), (2,))]
    output = md.run('LISA', events, {'spatial_shape': (2, 2), 'weight': 'rook', 'seed': 7}, [(1,)])
    assert captured['values'].tolist() == [2, 0, 0, 0]
    assert captured['seed'] == 7 and captured['permutations'] == 999
    assert output == {'regions': {(1,): {(0, 0, 0), (1, 0, 0), (2, 0, 0)}}}


def test_lisa_real_small_grid_is_reproducible():
    events = [((0, x, y), (1,)) for x, y in [(0, 0), (0, 1), (1, 0), (1, 1)]]
    params = {'spatial_shape': (4, 4), 'permutations': 19, 'seed': 123}
    first = md.run('LISA', events, params, [(1,)])
    assert first == md.run('LISA', events, params, [(1,)])
    assert 'patterns' not in first


def test_lisa_runtime_errors_propagate(monkeypatch):
    import esda

    def broken(*a, **k):
        raise RuntimeError('failure must not become zero recall')

    monkeypatch.setattr(esda, 'Moran_Local', broken)
    with pytest.raises(RuntimeError, match='failure must not become zero recall'):
        md.run('LISA', [((0, 0), (1,)), ((0, 1), (2,))], {}, [(1,)])


def test_colocation_participation_counts_duplicate_instances():
    # Only one of four feature-1 instances participates: PI=1/4, not 1/2.
    events = [((0, 0), (1, 2))] + [((i, 10), (1,)) for i in range(3)]
    assert (1, 2) not in md.run('Colocation', events, {'radius': 0, 'min_pi': .3})['patterns']
    assert (1, 2) in md.run('Colocation', events, {'radius': 0, 'min_pi': .25})['patterns']


def test_colocation_requires_clique_not_transitive_connectedness():
    events = [((0, 0), (1,)), ((0, 1), (2,)), ((0, 2), (3,))]
    patterns = md.run('Colocation', events, {'radius': 1, 'min_pi': .5})['patterns']
    assert (1, 2) in patterns and (2, 3) in patterns
    assert (1, 3) not in patterns and (1, 2, 3) not in patterns


def test_colocation_enumerates_arbitrary_length_patterns():
    patterns = md.run('Colocation', [((0, 0), tuple(range(6)))], {'radius': 0, 'min_pi': 1})['patterns']
    assert len(patterns) == 2**6 - 1
    assert tuple(range(6)) in patterns


def test_colocation_common_location_witness_matches_full_expansion():
    from itertools import combinations
    from experiments.thesis.scoring import score_output

    # Half of every feature's instances occur at the shared location. Each
    # other instance is isolated, so the full feature set has PI exactly 1/2.
    events = [((0, 0), (1, 2, 3, 4))] + [((0, 10 * item), (item,)) for item in range(1, 5)]
    params = {'radius': 0, 'min_pi': .5}
    expanded = md.run('Colocation', events, params)
    compact = md.run('Colocation', events, params | {'_compact_output': True})
    assert compact == {'pattern_sets': [(1, 2, 3, 4)]}
    symbolic_expansion = {pattern for items in compact['pattern_sets']
                          for size in range(1, len(items) + 1)
                          for pattern in combinations(items, size)}
    assert expanded['patterns'] == symbolic_expansion
    truth = {(1,): set(), (1, 2, 3): set(), (999,): set()}
    literal_score, compact_score = score_output(expanded, truth), score_output(compact, truth)
    for key in ('precision', 'recall', 'f1', 'predicted_count'):
        assert compact_score['pattern'][key] == literal_score['pattern'][key]
    assert 'region' not in compact_score


def test_colocation_witness_preserves_duplicate_instance_denominators():
    # Spatial locations alone would give feature 1 a misleading ratio of 1/2.
    events = [((0, 0), (1, 2))] + [((i, 10), (1,)) for i in range(3)]
    params = {'radius': 0, 'min_pi': .3, '_compact_output': True}
    result = md.run('Colocation', events, params)
    assert 'pattern_sets' not in result
    assert result['patterns'] == {(1,), (2,)}
    assert md.run('Colocation', events, params | {'min_pi': .25}) == {'pattern_sets': [(1, 2)]}


def test_colocation_witness_failure_falls_back_to_exact_spatial_cliques():
    events = [((0, 0), (1,)), ((0, 1), (2,)), ((0, 2), (3,))]
    params = {'radius': 2, 'min_pi': 1}
    compact_request = md.run('Colocation', events, params | {'_compact_output': True})
    assert 'pattern_sets' not in compact_request
    assert compact_request == md.run('Colocation', events, params)
    assert (1, 2, 3) in compact_request['patterns']


def test_colocation_forty_feature_witness_counts_all_patterns_without_enumeration(monkeypatch):
    from experiments.thesis.scoring import score_output

    def never_enumerate(*args, **kwargs):
        raise AssertionError('the witnessed full powerset must stay compact')

    monkeypatch.setattr(md, 'combinations', never_enumerate)
    # Separate times still share the same spatial location after projection.
    events = [((item, 0), (item,)) for item in range(40)]
    result = md.run('Colocation', events, {'radius': 0, 'min_pi': 1, '_compact_output': True},
                    known_patterns=[(999,)])
    assert result == {'pattern_sets': [tuple(range(40))]}
    scored = score_output(result, {(0,): set(), tuple(range(40)): set(), (999,): set()})
    assert scored['pattern']['predicted_count'] == 2**40 - 1
    assert scored['pattern']['true_positives'] == 2
    assert scored['pattern']['recall'] == 2 / 3
    assert 'region' not in scored


def test_stcp_is_explicitly_unavailable_instead_of_approximate():
    with pytest.raises(md.BaselineUnavailable, match='weighted sliding-window'):
        md.run('STCP-Miner', [], {})


def test_legacy_runner_does_not_label_approximations_as_original_methods():
    from experiments.run import run_ex1_v2 as legacy
    assert legacy.grid_search_stcp({}, set(), 10)['status'] == 'unavailable'
    events = [((0, 0), (1,)), ((0, 1), (2,))]
    result = legacy.grid_search_colocation(events, {(1,), (2,), (1, 2)})
    assert result['best']['f1'] == 1.


def test_conditional_methods_require_explicit_pattern_population():
    with pytest.raises(ValueError, match='known_patterns'):
        md.run('ST-DBSCAN', [], {})


@pytest.mark.parametrize('method', ['MZoom', 'D-Cube', 'CatchCore'])
def test_official_detectors_tiny_duplicate_mass_fixture(method):
    if method in ('MZoom', 'D-Cube') and not shutil.which('java'):
        pytest.skip('official Java baseline runtime is unavailable')
    required = {'MZoom': wrappers.MZOOM_JAR, 'D-Cube': wrappers.DCUBE_JAR,
                'CatchCore': wrappers.CATCHCORE_DIR}[method]
    if not Path(required).exists():
        pytest.skip('official baseline source is unavailable')
    events = [((i, j), (1, 2)) for i in range(3) for j in range(3)] + [((2, 2), (1,))]
    result = md.run(method, events, {'top_k': 1, 'hs': 2, 'p': .01, 'cons': 10,
                                     'etas': 5, '_compact_output': True})
    assert result['blocks']
    assert any(block['n_entries'] == 19 for block in result['blocks'])
