"""Exercise legacy runner helpers without launching research experiments."""
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.run import run_ex1_v2 as ex1


def test_baseline_enumeration_includes_long_patterns():
    expected = set(ex1.iter_block_patterns({'c_set': set(range(5))}))
    actual = ex1.mine_patterns_by_score(list(range(5)), lambda _: 1.0, .5)
    assert actual == expected
    assert len(actual) == 31
    assert tuple(range(5)) in actual


def test_block_predictions_do_not_inject_gt_items():
    result = ex1.grid_search_mzoom_f1([{'c_set': {1}, 'density': 1.}], {(1,), (2,)})
    assert result['n_pred'] == 1
    assert result['recall'] == .5
    assert ex1.grid_search_mzoom_f1([], {(1,)})['f1'] == 0
    # A nonempty native output must not gain perfect empty-GT F1 by choosing
    # an undeclared zero-block setting outside the 1..K parameter grid.
    result = ex1.grid_search_mzoom_f1([{'c_set': {1}, 'density': 1.}], set())
    assert result['n_blocks'] == 1
    assert result['f1'] == 0


def test_conditional_diagnostics_cover_all_patterns_and_items(monkeypatch):
    gt = {(i,) for i in range(60)} | {(100, 101, 102, 103)}
    cells = {(0, 0, 0): frozenset(range(60)),
             (1, 0, 0): frozenset([100, 101, 102, 103]),
             (2, 0, 0): frozenset([100, 101])}
    observed = []
    def clusters(occ, _):
        observed.append(set(occ))
        return [occ]
    monkeypatch.setattr(ex1, 'run_stdbscan_fixed', clusters)
    result = ex1.eval_stdbscan_f1(cells, gt, [2, 1, 1], [3, 1, 1])
    assert result['n_eval_patterns'] == 61
    assert result['best']['recall'] == 1
    assert {(1, 0, 0)} in observed  # four-item occurrences, not the first two items
    observed.clear()
    monkeypatch.setattr(ex1, 'run_lisa_fixed', lambda occ, _: bool(clusters(occ, None)))
    result = ex1.eval_lisa_f1(cells, gt, [3, 1, 1])
    assert result['n_eval_patterns'] == 61
    assert {(1, 0, 0)} in observed


def test_ex2_commands_no_longer_apply_pattern_caps(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from experiments.run import run_ex2_extended as extended, run_ex2_scalability_v4 as v4
    observed = []
    def run(command, **kwargs):
        observed.append(command)
        return SimpleNamespace(returncode=0, stdout='1,2,3,4\t1\t1\t5\n',
                               stderr='1048576 maximum resident set size')
    monkeypatch.setattr(extended.subprocess, 'run', run)
    monkeypatch.setattr(extended, 'gen_nd_grid', lambda *args: 5)
    assert extended.run_with_memory([5, 1], 4)['n_patterns'] == 1
    assert v4.run_once(tmp_path / 'unused.tsv', 2)['n_patterns'] == 1
    assert len(observed) == 2
    assert all('--max-length' not in command for command in observed)


def test_legacy_exact_start_helper_matches_forward_windows():
    assert ex1.compute_gt_dense_cells_3d([(3, 0, 0)], 4, 1, 1, 3, 1, 1, 1) == {
        (1, 0, 0), (2, 0, 0), (3, 0, 0)}


def test_runner_rejects_proposed_output_missing_independent_gt(monkeypatch, tmp_path):
    source = tmp_path / 'events.tsv'
    source.write_text('0\t0\t1,2,3,4\n1\t0\t1,2,3,4\n')
    monkeypatch.setitem(ex1.DATASETS, 'fixture', dict(tsv=source, meta=tmp_path / 'absent.json',
                                                   n_dims=2, window='2,1', threshold=2))
    monkeypatch.setattr(ex1, 'run_md_pipeline', lambda *args, **kwargs: ({}, 0.))
    with pytest.raises(AssertionError, match='independent exact GT'):
        ex1.run_ex1_dataset('fixture', run_ex12=False)
