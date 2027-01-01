from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exact_reference import dense_starts, exact_blocks, iter_supported_patterns, read_tsv_events
from streaming_reference import dense_blocks
from apriori_reference import mine_1d

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize('dimensions', [1, 2, 3, 4])
def test_reference_matches_exhaustive_cartesian_oracle(dimensions):
    for seed in range(4):
        events = [((t, *([x] * (dimensions - 1))),
                   [i for i in range(1, 5) if (i + t * 3 + x + seed) % 4 < 3])
                  for t in range(6) for x in range(2)]
        spans = [2] + [1] * (dimensions - 1)
        assert exact_blocks(events, spans, 3) == dense_blocks(events, [w + 1 for w in spans], 3, 0, 5)


def test_forty_items_do_not_require_the_global_power_set():
    baskets = [list(range(i, i + 4)) for i in range(0, 40, 4)] * 2
    supported = dict(iter_supported_patterns(baskets, 2))
    assert len(supported) == 10 * (2**4 - 1)
    assert (0, 1, 2, 3) in supported
    assert (0, 4) not in supported


def test_transaction_identity_not_shared_coordinate_defines_cooccurrence():
    events = [((0, 0), [1, 1]), ((0, 0), [2]), ((0, 0), [1])]
    assert exact_blocks(events, [1, 0], 2) == {((1,), (0,)): [(0, 0)]}
    assert list(iter_supported_patterns([[1], [2]], 2)) == []


def test_empty_boundaries_and_invalid_input():
    assert exact_blocks([], [2], 1) == {}
    assert exact_blocks([((3,), [1])], [2], 1) == {((1,), ()): [(1, 3)]}
    with pytest.raises(ValueError):
        exact_blocks([((-1,), [1])], [2], 1)
    with pytest.raises(ValueError):
        exact_blocks([], [2], 0)


def test_direct_counts_match_definition_including_duplicate_occurrences():
    occurrences = [(0, 1), (2, 2), (2, 2), (4, 0)]
    expected = {s for s in product(range(5), range(3))
                if sum(all(a <= c <= a + w for a, c, w in zip(s, p, [2, 1]))
                       for p in occurrences) >= 2}
    assert dense_starts(occurrences, [2, 1], 2) == expected


def test_python_pruning_prototype_preserves_all_patterns():
    baskets = [[1, 2], [1, 3], [2, 3], [], [1, 2, 3, 4], [1, 2, 3, 4]]
    actual, _ = mine_1d(baskets, 2, 2)
    blocks = exact_blocks([((t,), b) for t, b in enumerate(baskets)], [2], 2)
    expected = {p: [(a, b + 2) for a, b in v] for (p, _), v in blocks.items()}
    assert actual == expected


@pytest.mark.parametrize('dimensions', [1, 2, 3, 4])
def test_rust_stream_matches_independent_reference(dimensions):
    import json
    import subprocess
    events = [((t, *([x] * (dimensions - 1))), [1, 2, 3, 4] if t < 3 else [1, 3])
              for t in range(6) for x in [0, 1]]
    spans = [2] + [1] * (dimensions - 1)
    expected = {(p, origin, a, b + 2) for (p, origin), blocks in exact_blocks(events, spans, 3).items()
                for a, b in blocks}
    source = ''.join('\t'.join(map(str, c)) + '\t' + ','.join(map(str, basket)) + '\n'
                     for c, basket in events)
    result = subprocess.run([str(ROOT / 'apriori_window_md/target/debug/md_stream'),
                             '--input', '-', '--window-span', ','.join(map(str, spans)),
                             '--threshold', '3', '--scan-interval', '2'],
                            input=source, text=True, capture_output=True, check=True)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    actual = [(tuple(r['pattern']), tuple(r['spatial_start']), r['start'], r['end']) for r in rows]
    assert len(actual) == len(set(actual))
    assert set(actual) == expected


def test_rust_variants_match_python_immediate_subset_prototype(tmp_path):
    import json
    import subprocess
    baskets = [[1, 2], [1, 3], [2, 3], [], [1, 2, 3, 4], [1, 2, 3, 4]]
    expected, _ = mine_1d(baskets, 2, 2)
    source = tmp_path / 'baskets.json'
    source.write_text(json.dumps(baskets))
    for variant in ['Naive', 'Stride-only', 'Pruning-only', 'Full']:
        proc = subprocess.run([str(ROOT / 'apriori_window_1d/target/debug/ablation_worker'),
                               variant, str(source), '2', '2'], text=True, capture_output=True, check=True)
        actual = {tuple(p): [tuple(interval) for interval in v]
                  for p, v in json.loads(proc.stdout)['result']}
        assert actual == expected


def test_tsv_reader_keeps_duplicate_coordinates_and_empty_rows(tmp_path):
    source = tmp_path / 'events.tsv'
    source.write_text('# time items\n0.5\t1,1\n0.5\t2\n3\t\n')
    assert read_tsv_events(source, 1) == [((0,), (1, 1)), ((0,), (2,)), ((3,), ())]
    source.write_text('nan\t1\n')
    with pytest.raises(ValueError):
        read_tsv_events(source, 1)
