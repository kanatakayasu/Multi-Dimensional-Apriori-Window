import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from streaming_reference import StreamMiner, dense_blocks


@pytest.mark.parametrize("delta", [1, 2, 4, 100])
def test_chunk_boundaries_preserve_batch_components(delta):
    events = [((t, x), [1, 2] if t < 6 else [2, 3])
              for t in [0, 1, 2, 5, 6, 9] for x in [0, 1]]
    miner = StreamMiner([3, 2], 3)
    output = []
    tick = delta - 1
    for coords, basket in events:
        while tick < coords[0]:
            output.extend(miner.advance(tick))
            tick += delta
        miner.push(coords, basket)
    output.extend(miner.finish())
    expected = sorted((p, s, a, b + 2) for (p, s), blocks in
                      dense_blocks(events, [3, 2], 3, 0, 9).items() for a, b in blocks)
    assert sorted(row[:4] for row in output) == expected
    assert miner.finish() == []


def test_watermark_waits_for_duplicate_timestamps_and_closure():
    miner = StreamMiner([2, 1], 2)
    miner.push([1, 0], [1])
    miner.push([1, 0], [1])
    assert miner.advance(1) == []
    assert miner.advance(2) == []
    assert miner.advance(3) == [((1,), (0,), 0, 2, 3, False)]
    assert miner.events == []
    with pytest.raises(ValueError):
        miner.push([3, 0], [1])


def test_invalid_input_does_not_advance_state():
    with pytest.raises(ValueError):
        StreamMiner([0, 2], 1)
    miner = StreamMiner([2], 1)
    miner.push([2], [1])
    with pytest.raises(ValueError):
        miner.push([1], [1])
    with pytest.raises(ValueError):
        miner.advance(1)
    assert miner.last_time == 2
