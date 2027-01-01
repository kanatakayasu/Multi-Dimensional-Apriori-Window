"""Durable resume and failure semantics of the thesis measurement runner."""
import copy
import json
from pathlib import Path
import pytest
from experiments.thesis import run, generate
from experiments.thesis.config import CONFIG


def test_resume_keeps_other_stages_and_updates_without_duplicate(tmp_path):
    runner = run.Runner(tmp_path, CONFIG)
    runner.record(dict(key='A/trial', status='ok', f1=1))
    resumed = run.Runner(tmp_path, CONFIG)
    resumed.record(dict(key='B/trial', status='timeout'))
    resumed.record(dict(key='A/trial', status='ok', f1=.5))
    saved = json.loads((tmp_path / 'records.json').read_text())
    assert len(saved) == 2
    assert {r['key'] for r in saved} == {'A/trial', 'B/trial'}
    assert next(r for r in saved if r['key'] == 'A/trial')['f1'] == .5


def test_changed_config_cannot_resume(tmp_path):
    run.Runner(tmp_path, CONFIG)
    changed = copy.deepcopy(CONFIG)
    changed['seeds'] = [999]
    with pytest.raises(ValueError, match='identical config'):
        run.Runner(tmp_path, changed)


def test_wait_for_run_releases_only_after_preceding_measurements_finish(tmp_path, monkeypatch):
    preceding, output = tmp_path / 'preceding', tmp_path / 'next'
    preceding.mkdir()
    state = preceding / 'stages.json'
    state.write_text(json.dumps({'E': {'status': 'running'}}))

    def complete(seconds):
        assert seconds == 10
        assert json.loads((output / 'queue.json').read_text())['status'] == 'waiting'
        state.write_text(json.dumps({'E': {'status': 'finished'}}))

    monkeypatch.setattr(run.time, 'sleep', complete)
    run.wait_for_run(preceding, output)
    queue = json.loads((output / 'queue.json').read_text())
    assert queue['status'] == 'released'
    assert queue['after_run_dir'] == str(preceding)


@pytest.mark.parametrize('state', [{}, {'E': {'status': 'interrupted'}}, {'E': {}}])
def test_wait_for_run_rejects_invalid_or_interrupted_dependency(tmp_path, state):
    preceding, output = tmp_path / 'preceding', tmp_path / 'next'
    preceding.mkdir()
    (preceding / 'stages.json').write_text(json.dumps(state))
    with pytest.raises(ValueError, match='interrupted or has invalid'):
        run.wait_for_run(preceding, output)
    assert json.loads((output / 'queue.json').read_text())['status'] == 'interrupted'


def test_wait_for_run_rejects_self_and_missing_dependency(tmp_path):
    with pytest.raises(ValueError, match='itself'):
        run.wait_for_run(tmp_path, tmp_path)
    with pytest.raises(ValueError, match='no stage state'):
        run.wait_for_run(tmp_path, tmp_path / 'next')


def test_extended_real_limit_does_not_change_other_trial_limits(tmp_path, monkeypatch):
    limits = []

    def execute(command, folder, timeout, memory, threads):
        limits.append((timeout, memory))
        return dict(status='ok', wall_seconds=.1)

    monkeypatch.setattr(run, 'execute', execute)
    config = dict(CONFIG, real_timeout_seconds=86400, real_memory_limit_bytes=32 * 1024**3)
    runner = run.Runner(tmp_path, config)
    runner.trial('E_chicago/warmup', dict(input='fixture'), run.MD)
    runner.trial('B_dimension1/repeat0', dict(input='fixture'), run.MD)
    runner.trial('A1_seed42/reference', dict(kind='reference'))
    assert limits == [(86400, 32 * 1024**3),
                      (CONFIG['timeout_seconds'], CONFIG['memory_limit_bytes']),
                      (CONFIG['reference_timeout_seconds'], CONFIG['memory_limit_bytes'])]
    assert json.loads((tmp_path / 'config.json').read_text())['real_timeout_seconds'] == 86400
    with pytest.raises(ValueError, match='identical config'):
        run.Runner(tmp_path, CONFIG)


@pytest.mark.parametrize('limit', ['0', '-1'])
@pytest.mark.parametrize('option', ['--real-timeout-seconds', '--real-memory-gib'])
def test_nonpositive_real_limit_is_rejected(tmp_path, monkeypatch, limit, option):
    monkeypatch.setattr('sys.argv', ['run', '--out', str(tmp_path / 'run'),
                                   '--stages', 'E', option, limit])
    with pytest.raises(SystemExit) as error:
        run.main()
    assert error.value.code == 2
    assert not (tmp_path / 'run').exists()


def test_warmup_failure_is_returned_and_not_repeated(tmp_path, monkeypatch):
    def execute(*args):
        return dict(status='memory_limit', wall_seconds=1)
    monkeypatch.setattr(run, 'execute', execute)
    runner = run.Runner(tmp_path, CONFIG)
    (tmp_path/'input').write_text('0\t1\n')
    result = runner.proposed('E', tmp_path/'input', [1], 1)
    assert len(result) == 1
    assert result[0]['status'] == 'memory_limit'
    assert result[0]['key'] == 'E/warmup'


def test_saved_trial_not_executed_again_and_job_must_match(tmp_path, monkeypatch):
    runner = run.Runner(tmp_path, CONFIG)
    job = dict(input='fixture', spans=[1], threshold=1, mode='batch')
    folder = tmp_path / 'trials' / 'case'
    folder.mkdir(parents=True)
    (folder/'measurement.json').write_text(json.dumps(dict(status='ok', wall_seconds=.1)))
    monkeypatch.setattr(run, 'execute', lambda *a: pytest.fail('cached trial executed'))
    runner.trial('case', job, run.MD)
    run.Runner(tmp_path, CONFIG).trial('case', job, run.MD)
    with pytest.raises(ValueError, match='job changed'):
        runner.trial('case', job | {'threshold': 2}, run.MD)


def test_failed_generation_is_not_used_even_when_partial_file_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(run, 'execute', lambda *a: dict(status='timeout', wall_seconds=1))
    runner = run.Runner(tmp_path, CONFIG)
    assert runner.data('large', generate.scalability, [100000,100]) is None
    assert runner.records[0]['status'] == 'timeout'


def test_generation_chunking_preserves_random_stream(tmp_path):
    import numpy as np
    path = tmp_path / 'data.tsv'
    generate.scalability(path, [2,3], items=4, seed=55)
    rng = np.random.default_rng(55)
    expected = []
    for coords in np.ndindex(2,3):
        basket = np.flatnonzero(rng.random(4) < .1) + 1
        expected.append((coords, list(basket) if len(basket) else [1]))
    other = tmp_path / 'expected.tsv'
    generate.write_events(other, expected)
    assert path.read_bytes() == other.read_bytes()
