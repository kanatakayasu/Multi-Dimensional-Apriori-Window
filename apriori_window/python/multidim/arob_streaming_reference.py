"""Independent, direct-count reference for the AROB closed-window stream.

One push supplies the complete item set at the next timestamp, including empty
slots. Unlike the Rust implementation this enumerates all item subsets and every
window start, without Apriori pruning or Scan Stride Skipping.
"""
from itertools import combinations

COORD_LIMIT = (2**63 - 1) // 4


def dense_components(events, window, threshold, first, last, max_length=None):
    items = sorted(set().union(*events)) if events else []
    result = {}
    for size in range(1, min(len(items), max_length or len(items)) + 1):
        for pattern in combinations(items, size):
            required = set(pattern)
            blocks = []
            for left in range(first, last + 1):
                count = sum(required <= event for event in events[left:left + window + 1])
                if count >= threshold:
                    if blocks and blocks[-1][1] + 1 == left:
                        blocks[-1][1] = left
                    else:
                        blocks.append([left, left])
            if blocks:
                result[pattern] = blocks
    return result


def batch_reference(events, window, threshold, max_length=None):
    events = [set(event) for event in events]
    return {p: [(a, b + window) for a, b in blocks]
            for p, blocks in dense_components(events, window, threshold,
                                               0, len(events) - 1, max_length).items()}


class ArobStreamMiner:
    def __init__(self, window, threshold, max_length=None):
        if not 1 <= window <= COORD_LIMIT or threshold < 1 or (
                max_length is not None and max_length < 1):
            raise ValueError("invalid window, threshold, or maximum pattern length")
        self.window, self.threshold, self.max_length = window, threshold, max_length
        self.buffer = []
        self.received = 0
        self.next_left = 0
        self.pending = {}
        self.finished = False

    def push(self, event):
        if self.finished or self.received >= COORD_LIMIT:
            raise ValueError("finished stream or timestamp limit exceeded")
        self.buffer.append(set(event))
        self.received += 1

    def scan(self):
        if self.finished:
            raise ValueError("stream has finished")
        return self._scan(self.received - 1 - self.window, False)

    def finish(self):
        if self.finished:
            return []
        output = self._scan(self.received - 1, True)
        self.finished = True
        self.buffer.clear()
        return output

    def _scan(self, last, eof):
        if last < self.next_left:
            return []
        blocks = dense_components(self.buffer, self.window, self.threshold, 0,
                                  last - self.next_left, self.max_length)
        output = []

        def emit(pattern, block):
            a, b = block
            end = b + self.window
            output.append(dict(pattern=list(pattern), start=a, end=end,
                               emitted_at=self.received - 1,
                               end_of_stream=eof and end + 1 > self.received - 1))

        for pattern in sorted(self.pending.keys() | blocks.keys()):
            current = self.pending.pop(pattern, None)
            for a, b in blocks.get(pattern, []):
                a, b = a + self.next_left, b + self.next_left
                if current is not None and current[1] + 1 == a:
                    current = (current[0], b)
                else:
                    if current is not None:
                        emit(pattern, current)
                    current = (a, b)
            if current is not None:
                if current[1] < last or eof:
                    emit(pattern, current)
                else:
                    self.pending[pattern] = current
        discard = last + 1 - self.next_left
        del self.buffer[:discard]
        self.next_left = last + 1
        return output
