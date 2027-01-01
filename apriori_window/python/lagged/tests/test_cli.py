import json
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

from apriori_window.python.lagged.common import CooccurrenceParameters, Parameters, RangeParameters, read_baskets
from apriori_window.python.lagged.reference import mine as reference

ROOT = Path(__file__).resolve().parents[4]
CRATE = ROOT / "apriori_window"


@pytest.fixture(scope="session")
def binary():
    manifest = str(CRATE / "Cargo.toml")
    subprocess.run(["cargo", "build", "--locked", "--manifest-path", manifest],
                   cwd=ROOT, check=True, capture_output=True, text=True)
    metadata = subprocess.run(
        ["cargo", "metadata", "--no-deps", "--format-version", "1", "--manifest-path", manifest],
        cwd=ROOT, check=True, capture_output=True, text=True)
    return Path(json.loads(metadata.stdout)["target_directory"]) / "debug" / "apriori_window_pair"


def run_cli(command, source, params, extra=()):
    args = [str(arg) for arg in command] + [
        "--input", str(source), "--window-span", str(params.window_span),
        "--threshold", str(params.threshold),
    ]
    if isinstance(params, RangeParameters):
        args += ["--min-lag", str(params.min_lag), "--max-lag", str(params.max_lag)]
    else:
        args += ["--lag", str(params.lag)]
    if params.max_length is not None:
        args += ["--max-length", str(params.max_length)]
    return subprocess.run(args + list(extra), cwd=ROOT, capture_output=True, text=True,
                          env={**os.environ, "RAYON_NUM_THREADS": "2"})


def rows(output):
    return [json.loads(line) for line in output.splitlines()]


def test_example_matches_both_python_implementations(binary):
    source = CRATE / "examples/lagged/baskets.txt"
    params = Parameters(3, 2)
    expected = reference(read_baskets(source), params)
    for command, extra in [([binary], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ("--reference",))]:
        result = run_cli(command, source, params, extra)
        assert result.returncode == 0, result.stderr
        assert rows(result.stdout) == expected


def test_rust_seeded_inputs_match_independent_python_oracle(binary, tmp_path):
    rng = random.Random(20261127)
    source = tmp_path / "baskets.txt"
    for _ in range(60):
        baskets = [[item for item in (-3, 8, 91) if rng.random() < 0.5]
                   for _ in range(rng.randrange(0, 15))]
        source.write_text("".join(" ".join(map(str, row)) + "\n" for row in baskets))
        params = Parameters(rng.randrange(0, 10), rng.randrange(1, 5), rng.randrange(1, 5),
                            rng.choice((None, 2, 3, 4)))
        result = run_cli([binary], source, params)
        assert result.returncode == 0, result.stderr
        assert rows(result.stdout) == reference(baskets, params), (baskets, params)


@pytest.mark.parametrize("command_kind", ["rust", "python"])
def test_output_file_and_empty_positions(binary, tmp_path, command_kind):
    source = tmp_path / "baskets.txt"
    source.write_text("\n\n1\n2\n")
    output = tmp_path / "patterns.jsonl"
    command = [binary] if command_kind == "rust" else [sys.executable, "-m", "apriori_window.python.lagged"]
    result = run_cli(command, source, Parameters(5, 1), ("--output", str(output)))
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
    assert rows(output.read_text()) == reference([[], [], [1], [2]], Parameters(5, 1))


@pytest.mark.parametrize("command_kind", ["rust", "python"])
def test_invalid_input_exits_without_results(binary, tmp_path, command_kind):
    source = tmp_path / "bad.txt"
    source.write_text("1\n\ninvalid\n")
    command = [binary] if command_kind == "rust" else [sys.executable, "-m", "apriori_window.python.lagged"]
    result = run_cli(command, source, Parameters(2, 1))
    assert result.returncode != 0
    assert "line 3" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("params", [Parameters(1, 0), Parameters(1, 1, lag=-1),
                                   Parameters(1, 1, max_length=1)])
def test_rust_cli_rejects_invalid_parameters(binary, params):
    result = run_cli([binary], CRATE / "examples/lagged/baskets.txt", params)
    assert result.returncode != 0
    assert result.stdout == ""


def test_range_example_matches_both_python_implementations(binary):
    source = CRATE / "examples/lagged/lag_range.txt"
    params = RangeParameters(6, 2, 1, 3)
    expected = reference(read_baskets(source), params)
    assert len(expected) == 1
    for command, extra in [([binary], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ("--reference",))]:
        result = run_cli(command, source, params, extra)
        assert result.returncode == 0, result.stderr
        assert rows(result.stdout) == expected


def test_rust_range_seeded_inputs_match_independent_python_oracle(binary, tmp_path):
    rng = random.Random(2026112802)
    source = tmp_path / "range.txt"
    for _ in range(100):
        baskets = [[item for item in (-3, 8, 91, 101) if rng.random() < 0.5]
                   for _ in range(rng.randrange(0, 15))]
        source.write_text("".join(" ".join(map(str, row)) + "\n" for row in baskets))
        lo = rng.randrange(0, 5)
        params = RangeParameters(rng.randrange(0, 12), rng.randrange(1, 5), lo,
                                 rng.randrange(lo, 8), rng.choice((None, 2, 3, 4, 5)))
        result = run_cli([binary], source, params)
        assert result.returncode == 0, result.stderr
        expected_params = (CooccurrenceParameters(params.window_span, params.threshold, params.max_length)
                           if params.lag_bounds == (0, 0) else params)
        assert rows(result.stdout) == reference(baskets, expected_params), (baskets, params)


@pytest.mark.parametrize("command_kind", ["rust", "python"])
def test_range_output_file_and_large_lag_bound(binary, tmp_path, command_kind):
    source = tmp_path / "baskets.txt"
    source.write_text("\n1 1\n\n2\n2\n")
    output = tmp_path / "range.jsonl"
    command = [binary] if command_kind == "rust" else [sys.executable, "-m", "apriori_window.python.lagged"]
    params = RangeParameters(4, 1, 1, (1 << 63) - 1)
    result = run_cli(command, source, params, ("--output", str(output)))
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
    assert rows(output.read_text()) == reference(read_baskets(source), params)


@pytest.mark.parametrize("command_kind", ["rust", "python"])
@pytest.mark.parametrize("lag_args", [
    ["--min-lag", "1"], ["--max-lag", "3"],
    ["--lag", "1", "--min-lag", "1", "--max-lag", "3"],
    ["--min-lag", "3", "--max-lag", "2"],
    ["--min-lag=-1", "--max-lag", "3"],
    ["--min-lag", "0", "--max-lag", "0", "--max-length", "0"],
])
def test_range_invalid_flags_do_not_overwrite_output(binary, tmp_path, command_kind, lag_args):
    output = tmp_path / "existing.jsonl"
    output.write_text("keep existing output\n")
    command = [str(binary)] if command_kind == "rust" else [sys.executable, "-m", "apriori_window.python.lagged"]
    result = subprocess.run(command + [
        "--input", str(CRATE / "examples/lagged/baskets.txt"), "--window-span", "3", "--threshold", "1",
        "--output", str(output), *lag_args,
    ], cwd=ROOT, text=True, capture_output=True)
    assert result.returncode != 0
    assert result.stdout == ""
    assert output.read_text() == "keep existing output\n"


@pytest.mark.parametrize("command_kind", ["rust", "python"])
def test_default_lag_keeps_existing_fixed_output(binary, command_kind):
    command = [str(binary)] if command_kind == "rust" else [sys.executable, "-m", "apriori_window.python.lagged"]
    source = CRATE / "examples/lagged/baskets.txt"
    result = subprocess.run(command + ["--input", str(source), "--window-span", "3", "--threshold", "2"],
                            cwd=ROOT, text=True, capture_output=True,
                            env={**os.environ, "RAYON_NUM_THREADS": "2"})
    assert result.returncode == 0, result.stderr
    assert rows(result.stdout) == reference(read_baskets(source), Parameters(3, 2))


@pytest.mark.parametrize("lag_mode", ["fixed", "range"])
@pytest.mark.parametrize("window_span,threshold,limit", [(0, 1, None), (3, 2, None), (3, 1, 1)])
def test_zero_lag_cli_emits_distinct_ordinary_itemsets(binary, tmp_path, lag_mode,
                                                     window_span, threshold, limit):
    source = tmp_path / "cooccurrence.txt"
    source.write_text("1 2 1\n\n1 2\n2\n")
    params = (Parameters(window_span, threshold, 0, limit) if lag_mode == "fixed"
              else RangeParameters(window_span, threshold, 0, 0, limit))
    expected = reference(read_baskets(source), CooccurrenceParameters(window_span, threshold, limit))
    assert len(expected) == len({tuple(row["items"]) for row in expected})
    output = tmp_path / "output.jsonl"
    for command, extra in [([binary], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ()),
                           ([sys.executable, "-m", "apriori_window.python.lagged"], ("--reference",))]:
        result = run_cli(command, source, params, (*extra, "--output", str(output)))
        assert result.returncode == 0, result.stderr
        assert result.stdout == ""
        assert rows(output.read_text()) == expected
