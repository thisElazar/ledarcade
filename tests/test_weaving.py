"""WEAVING's drafts must be the structures their names claim, and the loom must
weave them row by row."""
import pytest

from arcade import InputState
from visuals.weaving import (
    BEAM_Y, CARD_H, CLOTH_TOP, CLOTH_X, HOLE_LIT, PICTURE_ROWS, SCHEMES, TOTAL_ROWS, WEAVES,
    Weaving)
from _harness import get_sim_display, make_input

DRAFTS = {w['name']: w['draft'] for w in WEAVES}


def column(draft, end):
    return [row[end % len(row)] for row in draft]


@pytest.mark.parametrize("name", DRAFTS)
def test_every_thread_interlaces(name):
    """A thread that never crosses over is not held in the cloth."""
    draft = DRAFTS[name]
    assert len({len(r) for r in draft}) == 1
    for line in draft + [column(draft, e) for e in range(len(draft[0]))]:
        assert len(set(line)) == 2


@pytest.mark.parametrize("name,ends,picks", [
    ("PLAIN", 2, 2), ("BASKET", 4, 4), ("WARP RIB", 2, 4), ("TWILL", 4, 4),
    ("DENIM", 4, 4), ("SATIN", 5, 5), ("SATEEN", 5, 5)])
def test_repeat_size(name, ends, picks):
    assert (len(DRAFTS[name][0]), len(DRAFTS[name])) == (ends, picks)


@pytest.mark.parametrize("name,over", [("TWILL", 2), ("HOUNDSTOOTH", 2), ("DENIM", 3)])
def test_twills_step_one_end_per_pick(name, over):
    draft = DRAFTS[name]
    for pick, row in enumerate(draft):
        assert sum(row) == over
        assert draft[(pick + 1) % 4] == row[-1:] + row[:-1]


@pytest.mark.parametrize("name,warp_up", [("SATIN", 4), ("SATEEN", 1)])
def test_satins_have_the_right_face_and_no_touching_bindings(name, warp_up):
    draft = DRAFTS[name]
    assert all(sum(row) == warp_up for row in draft)
    bind = [row.index(warp_up == 1) for row in draft]
    assert sorted(bind) == list(range(5))
    for a, b in zip(bind, bind[1:] + bind[:1]):
        assert (b - a) % 5 in (2, 3)


def test_herringbone_breaks_where_it_reverses():
    draft = DRAFTS["HERRINGBONE"]
    broken = [e for e in range(16)
              if column(draft, e) == [not v for v in column(draft, e + 1)]]
    assert broken == [7, 15]


def test_diamond_mirrors_both_ways():
    draft = DRAFTS["DIAMOND TWILL"]
    assert draft[1:] == draft[1:][::-1]
    assert all(row[1:] == row[1:][::-1] for row in draft)


def test_cloth_grows_and_matches_the_draft(sandbox):
    v = Weaving(get_sim_display())
    v.reset()
    seen = set()
    while v.rows_woven < 9:
        v.update(1 / 30)
        seen.add(v.rows_woven)
    assert seen == set(range(10))
    v.draw()
    for i in range(9):
        for end in range(v.ends):
            pick = 8 - i
            want = v._warp_color(end) if v._raised(pick, end) else v._weft_color(pick)
            assert v.display.get_pixel(
                CLOTH_X + end * v.thread_px, CLOTH_TOP + i * v.thread_px) == want


def test_moves_on_after_the_cloth_is_finished(sandbox):
    v = Weaving(get_sim_display())
    v.reset()
    for _ in range(30 * 40):
        v.update(1 / 30)
        assert v.rows_woven <= TOTAL_ROWS
        if v.weave_idx == 1:
            return
    raise AssertionError("never reached the second weave")


def test_controls(sandbox):
    v = Weaving(get_sim_display())
    v.reset()
    press = lambda **k: v.handle_input(make_input(InputState, **k))
    for _ in range(90):
        v.update(1 / 30)
    woven, scheme = v.rows_woven, v.scheme_idx
    press(down_pressed=True)
    assert v.scheme_idx == scheme + 1
    press(up_pressed=True)
    press(up_pressed=True)
    assert v.scheme_idx == (scheme - 1) % len(SCHEMES)
    assert woven and v.rows_woven == woven    # recolored, not restarted
    press(right_pressed=True)
    assert v.speed_idx == 3
    press(action_l=True)
    assert (v.weave_idx, v.rows_woven) == (1, 0)
    press(action_r=True)
    assert v.weave_idx == 2


PICTURES = [w['name'] for w in WEAVES if len(w['draft']) == PICTURE_ROWS]


def on_the_loom(name):
    v = Weaving(get_sim_display())
    v.weave_idx = list(DRAFTS).index(name)
    v._start_weave()
    return v


def test_pictures_come_after_the_weaves():
    assert PICTURES == list(DRAFTS)[11:] == ["HEART", "BIRD", "TREE", "ALIEN"]


@pytest.mark.parametrize("name", PICTURES)
def test_pictures_are_real_cloth(name):
    """No thread may float so long that the cloth would fall apart: eight-end
    satin crosses every eight, and a figure's edge can at most double that."""
    draft = DRAFTS[name]
    for line in draft + [column(draft, e) for e in range(60)]:
        longest = run = 1
        for a, b in zip(line, line[1:]):
            run = run + 1 if a == b else 1
            longest = max(longest, run)
        assert longest <= 15


@pytest.mark.parametrize("name", ["DIAMOND TWILL", "HEART"])
def test_a_hole_over_every_thread_that_lifts(name):
    v = on_the_loom(name)
    while not (v.rows_woven == 5 and 0.3 < v.phase < 0.6):
        v.update(1 / 60)
    v.draw()
    for end in range(v.ends):
        x = CLOTH_X + end * v.thread_px
        lit = v.display.get_pixel(x, BEAM_Y - CARD_H + 1) == HOLE_LIT
        assert lit == v._raised(5, end)


def test_finished_picture_fills_the_panel_the_right_way_up():
    v = on_the_loom("TREE")
    while v.hold < 2:
        v.update(1 / 30)
    v.draw()
    warp = SCHEMES[v.scheme_idx][0]
    width = lambda rows: sum(v.display.get_pixel(x, y) == warp for y in rows for x in range(64))
    assert width(range(8, 14)) < width(range(38, 44))       # narrow at the top
    assert v.display.get_pixel(CLOTH_X, 0) in SCHEMES[v.scheme_idx]
