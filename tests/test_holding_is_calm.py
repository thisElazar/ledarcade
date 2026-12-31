"""Holding the joystick must not race through whole-screen changes.

PLASMA read the held state instead of the press, so holding Up swapped the
full-screen palette on every frame: a strobe at 30 changes a second.
"""
import re

import pytest

import settings
from _harness import get_sim_display
from arcade import InputState
from visuals import ALL_VISUALS

SELECTOR = re.compile(r"(^|_)(idx|index|mode|scheme|preset|palette)$")
FRAMES = 60             # two seconds
MOST = 15               # the menu's own key repeat stays under this


@pytest.mark.parametrize("cls", ALL_VISUALS, ids=lambda c: c.__name__)
def test_holding_a_direction(cls, monkeypatch):
    monkeypatch.setattr(settings, "set", lambda k, v: None)
    visual = cls(get_sim_display())
    names = [n for n, v in vars(visual).items() if SELECTOR.search(n) and isinstance(v, (int, str))]
    if not names:
        pytest.skip("nothing to select")
    for direction in ("up", "down", "left", "right"):
        before, changes = {n: getattr(visual, n) for n in names}, dict.fromkeys(names, 0)
        for frame in range(FRAMES):
            inp = InputState()
            setattr(inp, direction, True)
            setattr(inp, direction + "_pressed", frame == 0)
            visual.handle_input(inp)
            for n in names:
                now = getattr(visual, n)
                changes[n] += now != before[n]
                before[n] = now
        racing = {n: c for n, c in changes.items() if c > MOST}
        assert not racing, f"holding {direction} changed {racing} times in 2 s"
