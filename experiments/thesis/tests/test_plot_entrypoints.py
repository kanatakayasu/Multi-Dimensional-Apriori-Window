"""DSAA plot imports must not read measurements or publish manuscript assets."""

import importlib.util
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pytest


ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize('script', [
    'experiments/figures/gen_fig_ex1_heatmap.py',
    'experiments/figures/gen_fig_ex2_scalability.py',
    'experiments/run/plot_ex2_extended.py',
])
def test_import_has_no_plot_or_file_side_effects(monkeypatch, script):
    def unexpected(*args, **kwargs):
        pytest.fail('Import attempted to read results, create directories or draw a figure')

    monkeypatch.setattr(Path, 'mkdir', unexpected)
    monkeypatch.setattr(Path, 'read_text', unexpected)
    monkeypatch.setattr(plt, 'subplots', unexpected)
    spec = importlib.util.spec_from_file_location('dsaa_plot', ROOT / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.generate)
