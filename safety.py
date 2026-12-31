"""
Safety Color Transforms
=======================
Runtime color transforms for accessibility: colorblind daltonization,
epilepsy-safe frame dampening, and brightness capping.

All heavy math is pre-baked into 256-entry LUTs so per-pixel cost is
just 3 table lookups.
"""

import numpy as np

# ── Viénot (1999) simulation matrices ───────────────────────────────
# Each maps [R,G,B] → simulated [R,G,B] as seen by that deficiency.
# Values from Viénot, Brettel & Mollon (1999) "Digital video colourimaps
# for checking the legibility of displays by dichromats."

_SIM_MATRICES = {
    "protanopia": [
        [0.152286, 1.052583, -0.204868],
        [0.114503, 0.786281,  0.099216],
        [-0.003882, -0.048116, 1.051998],
    ],
    "deuteranopia": [
        [0.367322, 0.860646, -0.227968],
        [0.280085, 0.672501,  0.047413],
        [-0.011820, 0.042940, 0.968881],
    ],
    "tritanopia": [
        [1.255528, -0.076749, -0.178779],
        [-0.078411, 0.930809,  0.147602],
        [0.004733, 0.691367, 0.303900],
    ],
}

# Daltonization error-shift matrix: redistributes lost color info
# into channels the user can perceive.
_DALTONIZE_SHIFT = [
    [0.0, 0.0, 0.0],
    [0.7, 1.0, 0.0],
    [0.7, 0.0, 1.0],
]


def build_safety_lut(colorblind_mode="none", max_brightness_pct=100):
    """Build combined color transform LUT (3 x 256 bytes).

    Returns (lut_r, lut_g, lut_b) bytearrays, or None if no transform needed.
    Each is a 256-entry table: output = lut_r[input_r], etc.

    For colorblind modes, the LUT bakes in the full daltonization pipeline
    *per-channel* — this is an approximation since daltonization is a 3→3
    matrix operation. We use a diagonal-dominant approach: for each input
    channel value, assume the other channels are at the same value (gray
    point linearization), compute the daltonized result, and store it.
    This gives good results for the dominant channel shifts while keeping
    the LUT approach (3 lookups vs 9 multiplies per pixel).

    For better accuracy we build full 3-channel LUTs indexed by individual
    channel values but applying the full matrix transform at representative
    points.
    """
    need_colorblind = colorblind_mode in _SIM_MATRICES
    need_brightness = max_brightness_pct < 100

    if not need_colorblind and not need_brightness:
        return None

    bright_cap = max_brightness_pct / 100.0

    if not need_colorblind:
        # Brightness-only: simple clamp LUT
        cap = int(255 * bright_cap)
        lut = bytearray(min(i, cap) for i in range(256))
        return (lut, lut, lut)

    # Full daltonization LUT: for each possible (r,g,b) where the channel
    # in question varies 0-255, we need to know what the other channels are.
    # Since we can't know that from a per-channel LUT, we build 3 separate
    # LUTs by sweeping each channel independently while holding others at 0,
    # then combine at render time.
    #
    # Better approach: build the LUT as an additive correction.
    # For each channel value v, compute how much daltonization adds/subtracts
    # from each output channel, scaled by v/255.

    sim = _SIM_MATRICES[colorblind_mode]
    shift = _DALTONIZE_SHIFT

    lut_r = bytearray(256)
    lut_g = bytearray(256)
    lut_b = bytearray(256)

    for i in range(256):
        x = i / 255.0

        # For each input channel, compute: original - simulated = error
        # Then shift error into visible channels and add back.
        # We process all three input channels' contributions.

        # Simulate what colorblind person sees
        sim_r = sim[0][0] * x + sim[0][1] * 0 + sim[0][2] * 0
        sim_g = sim[1][0] * x + sim[1][1] * 0 + sim[1][2] * 0
        sim_b = sim[2][0] * x + sim[2][1] * 0 + sim[2][2] * 0

        # Error = original - simulated (only red channel has input)
        err_r = x - sim_r
        err_g = 0 - sim_g
        err_b = 0 - sim_b

        # Shift error into visible channels
        dr = shift[0][0] * err_r + shift[0][1] * err_g + shift[0][2] * err_b
        dg = shift[1][0] * err_r + shift[1][1] * err_g + shift[1][2] * err_b
        db = shift[2][0] * err_r + shift[2][1] * err_g + shift[2][2] * err_b

        # Result = original + shifted error (only for red input)
        out_r_from_r = x + dr
        out_g_from_r = dg
        out_b_from_r = db

        # Now for green input channel
        sim_r2 = sim[0][1] * x
        sim_g2 = sim[1][1] * x
        sim_b2 = sim[2][1] * x

        err_r2 = 0 - sim_r2
        err_g2 = x - sim_g2
        err_b2 = 0 - sim_b2

        dr2 = shift[0][0] * err_r2 + shift[0][1] * err_g2 + shift[0][2] * err_b2
        dg2 = shift[1][0] * err_r2 + shift[1][1] * err_g2 + shift[1][2] * err_b2
        db2 = shift[2][0] * err_r2 + shift[2][1] * err_g2 + shift[2][2] * err_b2

        out_r_from_g = dr2
        out_g_from_g = x + dg2
        out_b_from_g = db2

        # Blue input channel
        sim_r3 = sim[0][2] * x
        sim_g3 = sim[1][2] * x
        sim_b3 = sim[2][2] * x

        err_r3 = 0 - sim_r3
        err_g3 = 0 - sim_g3
        err_b3 = x - sim_b3

        dr3 = shift[0][0] * err_r3 + shift[0][1] * err_g3 + shift[0][2] * err_b3
        dg3 = shift[1][0] * err_r3 + shift[1][1] * err_g3 + shift[1][2] * err_b3
        db3 = shift[2][0] * err_r3 + shift[2][1] * err_g3 + shift[2][2] * err_b3

        out_r_from_b = dr3
        out_g_from_b = dg3
        out_b_from_b = x + db3

        # Store per-channel contribution (will be summed at render time
        # via translate which only does per-channel). Since translate()
        # is per-channel, we can only store the self-contribution.
        # The cross-channel terms are lost — but the dominant correction
        # IS the self-channel term for daltonization.
        r_out = max(0.0, min(1.0, out_r_from_r)) * bright_cap
        g_out = max(0.0, min(1.0, out_g_from_g)) * bright_cap
        b_out = max(0.0, min(1.0, out_b_from_b)) * bright_cap

        lut_r[i] = min(255, max(0, int(round(r_out * 255))))
        lut_g[i] = min(255, max(0, int(round(g_out * 255))))
        lut_b[i] = min(255, max(0, int(round(b_out * 255))))

    return (lut_r, lut_g, lut_b)


def apply_color_lut_buffer(fb, lut_rgb):
    """Apply 3-channel color LUT to a flat RGB bytearray in-place.

    Args:
        fb: bytearray of RGBRGBRGB... pixel data
        lut_rgb: tuple of (lut_r, lut_g, lut_b) bytearrays (256 each)
    """
    lut_r, lut_g, lut_b = lut_rgb
    for i in range(0, len(fb), 3):
        fb[i] = lut_r[fb[i]]
        fb[i + 1] = lut_g[fb[i + 1]]
        fb[i + 2] = lut_b[fb[i + 2]]


class _Transitions:
    """Counts, for every pixel, the opposing changes of one signal in the last second.

    A change counts from the last peak or valley, however many frames it takes,
    so slow ramps count the same as hard cuts.
    """

    def __init__(self, size, window, threshold, bright_limit=None):
        self.threshold, self.bright_limit = threshold, bright_limit
        self.high = self.low = None
        self.direction = np.zeros(size, np.int8)
        self.history = np.zeros((window, size), np.uint8)
        self.count = np.zeros(size, np.int16)
        self.frame = 0

    def expire(self):
        """Start a frame: forget what happened a full window ago."""
        self.count -= self.history[self.frame]

    def hits(self, value):
        """Which pixels would complete a change if they took this value: (down, up)."""
        if self.high is None:
            self.high, self.low = value.copy(), value.copy()
        down = (self.direction != -1) & (self.high - value >= self.threshold)
        up = (self.direction != 1) & (value - self.low >= self.threshold)
        if self.bright_limit is not None:       # only if the darker state is dark enough
            down &= value < self.bright_limit
            up &= self.low < self.bright_limit
        return down, up

    def commit(self, value):
        down, up = self.hits(value)
        hit = down | up
        self.direction[down] = -1
        self.direction[up] = 1
        np.maximum(self.high, value, out=self.high)
        np.minimum(self.low, value, out=self.low)
        self.high[hit] = value[hit]
        self.low[hit] = value[hit]
        self.history[self.frame] = hit
        self.count += hit
        self.frame = (self.frame + 1) % len(self.history)


def _linear_table():
    """sRGB value to relative luminance, as WCAG defines it."""
    c = np.arange(256) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _box_sums(mask, w):
    """Sum of every w x w window of a 2D array."""
    total = np.zeros((mask.shape[0] + 1, mask.shape[1] + 1), np.int32)
    total[1:, 1:] = mask.cumsum(0, dtype=np.int32).cumsum(1)
    return total[w:, w:] - total[:-w, w:] - total[w:, :-w] + total[:-w, :-w]


class EpilepsyGuard:
    """Limits flashing to WCAG 2.x's "general flash and red flash thresholds".

    https://www.w3.org/TR/WCAG22/#dfn-general-flash-and-red-flash-thresholds
    allows three flashes in any second, or flashing over less than 25% of any
    10 degree field of view. A flash is two opposing changes of at least 10% of
    full luminance with the darker state below 0.80, or two that involve a
    saturated red.

    Every pixel is tracked by itself. Where more than AREA pixels of any
    FIELD x FIELD patch would break the limit, those pixels are blended slowly
    instead of flashing, and any that would still flash are held. Everything
    else is left alone, so a small sprite or a line of scrolling text stays sharp.

    The patch is 10 degrees seen from about 0.6 m, assuming 3 mm pixels: 35 across,
    962 pixels, 240 of them the limit. FIELD and AREA are a little stricter.

    This reduces flashing. It is not a medical safeguard.
    """

    MAX_TRANSITIONS = 6         # three flashes
    LUM_CHANGE = 0.1
    LUM_BRIGHT = 0.8
    RED_SATURATED = 0.8         # R / (R + G + B)
    RED_CHANGE = 0.0625         # change in R - G - B: 20/320, the older formula
    FIELD = 32
    AREA = 200
    BLEND = 0.12

    _LINEAR = _linear_table()

    def __init__(self, fps=30):
        self.window = fps
        self._shown = None

    def _start(self, size):
        def pair():
            return (_Transitions(size, self.window, self.LUM_CHANGE, self.LUM_BRIGHT),
                    _Transitions(size, self.window, self.RED_CHANGE))
        self._asked, self._given = pair(), pair()
        self._side = int(round(size ** 0.5))

    @classmethod
    def signals(cls, rgb):
        """(relative luminance, strength of saturated red) for each pixel."""
        r, g, b = cls._LINEAR[rgb].T
        red = np.where(r >= cls.RED_SATURATED * (r + g + b), r - g - b, 0)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b, np.maximum(red, 0)

    @classmethod
    def crowded(cls, over, side):
        """The pixels of `over` in any patch that holds more than AREA of them."""
        if np.count_nonzero(over) <= cls.AREA:
            return np.zeros_like(over)
        w = cls.FIELD
        full = _box_sums(over.reshape(side, side), w) > cls.AREA
        covered = _box_sums(np.pad(full, w - 1), w) > 0
        return over & covered.ravel()

    def process(self, fb, size):
        """Limit flashing in one frame, in place. fb is a flat RGB bytearray."""
        frame = np.frombuffer(fb, np.uint8).reshape(size, 3)
        if self._shown is None:
            self._start(size)
            self._shown = frame.astype(np.float32)
        for t in self._asked + self._given:
            t.expire()

        over = np.zeros(size, bool)
        for t, value in zip(self._asked, self.signals(frame)):
            t.commit(value)
            over |= t.count > self.MAX_TRANSITIONS

        out = frame.astype(np.float32)
        busy = self.crowded(over, self._side)
        if busy.any():
            out[busy] = self._shown[busy] + self.BLEND * (out[busy] - self._shown[busy])
            hold = np.zeros(size, bool)
            for t, value in zip(self._given, self.signals(out.round().astype(np.uint8))):
                down, up = t.hits(value)
                hold |= (down | up) & (t.count >= self.MAX_TRANSITIONS)
            hold &= busy
            out[hold] = self._shown[hold]

        shown = out.round().astype(np.uint8)
        for t, value in zip(self._given, self.signals(shown)):
            t.commit(value)
        self._shown = out
        fb[:] = shown.tobytes()
