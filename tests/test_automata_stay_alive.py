"""Automata that burn down or settle have to start again by themselves."""
import random

import pytest

import settings
from _harness import get_sim_display
from arcade import InputState
from visuals.cyclic import Cyclic
from visuals.cycliclab import CyclicLab, _freezes
from visuals.starwarsca import StarWarsCA


@pytest.fixture
def store(monkeypatch):
    saved = {}
    monkeypatch.setattr(settings, "get", lambda k, d=None: saved.get(k, d))
    monkeypatch.setattr(settings, "set", saved.__setitem__)
    return saved


def test_starwars_restarts_when_only_leftovers_blink(store):
    random.seed(5)
    v = StarWarsCA(get_sim_display())
    # Burn a battle down without the restart, then let it blink a while longer.
    for _ in range(300):
        v._step()
        if v._count_active() < 0.02 * 4096:
            break
    else:
        pytest.fail("this seed never burned down; pick another")
    v.generation = 0
    for _ in range(30 * 10):
        v.update(1 / 30)
        if v._count_active() > 0.2 * 4096:
            return
    pytest.fail(f"still only {v._count_active()} cells active after 10 s")


def test_cyclic_restarts_from_a_still_picture(store):
    store.update(cyclic_lab_states=12, cyclic_lab_threshold=5)
    random.seed(1)
    v = Cyclic(get_sim_display())
    v.grid = [[0] * 64 for _ in range(64)]
    for _ in range(30 * 5):
        v.update(1 / 30)
    assert any(c for row in v.grid for c in row)


def _save(lab):
    lab.confirm_timer = 3.0
    press = InputState()
    press.action_r = True
    lab.handle_input(press)


def test_lab_will_not_save_settings_that_freeze(store):
    lab = CyclicLab(get_sim_display())
    lab.num_states, lab.threshold = 12, 3
    _save(lab)
    assert store == {}
    lab.num_states, lab.threshold = 12, 1
    _save(lab)
    assert store["cyclic_lab_states"] == 12


def test_freeze_map():
    assert not _freezes(12, 1)      # the default
    assert not _freezes(5, 2)
    assert _freezes(12, 2) and _freezes(28, 1) and _freezes(3, 4)


def test_lenia_does_not_flicker_when_everything_dies(store):
    import numpy as np
    from visuals.lenia import Lenia, LeniaLab
    store.update(lenia_lab_mu=0.3, lenia_lab_sigma=0.022)
    for cls in (Lenia, LeniaLab):
        np.random.seed(1)
        v = cls(get_sim_display())
        v.splash_interval = 1e9
        alive, starts = True, 0
        for _ in range(30 * 6):
            v.update(1 / 30)
            now = v.grid.sum() >= 2.0
            starts += now and not alive
            alive = now
        assert starts <= 3, f"{cls.__name__} restarted {starts} times in 6 s"
    before = dict(store)
    v.mu = 0.31
    _save(v)
    assert store == before


def test_earth_turns_on_its_poles():
    import numpy as np
    from visuals.globe import _render_globe
    # A map whose color is its latitude: the middle must not change with a spin.
    lat = np.linspace(255, 0, 180).astype(np.uint8)
    earth = {"bounds": (-90, 90, -180, 180),
             "blue_marble": np.repeat(np.repeat(lat[:, None, None], 360, 1), 3, 2)}
    seen = {tuple(_render_globe(earth, 30.0, lon, "satellite")[32, 32]) for lon in range(-180, 180, 45)}
    south = _render_globe(earth, -30.0, 0.0, "satellite")[32, 32]
    assert len(seen) == 1
    assert seen.pop()[0] > south[0]
