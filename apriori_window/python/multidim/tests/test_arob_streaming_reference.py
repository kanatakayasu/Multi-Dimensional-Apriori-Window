from itertools import product
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arob_streaming_reference import ArobStreamMiner, batch_reference


def collect(events, window, threshold, delta, max_length=None):
    miner = ArobStreamMiner(window, threshold, max_length)
    rows = []
    for i, event in enumerate(events, 1):
        miner.push(event)
        if i % delta == 0:
            rows.extend(miner.scan())
            assert len(miner.buffer) <= window
            assert miner.scan() == []  # repeated scans are idempotent
    rows.extend(miner.finish())
    assert miner.finish() == []
    assert not miner.buffer and not miner.pending
    result = {}
    for row in rows:
        if not row['end_of_stream']:
            assert 0 <= row['emitted_at'] - (row['end'] + 1) < delta
        result.setdefault(tuple(row['pattern']), []).append((row['start'], row['end']))
    assert all(len(xs) == len(set(xs)) for xs in result.values())
    return result


def test_all_small_binary_streams_match_direct_batch():
    for n in range(7):
        for bits in product((0, 1), repeat=n):
            events = [[1, 1] if b else [] for b in bits]
            for window in (1, 2, 4):
                for threshold in (1, 2, 4, 6):
                    expected = batch_reference(events, window, threshold)
                    for delta in (1, 2, 5, 20):
                        assert collect(events, window, threshold, delta) == expected


def test_all_two_item_streams_and_pattern_length_caps():
    baskets = [[], [1], [2], [1, 2]]
    for indices in product(range(4), repeat=4):
        events = [baskets[i] for i in indices]
        for cap in (1, 2, None):
            for delta in (1, 3, 9):
                assert collect(events, 2, 2, delta, cap) == batch_reference(events, 2, 2, cap)


def test_closure_requires_the_following_window_and_eof_is_distinct():
    miner = ArobStreamMiner(2, 2)
    for event in ([1], [1], [1]):
        miner.push(event)
    assert miner.scan() == []
    miner.push([])
    assert miner.scan() == []
    miner.push([])
    assert miner.scan() == [dict(pattern=[1], start=0, end=3,
                                 emitted_at=4, end_of_stream=False)]
    assert miner.finish() == []
    assert collect([[1]] * 20, 3, 2, 1) == {(1,): [(0, 21)]}


def test_overlapping_coverage_does_not_merge_separate_start_components():
    # Dense starts [0,0] and [3,5] have overlapping coverage [0,3] and [3,8].
    assert collect([[1], [1], [], [], [], [1], [1]], 3, 2, 2) == {(1,): [(0, 3), (3, 8)]}
    assert collect([[1], [], [1]], 1, 1, 2) == {(1,): [(0, 3)]}


def test_invalid_parameters_and_use_after_finish():
    for window, threshold, cap in [(0, 1, None), (1, 0, None), (1, 1, 0)]:
        with pytest.raises(ValueError):
            ArobStreamMiner(window, threshold, cap)
    miner = ArobStreamMiner(2, 1)
    assert miner.finish() == []
    with pytest.raises(ValueError):
        miner.push([1])
    with pytest.raises(ValueError):
        miner.scan()
