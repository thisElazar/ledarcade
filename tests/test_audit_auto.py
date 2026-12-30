"""Behaviour checks for the automata, digital, title and utility visuals."""
import random

import pytest

import catalog
import settings
from arcade import InputState
from tests._harness import get_sim_display
from visuals import ALL_VISUALS


def _pixels(visual):
    d = visual.display
    visual.draw()
    return [d.get_pixel(x, y) for y in range(64) for x in range(64)]


def _texts(visual, monkeypatch):
    out = []
    monkeypatch.setattr(visual.display, "draw_text_small",
                        lambda x, y, text, color: out.append((x, y, text)))
    visual.draw()
    return out


def test_music_mix_holds_every_listed_music_visual():
    from visuals.slideshow import MusicMix
    mix = MusicMix(get_sim_display())
    listed = {v for v in ALL_VISUALS
              if v.category == "music" and catalog.listed_now(v)}
    assert set(mix._get_visual_classes()) == listed


def test_music_mix_children_run_as_slides():
    from visuals.slideshow import MusicMix
    mix = MusicMix(get_sim_display())
    mix.reset()
    total = len(mix._get_visual_classes())
    seen = {type(mix._child)}
    for _ in range(total - 1):
        for _ in range(5):
            mix.update(1 / 30)
            mix.draw()
        mix._advance()
        seen.add(type(mix._child))
    assert len(seen) == total


@pytest.mark.parametrize("rule_idx", range(7))
def test_life_names_a_rule_that_is_not_conways(rule_idx, monkeypatch):
    from visuals import life, lifelab
    monkeypatch.setattr(settings, "get", lambda k, d=None:
                        rule_idx if k == "life_lab_rule" else d)
    assert life._RULES == lifelab._RULES
    v = life.Life(get_sim_display())
    v.reset()
    names = [t for _, _, t in _texts(v, monkeypatch)]
    assert names == ([] if rule_idx == 0 else [lifelab._RULES[rule_idx][0]])


@pytest.mark.parametrize("model,shown", [
    ("Raspberry Pi 3 Model B Plus Rev 1.3\0", "PI 3 B+"),
    ("Raspberry Pi Zero 2 W Rev 1.0\0", "PI ZERO 2 W"),
    ("Raspberry Pi 3 Model B Rev 1.2\0", "PI 3 B"),
    ("Some Other Board\0", ""),
])
def test_about_reads_the_board_model(tmp_path, model, shown):
    from visuals.about import pi_model
    f = tmp_path / "model"
    f.write_text(model)
    assert pi_model(str(f)) == shown


def test_about_does_not_guess_a_model(tmp_path):
    from visuals.about import pi_model
    assert pi_model(str(tmp_path / "absent")) == ""


def test_c64_screen_is_darker_than_its_border():
    from visuals.wondercabinet import WonderC64
    v = WonderC64(get_sim_display())
    v.reset()
    px = _pixels(v)
    border, screen = px[0], px[62 * 64 // 2 + 40]
    assert sum(border) > sum(screen)


def test_timer_text_fits_the_panel(monkeypatch):
    from visuals.timers import Timers
    v = Timers(get_sim_display())
    v.reset()
    for i in range(len(v.PARAMS)):
        v.selected = i
        for x, y, text in _texts(v, monkeypatch):
            assert y + 5 <= 64, text
            assert x + 4 * len(text) - 1 <= 64, text


def test_credits_roll_lists_no_visual_under_two_names():
    from visuals.credits import Credits
    v = Credits(get_sim_display())
    v.reset()
    lines = [t for t, _ in v.lines]
    demo = lines[lines.index("- DEMOSCENE -"):lines.index("- COLLECTIONS -")]
    by_name = {c.name: c for c in ALL_VISUALS}
    assert "COPPERBARS" not in demo
    for text in demo:
        if text in by_name:
            assert by_name[text].category != "automata", text


def test_gyre_turns_counter_clockwise(monkeypatch):
    """A blob due east of the centre moves up the screen."""
    from visuals.gyre import Gyre
    monkeypatch.setattr(random, "random", lambda: 1.0)   # no injected blobs
    v = Gyre(get_sim_display())
    v.reset()
    v.grid = [[0] * 64 for _ in range(64)]
    v.grid[20][50] = 255
    v.step_ca()
    best = max((v.grid[y][x], y, x) for y in range(64) for x in range(64))
    assert best[1:] == (19, 49)


def _settle(pattern, limit):
    from visuals import lifelab
    v = lifelab.LifeLab(get_sim_display())
    v.reset()
    v.rule_idx = 0
    v.pattern_idx = [n for n, _ in lifelab._PATTERNS].index(pattern)
    v._seed()
    seen = {}
    while v.generation < limit:
        key = bytes(v.grid)
        if key in seen:
            return seen[key]
        seen[key] = v.generation
        v._step()
    return None


def test_r_pentomino_settles_on_the_wrapped_grid():
    assert _settle("R-PENTOMINO", 1100) == 795
