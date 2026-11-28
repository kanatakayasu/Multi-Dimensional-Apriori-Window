import json
import os
from pathlib import Path
import random
import select
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arob_streaming_reference import ArobStreamMiner, batch_reference


@pytest.fixture(scope='module')
def binary():
    subprocess.run(['cargo', 'build', '--quiet', '--locked', '--manifest-path',
                    str(ROOT / 'apriori_window_1d/Cargo.toml'), '--bin', 'aw_stream'], check=True)
    return ROOT / 'apriori_window_1d/target/debug/aw_stream'


@pytest.mark.parametrize('delta', [1, 2, 5, 100])
@pytest.mark.parametrize('window,threshold,cap', [(1, 1, None), (3, 2, None), (8, 4, 2)])
def test_rust_records_match_python_and_independent_batch(binary, delta, window, threshold, cap):
    rng = random.Random(42 + delta)
    events = [[item for item in [1, 2, 3, 1] if rng.random() < 0.45] for _ in range(23)]
    args = [str(binary), '-', str(window), str(threshold), str(delta)]
    if cap is not None:
        args.append(str(cap))
    text = ''.join(' '.join(map(str, row)) + '\n' for row in events)
    proc = subprocess.run(args, input=text, text=True, capture_output=True, check=True,
                          env={**os.environ, 'RAYON_NUM_THREADS': '1'})
    actual = [json.loads(line) for line in proc.stdout.splitlines()]
    expected = []
    miner = ArobStreamMiner(window, threshold, cap)
    for i, event in enumerate(events, 1):
        miner.push(event)
        if i % delta == 0:
            expected.extend(miner.scan())
    expected.extend(miner.finish())
    assert actual == expected
    grouped = {}
    for row in actual:
        grouped.setdefault(tuple(row['pattern']), []).append((row['start'], row['end']))
    assert grouped == batch_reference(events, window, threshold, cap)


def test_jsonl_is_flushed_before_stdin_eof(binary):
    proc = subprocess.Popen([str(binary), '-', '2', '2', '4'], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env={**os.environ, 'RAYON_NUM_THREADS': '1'})
    try:
        proc.stdin.write('1 2\n1 2\n\n\n')
        proc.stdin.flush()
        ready, _, _ = select.select([proc.stdout], [], [], 10)
        assert ready, 'no confirmed output before EOF'
        first = json.loads(proc.stdout.readline())
        assert first == dict(pattern=[1], start=0, end=2, emitted_at=3, end_of_stream=False)
        assert proc.poll() is None
        proc.stdin.close()
        remaining = [json.loads(line) for line in proc.stdout]
        assert len(remaining) == 2
        assert proc.wait(timeout=10) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def test_cli_rejects_invalid_schedule_and_invalid_item(binary):
    for delta, text in [('0', '1\n'), ('2', 'invalid\n')]:
        proc = subprocess.run([str(binary), '-', '2', '1', delta], input=text,
                              text=True, capture_output=True)
        assert proc.returncode != 0
        assert proc.stderr.strip()
