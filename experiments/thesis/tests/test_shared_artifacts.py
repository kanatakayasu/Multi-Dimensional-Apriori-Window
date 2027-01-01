"""Compatibility of shared helpers with persisted experiment artifacts."""

import hashlib
from pathlib import Path

import pytest

from experiments.common import describe, digest, write_json
from experiments.thesis import report, runtime
from experiments.taimma.runner import source_paths


@pytest.mark.parametrize('size', [0, 7, (1 << 20) + 13])
def test_digest_matches_sha256_across_chunk_boundary(tmp_path, size):
    data = (b'\x00\xffartifact\n' * (size // 11 + 1))[:size]
    path = tmp_path / 'artifact.bin'
    path.write_bytes(data)
    assert digest(path) == hashlib.sha256(data).hexdigest()


def test_legacy_json_writers_preserve_bytes(tmp_path):
    path = tmp_path / 'report.json'
    runtime.write_json(path, {'配置': [1, 2]})
    expected = '{\n  "配置": [\n    1,\n    2\n  ]\n}'.encode('utf-8')
    assert path.read_bytes() == expected
    report.save_json(path, {'配置': [1, 2]})
    assert path.read_bytes() == expected + b'\n'
    assert not path.with_suffix('.json.tmp').exists()


@pytest.mark.parametrize('value', [float('nan'), float('inf'), object()])
def test_invalid_json_does_not_replace_existing_artifact(tmp_path, value):
    path = tmp_path / 'report.json'
    path.write_bytes(b'{"complete": true}\n')
    with pytest.raises((ValueError, TypeError)):
        write_json(path, {'bad': value})
    assert path.read_bytes() == b'{"complete": true}\n'
    assert not path.with_suffix('.json.tmp').exists()


def test_new_runs_freeze_shared_helpers():
    root = Path(__file__).resolve().parents[3]
    assert root / 'experiments/common.py' in source_paths()
    sources = source_paths()
    assert len(sources) == len(set(sources))
    assert all(path.is_file() for path in sources)
    assert root / 'apriori_window/Cargo.toml' in sources
    assert root / 'apriori_window/src/common/candidates.rs' in sources
    assert root / 'apriori_window/src/cli/lagged.rs' in sources


def test_paper_source_audit_uses_original_snapshot_and_rejects_tampering(tmp_path):
    from tools.scripts.wssit_figs import verify_mining_sources

    name = 'apriori_window_1d/src/apriori.rs'
    snapshot = tmp_path / 'runs/measured/sources' / name
    snapshot.parent.mkdir(parents=True)
    snapshot.write_bytes(b'original measured source')
    report = dict(run_id='measured', environment=dict(source_sha256={name: digest(snapshot)}))
    assert verify_mining_sources(tmp_path, report) == report['environment']['source_sha256']
    snapshot.write_bytes(b'different algorithm')
    with pytest.raises(ValueError, match='hash differs'):
        verify_mining_sources(tmp_path, report)


def test_sample_summary_preserves_empty_and_singleton_contracts():
    assert describe(iter([])) is None
    assert describe(iter([4])) == dict(mean=4, sd=0, min=4, max=4, n=1)
    assert describe(iter([1, 3, 5])) == dict(mean=3, sd=2, min=1, max=5, n=3)
