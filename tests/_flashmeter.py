"""Measures large flashes against WCAG 2.x. Used by the tests and tools/check_mod.py."""
import numpy as np

from safety import EpilepsyGuard, _box_sums

N = 64
LIMIT = 240         # 25% of a 10 degree field, in pixels, from about 0.6 m


class FlashMeter:
    """The most pixels of any 32x32 patch that flash more than 3 times in a second.

    Counts peaks and valleys itself, a pixel's whole second at a time, so it does
    not share the guard's bookkeeping.
    """

    def __init__(self):
        self.frames = []

    def step(self, fb):
        self.frames.append(np.frombuffer(bytes(fb), np.uint8).reshape(N * N, 3))

    @staticmethod
    def flashes(values, change):
        low = high = values[0]
        rising, falling = np.zeros(N * N, bool), np.zeros(N * N, bool)
        count = np.zeros(N * N, int)
        for v in values[1:]:
            low, high = np.minimum(low, v), np.maximum(high, v)
            up = (v - low >= change) & ~rising & (low < 0.8)
            down = (high - v >= change) & ~falling & (v < 0.8)
            count += up | down
            rising, falling = (rising | up) & ~down, (falling | down) & ~up
            low, high = np.where(up | down, v, low), np.where(up | down, v, high)
        return count // 2

    def worst(self):
        signals = [EpilepsyGuard.signals(f) for f in self.frames]
        worst = 0
        for start in range(0, max(1, len(signals) - 29), 5):
            second = signals[start:start + 30]
            for i, change in ((0, 0.1), (1, 0.0625)):
                over = self.flashes([s[i] for s in second], change) > 3
                worst = max(worst, int(_box_sums(over.reshape(N, N), 32).max()))
        return worst
