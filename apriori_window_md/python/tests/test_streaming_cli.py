"""Cross-language protocol tests. Build md_stream with cargo test first."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from streaming_reference import StreamMiner

BIN = Path(__file__).resolve().parents[2] / "target/debug/md_stream"


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
@pytest.mark.parametrize("delta", [1, 2, 5, 100])
def test_rust_cli_equals_python_protocol(dimensions, delta):
    events = [((t, *([x] * (dimensions - 1))), [1, 2] if t < 6 else [2, 3])
              for t in [0, 1, 2, 5, 6, 9] for x in [0, 1]]
    windows = [3] + [2] * (dimensions - 1)
    miner = StreamMiner(windows, 3)
    expected = []
    tick = delta - 1
    for coords, basket in events:
        while tick < coords[0]:
            expected.extend(miner.advance(tick))
            tick += delta
        miner.push(coords, basket)
    expected.extend(miner.finish())
    text = "\n".join("\t".join(map(str, coords)) + "\t" + ",".join(map(str, basket))
                     for coords, basket in events) + "\n"
    proc = subprocess.run([str(BIN), "--input", "-", "--window", ",".join(map(str, windows)),
                           "--threshold", "3", "--scan-interval", str(delta)],
                          input=text, text=True, capture_output=True, check=True)
    rows = [json.loads(line) for line in proc.stdout.splitlines()]
    actual = [(tuple(r["pattern"]), tuple(r["spatial_start"]), r["start"], r["end"],
               r["emitted_at"], r["end_of_stream"]) for r in rows]
    assert sorted(actual) == sorted(expected)


@pytest.mark.parametrize("text", ["2\t1\n1\t1\n", "nan\t1\n", "-1\t1\n", "0\t1\textra\n"])
def test_cli_rejects_invalid_input(text):
    proc = subprocess.run([str(BIN), "--input", "-", "--window", "2",
                           "--threshold", "1", "--scan-interval", "1"],
                          input=text, text=True, capture_output=True)
    assert proc.returncode != 0
    assert proc.stderr


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
def test_closed_span_cli_matches_bin_count_and_batch(tmp_path, dimensions):
    spans = [2] + [1] * (dimensions - 1)
    bins = [w + 1 for w in spans]
    source = tmp_path / 'events.tsv'
    source.write_text(''.join('\t'.join(map(str, [t] + [0] * (dimensions - 1))) + '\t1,2,3,4\n' for t in range(5)))
    stream_args = [str(BIN), '--input', str(source), '--threshold', '2', '--scan-interval', '2']
    span = subprocess.run(stream_args + ['--window-span', ','.join(map(str, spans))], text=True, capture_output=True, check=True)
    counted = subprocess.run(stream_args + ['--window', ','.join(map(str, bins))], text=True, capture_output=True, check=True)
    assert span.stdout == counted.stdout
    assert any(r['pattern'] == [1, 2, 3, 4] for r in map(json.loads, span.stdout.splitlines()))
    batch_args = [str(BIN.with_name('md_pipeline')), 'run', '--input', str(source), '--n-dims', str(dimensions), '--threshold', '2']
    span_batch = subprocess.run(batch_args + ['--window-span', ','.join(map(str, spans))], text=True, capture_output=True, check=True)
    bin_batch = subprocess.run(batch_args + ['--window', ','.join(map(str, bins))], text=True, capture_output=True, check=True)
    # Batch CLI prints deterministic TSV summaries; elapsed time goes to stderr.
    assert span_batch.stdout == bin_batch.stdout


def test_cli_rejects_conflicting_window_units():
    proc = subprocess.run([str(BIN), '--input', '-', '--window', '3', '--window-span', '2', '--threshold', '1', '--scan-interval', '1'], input='', text=True, capture_output=True)
    assert proc.returncode != 0



def test_legacy_three_dimensional_flags_reach_nd_path(tmp_path):
    source = tmp_path / 'events.tsv'
    source.write_text(''.join(f'{t}\t0\t0\t1,2\n' for t in range(5)))
    args = [str(BIN.with_name('md_pipeline')), 'run', '--input', str(source), '--threshold', '2', '--no-t-stride', '--no-apriori-prune']
    legacy = subprocess.run(args + ['--wt', '3', '--wx', '1', '--wy', '1'], text=True, capture_output=True, check=True)
    explicit = subprocess.run(args + ['--window', '3,1,1'], text=True, capture_output=True, check=True)
    assert 'use_t_stride: false' in legacy.stderr
    assert 'use_apriori_prune: false' in legacy.stderr
    assert legacy.stdout == explicit.stdout
