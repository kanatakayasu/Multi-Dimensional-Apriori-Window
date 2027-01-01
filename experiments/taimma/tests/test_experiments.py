"""Protect input semantics, comparison independence, and worker exactness."""
import json
import os
from pathlib import Path
import random
import subprocess

import numpy as np
import pytest

from apriori_window.python.lagged.common import RangeParameters
from apriori_window.python.lagged.reference import mine as reference
from experiments.taimma.generate import generate, write_input
from experiments.taimma.runner import ROOT, archive_exact, conditions


def test_generated_prefixes_and_frequency_control(tmp_path):
    for profile in ('localized', 'misaligned', 'fragmented', 'dense'):
        short = generate(1000, 24, 17, profile)
        long = generate(2000, 24, 17, profile)
        assert np.array_equal(short, long[:1000])
    original = generate(1000, 24, 17)
    shuffled = generate(1000, 24, 17, 'shuffled')
    assert np.array_equal(original.sum(axis=0), shuffled.sum(axis=0))
    assert np.array_equal(np.sort(original.sum(axis=1)), np.sort(shuffled.sum(axis=1)))
    path = tmp_path / 'input.txt'
    data = np.array([[True, False], [False, False], [False, False]])
    stats = write_input(path, data)
    assert path.read_text() == '0\n\n\n'
    assert stats['T'] == 3
    assert stats['nonempty'] == 1


def test_conditions_do_not_confuse_ablations_with_external_comparators():
    cfg = json.loads((ROOT / 'experiments/configs/taimma2027.json').read_text())
    rows = conditions(cfg)
    assert len({r['id'] for r in rows}) == len(rows)
    assert all(r['params']['max_length'] is None for r in rows)
    assert {r['variant'] for r in rows if r['stage'] == 'EX-4'} == {'full', 'parent-only'}
    min_lag_rows = [r for r in rows if any(a['axis'] == 'min_lag' for a in r['axes'])]
    assert all(r['params']['max_lag'] == 24 for r in min_lag_rows)


def test_exact_archive_retains_mismatches(tmp_path):
    archives = tmp_path / 'archive'
    archives.mkdir()
    refs = {}
    path = tmp_path / 'output'
    path.write_bytes(b'first\n')
    first, same = archive_exact(path, archives, 'g', refs)
    assert same
    path.write_bytes(b'first\n')
    assert archive_exact(path, archives, 'g', refs) == (first, True)
    path.write_bytes(b'second\n')
    _, same = archive_exact(path, archives, 'g', refs)
    assert not same
    assert len(list(archives.iterdir())) == 2


@pytest.mark.parametrize('mode', ('timing', 'metrics'))
def test_release_worker_all_variants_match_python_oracle(tmp_path, mode):
    binary = ROOT / os.environ.get('APRIORI_EXPERIMENT_BUILD', 'runs/iccde-v2-build') / mode / 'release/taimma_worker'
    if not binary.exists():
        pytest.skip('build both release workers first')
    rng = random.Random(20261129)
    cases = [([[1], [1], [1], [2]], RangeParameters(3, 3, 1, 3)),
             ([[0, 1], [0, 1], []], RangeParameters(0, 1, 0, 0))]
    for _ in range(10):
        baskets = [[i for i in (0, 1, 2) if rng.random() < .4] for _ in range(10)]
        cases.append((baskets, RangeParameters(5, rng.randint(1, 3), 0, 4)))
    for baskets, params in cases:
        source = tmp_path / 'input.txt'
        source.write_text(''.join(' '.join(map(str, basket)) + '\n' for basket in baskets))
        expected = json.loads(json.dumps(reference(baskets, params)))
        for variant in ('full', 'left-only', 'parent-only', 'no-interval', 'start-scan', 'no-interval-no-skip'):
            config = tmp_path / 'config.json'
            config.write_text(json.dumps(dict(input=str(source), params=params.__dict__,
                options=dict(variant=variant, ordinary_variant='full'))))
            output = tmp_path / 'result.jsonl'
            proc = subprocess.run([binary, config, output], capture_output=True, text=True, check=True)
            actual = [json.loads(line) for line in output.read_text().splitlines()]
            assert actual == expected
            meta = json.loads(proc.stdout)
            assert meta['metrics_enabled'] == (mode == 'metrics')
            assert meta['input_length'] == len(baskets)
            if variant in ('parent-only', 'no-interval', 'no-interval-no-skip'):
                assert meta['prepass_seconds'] == 0
