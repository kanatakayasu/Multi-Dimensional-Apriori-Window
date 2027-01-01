"""Public CLI semantics checked against independent Python enumeration."""
import json
import os
from pathlib import Path
import select
import subprocess

import pytest

from apriori_window.python.multidim.arob_streaming_reference import batch_reference
from apriori_window.python.multidim.exact_reference import exact_blocks
from apriori_window.python.lagged.common import CooccurrenceParameters, RangeParameters
from apriori_window.python.lagged.reference import mine

ROOT = Path(__file__).resolve().parents[3]
BIN = ROOT / 'apriori_window/target/debug'


@pytest.fixture(scope='module', autouse=True)
def build():
    subprocess.run(['cargo', 'build', '--locked', '--manifest-path',
                    str(ROOT / 'apriori_window/Cargo.toml'), '--bins'], check=True,
                   capture_output=True, text=True)


def invoke(args, text='', check=True):
    return subprocess.run([str(BIN / 'aw'), *map(str, args)], input=text,
                          text=True, capture_output=True, check=check,
                          env={**os.environ, 'RAYON_NUM_THREADS': '1'})


def records(text):
    return [json.loads(line) for line in text.splitlines()]


@pytest.mark.parametrize('baskets', [[], [[], [], []],
    [[-2, 1, 1, 3, 4], [-2, 1, 3, 4], [], [1], [], [3, 4]]])
@pytest.mark.parametrize('window,threshold', [(1, 1), (2, 2), (9, 3)])
def test_oned_batch_preserves_full_intervals_and_unlimited_size(baskets, window, threshold):
    text = ''.join(' '.join(map(str, row)) + '\n' for row in baskets)
    result = invoke(['1d', '--input', '-', '--window-span', window, '--threshold', threshold], text)
    rows = records(result.stdout)
    actual = {tuple(r['pattern']): [tuple(v) for v in r['intervals']] for r in rows}
    assert actual == batch_reference(baskets, window, threshold)
    assert rows == sorted(rows, key=lambda r: r['pattern'])


@pytest.mark.parametrize('dimensions', [1, 2, 3, 4])
@pytest.mark.parametrize('extra', [[], ['--no-t-stride'], ['--no-apriori-prune'],
                                  ['--no-t-stride', '--no-apriori-prune']])
def test_md_batch_matches_full_independent_output_and_window_units(dimensions, extra):
    events = [((t, *([x] * (dimensions - 1))), [1, 2, 3, 4] if t < 3 else [2])
              for t in (0, 1, 2, 5) for x in (0, 1)]
    spans = [2] + [1] * (dimensions - 1)
    text = ''.join('\t'.join(map(str, coords)) + '\t' + ','.join(map(str, items)) + '\n'
                   for coords, items in events)
    base = ['md', '--input', '-', '--threshold', '3', *extra]
    span = invoke([*base, '--window-span', ','.join(map(str, spans))], text)
    bins = invoke([*base, '--window', ','.join(str(w + 1) for w in spans)], text)
    assert span.stdout == bins.stdout
    rows = records(span.stdout)
    actual = {(tuple(r['pattern']), tuple(r['spatial_start'])):
              [(a, b - spans[0]) for a, b in r['intervals']] for r in rows}
    assert actual == exact_blocks(events, spans, 3)
    assert any(len(r['pattern']) == 4 for r in rows)


@pytest.mark.parametrize('bounds', [(0, 0), (0, 2), (1, 1), (3, 5)])
@pytest.mark.parametrize('window', [0, 2, 6])
def test_lagged_and_pair_alias_match_independent_itemset_pairs(bounds, window):
    baskets = [[1, 3], [1, 3], [], [], [2, 4], [2, 4]]
    text = ''.join(' '.join(map(str, row)) + '\n' for row in baskets)
    lo, hi = bounds
    params = CooccurrenceParameters(window, 1) if bounds == (0, 0) else RangeParameters(window, 1, lo, hi)
    args = ['--input', '-', '--window-span', window, '--threshold', '1',
            '--min-lag', lo, '--max-lag', hi]
    canonical = invoke(['lagged', *args], text)
    assert canonical.stdout == invoke(['pair', *args], text).stdout
    assert records(canonical.stdout) == mine(baskets, params)


@pytest.mark.parametrize('mode', ['1d', 'md'])
def test_stateful_output_is_flushed_before_eof(mode):
    args = [str(BIN / 'aw'), mode, '--input', '-', '--window-span', '2',
            '--threshold', '2', '--scan-interval', '4']
    text = '1 2\n1 2\n\n\n' if mode == '1d' else '0\t1,2\n1\t1,2\n4\t\n'
    proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True,
                            env={**os.environ, 'RAYON_NUM_THREADS': '1'})
    try:
        proc.stdin.write(text)
        proc.stdin.flush()
        ready, _, _ = select.select([proc.stdout], [], [], 10)
        assert ready, 'confirmed output must arrive before EOF'
        first = json.loads(proc.stdout.readline())
        assert first['pattern'] == [1]
        assert (first['start'], first['end'], first['emitted_at']) == (0, 2, 3)
        assert first['end_of_stream'] is False
        assert proc.poll() is None
        proc.stdin.close()
        remaining = records(proc.stdout.read())
        assert len(remaining) == 2
        assert proc.wait(timeout=10) == 0, proc.stderr.read()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


@pytest.mark.parametrize('mode,extra', [
    ('1d', ['--min-lag', '1']), ('1d', ['--scan-interval', '0']),
    ('md', ['--lag', '0']), ('md', ['--window', '3']),
    ('md', ['--bin-size', '0']), ('md', ['--bin-size', '1,1']),
    ('md', ['--scan-interval', '2', '--max-length', '3']),
    ('md', ['--scan-interval', '2', '--no-t-stride']),
    ('lagged', ['--scan-interval', '2']), ('lagged', ['--min-lag', '1']),
    ('lagged', ['--min-lag', '3', '--max-lag', '1']),
    ('lagged', ['--lag', '0', '--min-lag', '0', '--max-lag', '0']),
])
def test_invalid_mode_options_do_not_overwrite_output(tmp_path, mode, extra):
    output = tmp_path / 'output.jsonl'
    output.write_text('preserve me\n')
    result = invoke([mode, '--input', '-', '--window-span', '2', '--threshold', '1',
                     '--output', output, *extra], check=False)
    assert result.returncode != 0
    assert result.stderr
    assert output.read_text() == 'preserve me\n'


@pytest.mark.parametrize('mode,text', [('1d', '1\nbad\n'), ('md', 'nan\t1\n'),
                                       ('lagged', '1\nbad\n')])
def test_malformed_batch_input_does_not_truncate_existing_output(tmp_path, mode, text):
    output = tmp_path / 'output.jsonl'
    output.write_text('preserve me\n')
    result = invoke([mode, '--input', '-', '--window-span', '2', '--threshold', '1',
                     '--output', output], text, check=False)
    assert result.returncode != 0
    assert output.read_text() == 'preserve me\n'
