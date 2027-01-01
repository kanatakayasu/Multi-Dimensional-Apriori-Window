"""Small, exhaustive reference for the multidimensional streaming protocol.

Coordinates are already discretized. Window values count bins, as in MdNDParams.
This is a correctness prototype, not the implementation used for benchmarks.
"""

from itertools import combinations, product


def dense_blocks(events, windows, threshold, first, last, max_length=None):
    """Return dense-left components keyed by (pattern, spatial origin)."""
    items = sorted({item for _, basket in events for item in basket})
    origins = set()
    for coords, _ in events:
        origins.update(product(*(range(max(0, c - w + 1), c + 1)
                                 for c, w in zip(coords[1:], windows[1:]))))
    result = {}
    for k in range(1, min(max_length or len(items), len(items)) + 1):
        for pattern in combinations(items, k):
            for origin in sorted(origins):
                blocks = []
                for left in range(first, last + 1):
                    count = sum(
                        set(pattern) <= set(basket)
                        and left <= coords[0] < left + windows[0]
                        and all(s <= c < s + w for s, c, w in
                                zip(origin, coords[1:], windows[1:]))
                        for coords, basket in events
                    )
                    if count >= threshold:
                        if blocks and blocks[-1][1] + 1 == left:
                            blocks[-1] = (blocks[-1][0], left)
                        else:
                            blocks.append((left, left))
                if blocks:
                    result[pattern, origin] = blocks
    return result


class StreamMiner:
    def __init__(self, windows, threshold, max_length=None):
        if (not windows or windows[0] < 2 or any(w < 1 for w in windows)
                or threshold < 1 or (max_length is not None and max_length < 1)):
            raise ValueError("invalid parameters")
        self.windows = tuple(windows)
        self.threshold = threshold
        self.max_length = max_length
        self.events = []
        self.open = {}
        self.next_left = 0
        self.last_time = None
        self.watermark = None
        self.finished = False

    def push(self, coords, basket):
        if (self.finished or len(coords) != len(self.windows)
                or any(not isinstance(c, int) or c < 0 for c in coords)
                or (self.last_time is not None and coords[0] < self.last_time)
                or (self.watermark is not None and coords[0] <= self.watermark)):
            raise ValueError("invalid or late event")
        self.events.append((tuple(coords), tuple(basket)))
        self.last_time = coords[0]

    def advance(self, watermark):
        if (self.finished or watermark < 0
                or (self.watermark is not None and watermark < self.watermark)
                or (self.last_time is not None and watermark < self.last_time)):
            raise ValueError("invalid watermark")
        self.watermark = watermark
        return self._scan(watermark - self.windows[0] + 1, watermark, False)

    def finish(self):
        if self.finished:
            return []
        output = self._scan(max(self.last_time or 0, self.next_left - 1),
                            max(self.last_time or 0, self.watermark or 0), True)
        self.finished = True
        self.events.clear()
        return output

    def _scan(self, last, emitted_at, eof):
        output = []
        blocks = dense_blocks(self.events, self.windows, self.threshold,
                              self.next_left, last, self.max_length)
        for key in sorted(self.open.keys() | blocks.keys()):
            current = self.open.pop(key, None)
            for start, end in blocks.get(key, []):
                if current is not None and start == current[1] + 1:
                    current = current[0], end
                else:
                    if current is not None:
                        output.append((*key, current[0], current[1] + self.windows[0] - 1,
                                       emitted_at, eof))
                    current = start, end
            if current is not None:
                if current[1] < last or eof:
                    output.append((*key, current[0], current[1] + self.windows[0] - 1,
                                   emitted_at, eof))
                else:
                    self.open[key] = current
        self.next_left = max(self.next_left, last + 1)
        self.events = [(c, b) for c, b in self.events if c[0] >= self.next_left]
        return output
