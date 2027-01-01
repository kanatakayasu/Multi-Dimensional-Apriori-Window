"""Tiny protocol checks; build both Rust binaries before running these tests.

cargo build --manifest-path apriori_window_md/Cargo.toml --bin thesis_worker --bin md_stream
"""
import json
from pathlib import Path
import subprocess

import pytest

from apriori_window_md.python.exact_reference import exact_blocks
from experiments.thesis.reference import exact_truth


ROOT = Path(__file__).resolve().parents[3]
WORKER = ROOT / "apriori_window_md/target/debug/thesis_worker"
STREAM = WORKER.with_name("md_stream")


def invoke_worker(tmp_path, events, spans, threshold, mode, delta=1):
    source = tmp_path / "events.tsv"
    source.write_text("".join("\t".join(map(str, coord)) + "\t" + ",".join(map(str, basket)) + "\n"
                              for coord, basket in events))
    destination = tmp_path / "output.jsonl"
    job = tmp_path / "job.json"
    job.write_text(json.dumps(dict(input=str(source), output=str(destination), spans=spans,
                                   threshold=threshold, mode=mode, delta=delta)))
    proc = subprocess.run([str(WORKER), str(job)], text=True, capture_output=True, check=True)
    return [json.loads(line) for line in destination.read_text().splitlines()], json.loads(proc.stdout), source


def interval_keys(rows):
    return [(tuple(row["pattern"]), tuple(row["spatial_start"]), row["start"], row["end"])
            for row in rows]


@pytest.mark.parametrize("dimensions", [1, 2, 3, 4])
@pytest.mark.parametrize("delta", [1, 3, 100])
def test_batch_stream_worker_matches_sparse_dense_reference_and_existing_cli(tmp_path, dimensions, delta):
    spans = [2, 0, 1, 2][:dimensions]
    # Duplicate coordinates, empty baskets, disjoint basket contents, long
    # patterns, the origin boundary, EOF, and a gap triggering idle skipping.
    events = []
    for time in [0, 1, 2, 6, 7, 80, 81]:
        for x in [0, 1]:
            coord = (time, *([x] * (dimensions - 1)))
            basket = (1, 2, 3, 4, 5) if time < 3 else (2, 4) if x else (1,)
            events.append((coord, basket))
    events.extend([((81, *([0] * (dimensions - 1))), (3,)),
                   ((82, *([0] * (dimensions - 1))), ())])
    expected_blocks = exact_blocks(events, spans, 3)
    assert exact_truth(events, spans, 3)[0] == expected_blocks
    expected = {(pattern, origin, a, b + spans[0]) for (pattern, origin), intervals in expected_blocks.items()
                for a, b in intervals}
    for mode in ["batch", "stream"]:
        rows, metadata, source = invoke_worker(tmp_path, events, spans, 3, mode, delta)
        keys = interval_keys(rows)
        assert len(keys) == len(set(keys))
        assert set(keys) == expected
        assert metadata["intervals"] == len(rows)
        assert metadata["transactions"] == len(events)
        assert metadata["mode"] == mode
        assert metadata["algorithm_seconds"] >= 0
        if mode == "stream":
            proc = subprocess.run([str(STREAM), "--input", str(source), "--window-span",
                                   ",".join(map(str, spans)), "--threshold", "3",
                                   "--scan-interval", str(delta)],
                                  text=True, capture_output=True, check=True)
            existing_rows = [json.loads(line) for line in proc.stdout.splitlines()]
            assert sorted(rows, key=lambda r: json.dumps(r, sort_keys=True)) == sorted(
                existing_rows, key=lambda r: json.dumps(r, sort_keys=True))


@pytest.mark.parametrize("mode", ["batch", "stream"])
def test_worker_empty_input(tmp_path, mode):
    rows, metadata, _ = invoke_worker(tmp_path, [], [2, 0], 1, mode)
    assert rows == [] and metadata["transactions"] == metadata["intervals"] == 0
