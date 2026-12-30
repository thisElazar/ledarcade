"""WEAVING's drafts must be the structures their names claim, and the loom must
weave them row by row."""
import pytest

from arcade import InputState
from visuals.weaving import (
    CLOTH_TOP, CLOTH_X, NUM_ENDS, SCHEMES, THREAD_PX, TOTAL_ROWS, WEAVES, Weaving)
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
        for end in range(NUM_ENDS):
            pick = 8 - i
            want = v._warp_color(end) if v._raised(pick, end) else v._weft_color(pick)
            assert v.display.get_pixel(
                CLOTH_X + end * THREAD_PX, CLOTH_TOP + i * THREAD_PX) == want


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
