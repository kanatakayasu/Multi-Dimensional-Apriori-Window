import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('thesis_ablation', ROOT / 'experiments/run/thesis_ablation.py')
ablation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ablation)
BINARY = ROOT / 'apriori_window_1d/target/test-timed/debug/ablation_worker'
COUNTER = ROOT / 'apriori_window_1d/target/test-counted/debug/ablation_worker'


@pytest.fixture(scope='module')
def ablation_binaries():
    crate = ROOT / 'apriori_window_1d'
    for target, features in [('test-timed', []), ('test-counted', ['--features', 'window-metrics'])]:
        subprocess.run(['cargo', 'build', '--manifest-path', str(crate/'Cargo.toml'),
                        '--bin', 'ablation_worker', '--target-dir', str(crate/'target'/target), *features],
                       check=True, capture_output=True, text=True)


def test_isolated_metrics_and_uncapped_patterns(tmp_path, ablation_binaries):
    source = tmp_path / 'input.json'
    source.write_text(json.dumps([[1, 2, 3, 4]] * 80))
    rows = ablation.measure(BINARY, COUNTER, source, 10, 2)
    assert all(r['exact_match'] and r['patterns'] == 15 and r['intervals'] == 15 for r in rows)
    assert all(r['peak_rss_bytes'] > 0 and r['window_evaluations'] > 0 for r in rows)
    assert rows[1]['window_evaluations'] < rows[0]['window_evaluations']
    assert rows[3]['window_evaluations'] < rows[2]['window_evaluations']


def test_rss_unit_conversion():
    assert ablation.peak_rss_bytes('1234  maximum resident set size', 'darwin') == 1234
    assert ablation.peak_rss_bytes('Maximum resident set size (kbytes): 1234', 'linux') == 1234 * 1024


def test_exact_comparison_rejects_split_components(monkeypatch, tmp_path):
    def fake_worker(binary, variant, source, window, threshold, rss_path=None):
        intervals = [[0, 6]] if variant == 'Naive' else [[0, 4], [2, 6]]
        return {'result': [[[1], intervals]], 'window_evaluations': None if rss_path else 1}
    monkeypatch.setattr(ablation, 'worker', fake_worker)
    with pytest.raises(ValueError, match='differs from Naive'):
        ablation.measure('timed', 'counted', tmp_path / 'unused', 4, 1)
