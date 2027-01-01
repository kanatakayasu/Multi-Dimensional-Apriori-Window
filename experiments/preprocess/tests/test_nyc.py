"""Protect the saved NYC input format and the two standalone conversion CLIs."""

import csv
import importlib
import json
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize('dataset,date_field,item_field,label', [
    ('311', 'created_date', 'complaint_type', 'complaint'),
    ('crime', 'cmplnt_fr_dt', 'ofns_desc', 'offense'),
])
@pytest.mark.parametrize('bin_size,last_cell', [(0.01, (42, 57)), (0.02, (21, 28))])
def test_saved_grid_contract(tmp_path, monkeypatch, dataset, date_field, item_field, label,
                             bin_size, last_cell):
    module = importlib.import_module(f'experiments.preprocess.preprocess_nyc_{dataset}')
    raw = tmp_path / 'input.csv'
    with raw.open('w') as dst:
        writer = csv.writer(dst)
        writer.writerow([date_field, item_field, 'latitude', 'longitude'])
        writer.writerows([
            ['2018-01-01T00:00:00.123', ' Z ', 40.49, -74.27],
            ['2018-01-01', 'Z', 40.49, -74.27],
            ['2018-01-01', 'A', 40.49, -74.27],
            ['2018-01-08', 'B', 40.92, -73.69],
            ['invalid-date', 'C', 40.49, -74.27],
            ['2018-01-01', 'Outside', 0, 0],
            ['2018-01-01', '', 40.49, -74.27],
            ['2018-01-01', 'Invalid', 'bad', -74.27],
            ['2017-12-31', 'Z', 40.49, -74.27],
        ])
    out = tmp_path / 'output'
    monkeypatch.setattr(module, 'RAW', raw)
    monkeypatch.setattr(module, 'OUT_DIR', out)
    monkeypatch.setattr(sys, 'argv', ['preprocess', '--bin-size', str(bin_size)])
    module.main()
    suffix = f'bs{bin_size:.3f}'.replace('.', 'p')
    prefix = out / f'nyc_{dataset}_3d_{suffix}'
    assert prefix.with_suffix('.tsv').read_text() == (
        '# t\tx\ty\titems...\n-1\t0\t0\t4\n0\t0\t0\t1,4\n'
        f'1\t{last_cell[0]}\t{last_cell[1]}\t2\n'
    )
    meta = json.loads(Path(f'{prefix}_meta.json').read_text())
    assert meta[f'{label}_types'] == {'A': 1, 'B': 2, 'C': 3, 'Z': 4}
    assert meta[f'n_{label}_types'] == 4
    assert meta['n_raw_events'] == 7  # First pass deliberately precedes date filtering.
    assert meta['n_skipped'] == 4
    assert meta['n_cells'] == 3
    assert meta['week_range'] == [-1, 1]
    assert meta['n_weeks'] == 3
    assert (meta['n_lat_bins'], meta['n_lon_bins']) == tuple(i + 1 for i in last_cell)


@pytest.mark.parametrize('dataset', ['311', 'crime'])
@pytest.mark.parametrize('as_module', [False, True])
def test_cli_help(dataset, as_module):
    root = Path(__file__).resolve().parents[3]
    name = f'preprocess_nyc_{dataset}'
    args = ['-m', f'experiments.preprocess.{name}'] if as_module else [f'experiments/preprocess/{name}.py']
    result = subprocess.run([sys.executable, *args, '--help'], cwd=root,
                            capture_output=True, text=True, check=True)
    assert '--bin-size' in result.stdout
