"""FLUID PLAY promised colored dye and TWISTER a twisting column; for a long
time neither was on the panel. These hold them to it."""
import math
import random

import numpy as np
import pytest

from _harness import get_sim_display
from arcade import InputState
from visuals.fluid import FluidPlay
from visuals.twister import RADIUS, SHAPES, Twister


def pixels(display):
    return np.array([[display.get_pixel(x, y) for x in range(64)] for y in range(64)])


def stir(v, seconds, **held):
    press = InputState()
    for key in held:
        setattr(press, key, True)
    for _ in range(int(seconds * 30)):
        v.handle_input(press)
        v.update(1 / 30)


def test_dye_is_what_you_see_first_and_it_trails_the_cursor():
    v = FluidPlay(get_sim_display())
    v.idle_timer = 0.0      # no drops of its own yet
    v.draw()
    assert v._VIZ_MODES[v.viz_mode][0] == 'dye'
    assert np.count_nonzero(pixels(v.display).sum(axis=2)) == 1     # just the cursor
    stir(v, 0.6, right=True)
    v.draw()
    lit = pixels(v.display).max(axis=2) > 60
    assert lit.sum() > 60
    assert lit[:, 32:].sum() > lit[:, :32].sum()


def test_dye_comes_in_different_colors():
    v = FluidPlay(get_sim_display())
    hues = []
    for at in range(5):
        v.hue_idx = float(at)
        hues.append(tuple(v._dye_color()))
    assert len(set(hues)) == 5


def test_the_fluid_carries_dye_past_where_it_was_laid():
    random.seed(1)
    v = FluidPlay(get_sim_display())
    v.idle_timer = 0.0
    stir(v, 0.5, right=True)
    v.idle_timer = -100.0
    _, xs, _ = np.nonzero(v.dye > 40)
    reach = xs.max()
    stir(v, 1.5)
    _, xs, _ = np.nonzero(v.dye > 40)
    assert xs.max() > reach + 2


def test_dye_never_overfills():
    v = FluidPlay(get_sim_display())
    stir(v, 6, right=True, down=True)       # pinned in a corner
    assert 0 <= v.dye.min() and v.dye.max() <= 256


def test_left_alone_it_pours_its_own_dye():
    random.seed(2)
    v = FluidPlay(get_sim_display())
    stir(v, 4)
    assert (v.dye.max(axis=0) > 40).sum() > 50


@pytest.mark.parametrize("shape", range(3), ids=[s[0] for s in SHAPES])
def test_column_is_solid_and_stands_clear_of_the_edges(shape):
    v = Twister(get_sim_display())
    v.shape = shape
    for v.time in (0.0, 3.3, 7.9, 20.0):
        v.draw()
        lit = pixels(v.display).max(axis=2) > 0
        for row in lit:
            xs = np.nonzero(row)[0]
            assert len(xs) >= RADIUS * 1.2
            assert xs[-1] - xs[0] + 1 == len(xs)        # no gaps
            assert xs[0] >= 32 - RADIUS - 1 and xs[-1] <= 32 + RADIUS + 1


def test_only_near_faces_are_drawn():
    v = Twister(get_sim_display())
    for angle in (0.1, 1.0, 2.5, 4.0):
        assert len({bar // 2 for _, _, bar, _ in v._slice(angle, 4, 8)}) == 2
        pieces = sorted(v._slice(angle, 0, 4))
        assert math.isclose(pieces[0][0], -RADIUS) and math.isclose(pieces[-1][1], RADIUS)
        for a, b in zip(pieces, pieces[1:]):
            assert math.isclose(a[1], b[0], abs_tol=1e-6)


def test_it_winds_both_ways():
    v = Twister(get_sim_display())
    wound = []
    for v.time in np.arange(0, 15, 0.25):
        wound.append(v._angle(63) - v._angle(0))
    assert max(wound) > 2 and min(wound) < -2


def test_button_goes_through_the_columns():
    v = Twister(get_sim_display())
    press = InputState()
    press.action_l = True
    seen = []
    for _ in SHAPES:
        v.handle_input(press)
        seen.append(v.shape)
    assert sorted(seen) == [0, 1, 2]
