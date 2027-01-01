"""EARTH: one sphere from space down to the roads. Uses a small made-up world,
since CI has no map file."""
import math

import numpy as np
import pytest

import visuals.atlas as atlas_module
import visuals.globe as globe
from _harness import get_sim_display
from arcade import InputState
from visuals.globe import GLOBE_RADIUS, MODES, SPAN, TOUR, Earth, _render_globe


def made_up_world():
    """Color is position: red runs with latitude, green with longitude. One
    road along 10 N and one railroad along 20 E."""
    h, w = 1450, 3600
    lat = np.linspace(255, 0, h)[:, None].repeat(w, 1)
    lon = np.linspace(0, 255, w)[None, :].repeat(h, 0)
    roads, rails = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    roads[750], rails[:, 2000] = 1, 1
    return {
        "bounds": (-60, 85, -180, 180),
        "blue_marble": np.stack([lat, lon, lat * 0], 2).astype(np.uint8),
        "worldcover": np.full((h, w), 30, np.uint8),
        "elevation": np.zeros((h, w), np.int16),
        "nightlights": np.zeros((h, w), np.uint8),
        "roads": roads, "rails": rails,
    }


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    data = made_up_world()
    atlas_module._add_smaller(data, str(tmp_path_factory.mktemp("world")), lambda *a: None)
    return data


@pytest.fixture
def earth(world, monkeypatch):
    monkeypatch.setattr(atlas_module, "_cached_atlas", world)
    return Earth(get_sim_display())


def hold(visual, seconds, **state):
    inp = InputState()
    for name, value in state.items():
        setattr(inp, name, value)
    for _ in range(int(seconds * 30)):
        visual.handle_input(inp)
        visual.update(1 / 30)
    visual.handle_input(InputState())


def test_the_middle_stays_put_at_every_zoom(world):
    """Nothing jumps on the way down: the place in the middle stays there."""
    seen = []
    for span in (136, 60, 20, 8, 7.5):
        fb = _render_globe(world, 40.0, -100.0, "live", SPAN / span).astype(float)
        seen.append(fb[31:33, 31:33, 1].mean() / max(1, fb[31:33, 31:33, 0].mean()))
    assert max(seen) - min(seen) < 0.03


def test_near_the_ground_it_is_a_map_with_north_up(world):
    fb = _render_globe(world, 40.0, -100.0, "satellite", SPAN / 20).astype(int)
    assert fb[0, 32, 0] > fb[63, 32, 0]         # north is at the top
    assert fb[32, 63, 1] > fb[32, 0, 1]         # east is on the right
    assert fb.min(axis=2).shape == (64, 64) and fb.any(axis=2).all()


def test_roads_and_rails_show_only_close_in_and_without_gaps(world):
    def lines(span):
        plain = {k: v for k, v in world.items() if k not in ("roads", "rails")}
        a = _render_globe(world, 10.0, 20.0, "satellite", SPAN / span)
        b = _render_globe(plain, 10.0, 20.0, "satellite", SPAN / span)
        return (a != b).any(axis=2)
    assert not lines(30).any()
    close = lines(3)
    assert close.any(axis=0).all()      # the road crosses every column
    assert close.any(axis=1).all()      # the railroad crosses every row


def test_smaller_copies_are_averages_and_survive_damage(tmp_path):
    rng = np.random.default_rng(3)
    grid = rng.integers(-4000, 4000, (64, 96), dtype=np.int16)
    first = {"elevation": grid}
    atlas_module._add_smaller(first, str(tmp_path), lambda *a: None)
    assert first["elevation_4"][0, 0] == int(np.floor(grid[:4, :4].mean()))
    assert first["elevation_16"].shape == (4, 6)
    (tmp_path / "elevation_4.npy").write_bytes(b"cut short")
    again = {"elevation": grid}
    atlas_module._add_smaller(again, str(tmp_path), lambda *a: None)
    assert np.array_equal(again["elevation_4"], first["elevation_4"])


def test_stick_looks_the_way_it_points(earth):
    earth._auto_rotate = False
    lat, lon = earth._rot_lat, earth._rot_lon
    hold(earth, 0.3, right=True)
    assert earth._rot_lon > lon
    hold(earth, 0.3, up=True)
    assert earth._rot_lat > lat


def test_zoom_goes_all_the_way_in_and_out(earth):
    hold(earth, 7, action_r_held=True, up=True)
    assert earth._span == pytest.approx(0.5)
    earth.draw()
    hold(earth, 9, action_r_held=True, down=True)
    assert earth._radius == globe.MIN_RADIUS
    assert earth._auto_rotate       # a zoom is not a tap


def test_it_holds_still_once_zoomed_in(earth):
    earth._radius = SPAN / 5
    before = earth._rot_lon
    hold(earth, 60)
    assert earth._rot_lon == before and earth._dive is None


def test_left_alone_it_visits_a_city_and_comes_back(earth):
    nearest = 999.0
    for _ in range(60 * 30):
        earth.update(1 / 30)
        if earth._span < nearest:
            nearest = earth._span
            there = (earth._rot_lat, earth._rot_lon)
        if earth._tour_idx == 1 and earth._dive is None:
            break
    name, lat, lon = TOUR[0]
    assert nearest < 4 and math.dist(there, (lat, lon)) < 0.01
    assert earth._radius == pytest.approx(GLOBE_RADIUS)


def test_touching_the_stick_mid_dive_hands_over_on_the_spot(earth):
    while earth._dive is None or earth._dive < globe.DIVE_TIME + 1:
        earth.update(1 / 30)
    span = earth._span
    hold(earth, 0.1, right=True)
    hold(earth, 30)
    assert earth._dive is None and earth._span == span


def test_both_buttons_jump_to_the_far_side_once(earth):
    earth._auto_rotate = False
    lat, lon = earth._rot_lat, earth._rot_lon
    hold(earth, 1, action_l_held=True, action_r_held=True)
    assert earth._rot_lat == pytest.approx(-lat)
    assert abs(earth._rot_lon - lon) == pytest.approx(180)
    assert not earth._auto_rotate   # and that was not a tap either


def test_no_map_file_says_so(monkeypatch):
    monkeypatch.setattr(globe, "load_world", lambda progress: None)
    v = Earth(get_sim_display())
    v.update(1 / 30)
    v.draw()
    assert v.display.get_pixel(3, 24) != (0, 0, 0) or v.display.get_pixel(2, 24) != (0, 0, 0)
