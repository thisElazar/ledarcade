"""EPILEPSY mode against WCAG 2.x's flash thresholds, pixel by pixel."""
import random

import numpy as np
import pytest

import settings
import shell
from _harness import get_sim_display, make_hw_display
from arcade import InputState
from safety import EpilepsyGuard, _box_sums

N = 64
Y, X = np.mgrid[:N, :N]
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


def picture(mask, color=(255, 255, 255)):
    return bytearray((np.asarray(mask)[..., None] * np.array(color)).astype(np.uint8).tobytes())


FULL = np.ones((N, N))
PART = (X < 36) & (Y < 36)
CHECK = (X // 8 + Y // 8) % 2
_noise = np.random.default_rng(1)
FLASHING = {
    "whole panel": lambda t: picture(FULL * ((t // 3) % 2)),
    "part of the panel": lambda t: picture(PART * ((t // 3) % 2)),
    "swapping checkerboard": lambda t: picture((CHECK + t // 3) % 2),
    "gradual": lambda t: picture(FULL * (0.55 + 0.15 * (1 - abs(t % 8 - 4) / 2))),
    "partial red": lambda t: picture(PART * ((t // 3) % 2), (255, 0, 0)),
    "every frame": lambda t: picture(FULL * (t % 2)),
    "static": lambda t: picture(_noise.random((N, N)) > 0.5),
}


@pytest.mark.parametrize("name", FLASHING)
def test_large_flashing_is_limited(name):
    guard, before, after = EpilepsyGuard(), FlashMeter(), FlashMeter()
    for t in range(120):
        fb = FLASHING[name](t)
        before.step(fb)
        guard.process(fb, N * N)
        after.step(fb)
    assert before.worst() > LIMIT
    assert after.worst() <= LIMIT


@pytest.mark.parametrize("name,frame", [
    ("two flashes a second", lambda t: picture(FULL * ((t // 8) % 2))),
    ("one line of scrolling text", lambda t: picture(((X + t) % 3 == 0) & (Y < 5))),
    ("a cut", lambda t: picture(FULL * (t > 20))),
])
def test_everything_else_is_left_alone(name, frame):
    guard = EpilepsyGuard()
    for t in range(90):
        fb = frame(t)
        want = bytes(fb)
        guard.process(fb, N * N)
        assert bytes(fb) == want


def test_fire_and_wave_tank_do_not_strobe_in_any_mode():
    from visuals.fire import Fire
    from visuals.wavetank import MAX_SPEED, PALETTES, _VIEW_MODES, WaveTank
    display = make_hw_display()

    def worst(visual, frames):
        meter = FlashMeter()
        for _ in range(frames):
            visual.update(1 / 30)
            visual.draw()
            meter.step(display._fb)
        return meter.worst()

    random.seed(1)
    for speed in (1.0, 3.0):
        fire = Fire(display)
        fire.speed, fire.flame_height = speed, 1.0
        assert worst(fire, 90) <= LIMIT
    for style in range(len(_VIEW_MODES) * len(PALETTES)):
        tank = WaveTank(display)
        for _ in range(style % 3):              # single source, slits, interference
            button = InputState()
            button.action_l = True
            tank.handle_input(button)
        tank.style_idx, tank.speed = style, MAX_SPEED
        tank._apply_style()
        for _ in range(90):
            tank.update(1 / 30)
        assert worst(tank, 45) <= LIMIT


def test_simon_yellow_blinks_slowly():
    from games.simon import Simon
    game = Simon(get_sim_display())
    game.lit_duration = 1.0
    seen = []
    for frame in range(30):
        game.lit_time = frame / 30
        seen.append(game._lit_color("yellow"))
    assert sum(a != b for a, b in zip(seen, seen[1:])) <= 5


def test_sleep_goes_black_with_epilepsy_mode_on(monkeypatch):
    """The real shell loop, strobing right up to the moment it falls asleep."""
    display = make_hw_display()
    guard = EpilepsyGuard()
    shown = []

    def render():
        fb = bytearray(display._fb)
        guard.process(fb, N * N)
        shown.append(bytes(fb))
    display.render = render

    class Clock:
        now = 1000.0
        def time(self): return self.now
        monotonic = time
        def sleep(self, s): Clock.now += s

    class Stop(BaseException):
        pass

    class Hands:
        quit = False
        polls = 0
        def update(self):
            self.polls += 1
            if self.polls > 2100:           # a minute of menu, then asleep
                raise Stop
            return InputState()
        def cleanup(self): pass

    monkeypatch.setattr(shell, "time", Clock())
    monkeypatch.setattr(settings, "get_sleep_timer", lambda: 1)
    monkeypatch.setattr(shell.update_checker, "start", lambda: None)
    with pytest.raises(Stop):
        shell.run(display, Hands())
    assert max(map(max, shown[:200])) > 0
    assert max(shown[-1]) == 0


def test_the_loom_does_not_strobe_at_any_speed():
    from visuals.weaving import SPEEDS, Weaving
    display = make_hw_display()
    for weave in ("PLAIN", "HEART"):
        for speed in range(2, len(SPEEDS)):
            loom, meter = Weaving(display), FlashMeter()
            while loom.weave["name"] != weave:
                loom._next_weave()
            loom.speed_idx = speed
            for _ in range(60):
                loom.update(1 / 30)
                loom.draw()
                meter.step(display._fb)
            assert meter.worst() <= LIMIT
