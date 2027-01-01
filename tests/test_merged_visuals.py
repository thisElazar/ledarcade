"""4-STROKE took in CAMSHAFT and SPIROGRAPH took in PI: the parts that carry
each idea have to stay true."""
import math

from _harness import get_sim_display, make_hw_display
from test_flash_safety import LIMIT, FlashMeter
from visuals.modelt import (
    CAM_BASE, CAM_CY, EXHAUST, INTAKE, SPEED_RPMS, ModelT, cam_lift)
from visuals.spirograph import PI, PI_TRAIL, PRESETS, Spirograph


def test_each_valve_is_fully_open_only_in_the_middle_of_its_stroke():
    for (_, peak), stroke in ((INTAKE, 0), (EXHAUST, 3)):
        lifts = [cam_lift((s + 0.5) * math.pi / 2 - peak) for s in range(4)]
        assert lifts[stroke] == 1.0
        assert sum(lifts) == 1.0


def test_one_spark_every_two_turns_of_the_crank():
    engine = ModelT(get_sim_display())
    sparks, before = 0, 0.0
    while engine.theta < 8 * 2 * math.pi - 0.01:
        engine.update(1 / 60)
        sparks += engine.flash_timer > before
        before = engine.flash_timer
    assert sparks == 4


def test_cam_lobe_points_down_at_its_valve_when_open():
    engine = ModelT(get_sim_display())
    for (x, peak) in (INTAKE, EXHAUST):
        engine.theta = 2 * peak
        engine.draw()
        lobe = CAM_BASE + 2
        assert engine.display.get_pixel(x, CAM_CY + lobe) != (0, 0, 0)
        assert engine.display.get_pixel(x, CAM_CY - lobe) == (0, 0, 0)


def test_engine_does_not_strobe_at_any_speed():
    display = make_hw_display()
    for rpm in SPEED_RPMS:
        engine, meter = ModelT(display), FlashMeter()
        engine.rpm = rpm
        for _ in range(90):
            engine.update(1 / 30)
            engine.draw()
            meter.step(display._fb)
        assert meter.worst() <= LIMIT


def test_every_curve_closes_except_pi():
    v = Spirograph(get_sim_display())
    for i, (name, *_) in enumerate(PRESETS):
        v.preset_idx = i
        v._setup_preset()
        start = v._curve_point(0)
        if i != PI:
            assert math.dist(start, v._curve_point(v._period)) < 1e-6, name
        else:
            assert all(math.dist(start, v._curve_point(2 * math.pi * turns)) > 1e-3
                       for turns in range(1, 100))


def test_pi_draws_on_then_gives_way_to_the_first_curve():
    v = Spirograph(get_sim_display())
    v.preset_idx = PI
    v._setup_preset()
    seconds = 0
    while v.preset_idx == PI:
        for _ in range(30):
            v.update(1 / 30)
        seconds += 1
        assert len(v._trail) <= PI_TRAIL and seconds < 200
    assert seconds > 60
    assert v.preset_idx == 0
