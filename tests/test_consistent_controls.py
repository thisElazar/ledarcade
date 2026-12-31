"""The shared controls behave alike everywhere, on the cabinet and in the browser."""
import re

import pytest

import settings
from _harness import EMULATOR_HTML, ROOT, get_sim_display
from tools.controls_vocab import class_source
from arcade import InputState
from games import ALL_GAMES
from visuals import ALL_VISUALS, Visual
from visuals.lava import Lava
from visuals.dvd import DVD


def hold(visual, direction, frames):
    for i in range(frames):
        inp = InputState()
        setattr(inp, direction, True)
        setattr(inp, direction + "_pressed", i == 0)
        visual.handle_input(inp)
    visual.handle_input(InputState())


def test_a_tap_is_one_step_and_a_hold_repeats():
    v = Lava(get_sim_display())
    hold(v, "right", 3)                 # a 0.1 s tap
    assert v.speed == 1.1
    hold(v, "right", 30)                # a second: once, then 0.4 s, then repeats
    assert 1.4 <= v.speed <= 1.8
    hold(v, "left", 600)
    assert v.speed == 0.2               # stops, does not wrap


def test_speed_is_shown_against_normal_for_two_seconds():
    v = DVD(get_sim_display())
    hold(v, "right", 1)
    assert v._label_text == "SPEED 1.2X"
    for _ in range(60):
        assert v._label_frames > 0
        v.draw()
    assert v._label_frames == 0


def _uses(cls, text):
    module = cls.__module__.replace(".", "/") + ".py"
    return text in class_source(cls.__name__, module)


@pytest.mark.parametrize("cls", [c for c in ALL_VISUALS
                                 if _uses(c, "speed_input(") or _uses(c, "show_label(")],
                         ids=lambda c: c.__name__)
def test_whoever_sets_a_label_draws_it(cls, monkeypatch):
    monkeypatch.setattr(settings, "set", lambda k, v: None)
    v = cls(get_sim_display())
    v.show_label("X")
    v.draw()
    assert v._label_frames == v.LABEL_FRAMES - 1


def test_the_browser_copy_matches():
    """The emulator carries its own Visual; these methods must stay the same."""
    def shared(path, end):
        text = open(path).read()
        start = text.index("    # Shared controls:")
        return text[start:text.index(end, start)].strip()
    assert (shared(f"{ROOT}/visuals/__init__.py", "    def close(self):")
            == shared(EMULATOR_HTML, "# --- sys.modules"))


LEVELLED = [g for g in ALL_GAMES if not hasattr(g, "games") and g.__name__ in {
    "Invaders", "Asteroids", "Frogger", "PacMan", "MsPacMan", "Galaga", "Defender",
    "Centipede", "DigDug", "LodeRunner", "DonkeyKong", "Arkanoid"}]


@pytest.mark.parametrize("cls", LEVELLED, ids=lambda c: c.__name__)
def test_final_screen_names_the_level(cls):
    game = cls(get_sim_display())
    game.reset()
    assert re.fullmatch(r"(LEVEL|WAVE|ROUND):1", game.game_over_stat())


def test_every_levelled_game_was_found():
    assert len(LEVELLED) == 12


@pytest.mark.parametrize("name", ["Breakout", "Invaders", "Frogger", "Asteroids", "Arkanoid"])
def test_last_life_shows_no_spares(name):
    cls = next(g for g in ALL_GAMES if g.__name__ == name)
    display = get_sim_display()
    game = cls(display)
    game.score = 0

    def top():
        game.draw()
        return [display.get_pixel(x, y) for y in range(6) for x in range(38, 64)]
    game.lives = 0
    none = top()
    game.lives = 1
    assert top() == none
