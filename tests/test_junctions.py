"""JUNCTIONS: the same cars at six crossings. The comparison only means
something if nobody drives through anybody and nobody is lost."""
import math

import pytest

from _harness import get_sim_display
from arcade import InputState
from visuals.junctions import (
    BUILDERS, NAMES, ROUTES, RUN_TIME, TRAFFIC, Junctions, Traffic, _arrivals)

ENDS = {'NB': (1, -1), 'SB': (1, 1), 'EB': (0, 1), 'WB': (0, -1)}
LEAVES = {'thru': 0, 'right': 1, 'left': 3}
ROADS = ['NB', 'EB', 'SB', 'WB']


@pytest.fixture(scope="module")
def plans():
    return [build() for build in BUILDERS]


@pytest.mark.parametrize("index", range(6), ids=NAMES)
def test_every_way_through_runs_from_edge_to_edge(plans, index):
    plan = plans[index]
    assert plan.name == NAMES[index]
    assert set(plan.paths) == set(ROUTES)
    for key, path in plan.paths.items():
        road, way = key.split('_')
        out = ROADS[(ROADS.index(road) + LEAVES[way]) % 4]
        for name, point, entering in ((road, path.pts[0], True), (out, path.pts[-1], False)):
            axis, sign = ENDS[name]
            if (sign > 0) != entering:
                assert point[axis] >= 64, key
            else:
                assert point[axis] <= 0, key
        gaps = [math.dist(a, b) for a, b in zip(path.pts, path.pts[1:])]
        assert max(gaps) < 1.05, key


def test_every_junction_faces_the_same_cars():
    assert _arrivals(3.0) == _arrivals(3.0)
    v = Junctions(get_sim_display())
    first = v.traffic.arrivals
    v._open(4)
    assert v.traffic.arrivals == first


@pytest.mark.parametrize("index", range(6), ids=NAMES)
@pytest.mark.parametrize("rate", [TRAFFIC[2], TRAFFIC[-1]])
def test_cars_never_overlap_jam_solid_or_vanish(plans, index, rate):
    plan = plans[index]
    same_level = plan.name in ('SIGNALS', 'ARROWS', 'ROTARY')
    traffic = Traffic(plan, _arrivals(rate))
    still = 0
    for _ in range(int(RUN_TIME * 30)):
        traffic.step(1 / 30)
        spots = []
        for car in traffic.cars:
            path, at = plan.paths[car['key']], int(car['s'])
            if all(3 < c < 61 for c in path.pts[at]):
                spots.append((path.pts[at], path.heading[at]))
        for i, (p, h) in enumerate(spots):
            for q, g in spots[:i]:
                if same_level or h[0] * g[0] + h[1] * g[1] > 0.6:
                    assert math.dist(p, q) >= 1.2, (p, q)
        still = still + 1 if all(c['v'] < 0.5 for c in traffic.cars) else 0
        assert still < 4 * 30 or not traffic.cars
    queued = sum(len(q) for q in traffic.queues.values())
    assert traffic.through + len(traffic.cars) + queued == traffic.came
    assert traffic.through > traffic.came / 5


def test_nobody_starts_through_a_light_that_is_not_green(plans):
    for plan in plans:
        if not plan.phases:
            continue
        traffic = Traffic(plan, _arrivals(4.0))
        for _ in range(int(RUN_TIME * 30)):
            before = {id(c): c['s'] for c in traffic.cars}
            traffic.step(1 / 30)
            now = plan.light(traffic.time)
            for car in traffic.cars:
                for at, wants, _gaps in plan.paths[car['key']].holds:
                    s = before.get(id(car), 0.0)
                    if wants and s <= at - 0.5 and car['s'] > at + 0.6:
                        assert now == (wants, True), (plan.name, car['key'])


def test_ramps_beat_lights_when_it_is_busy(plans):
    waits = {}
    for plan in plans:
        traffic = Traffic(plan, _arrivals(TRAFFIC[2]))
        for _ in range(int(RUN_TIME * 30)):
            traffic.step(1 / 30)
        waits[plan.name] = traffic.average_wait()
    assert max(waits['CLOVERLEAF'], waits['TURBINE']) < 2 < min(
        waits[n] for n in ('SIGNALS', 'ARROWS', 'DIAMOND'))


def test_after_the_last_junction_comes_the_board_then_round_again():
    v = Junctions(get_sim_display())
    v.speed = 3.0
    while v.board_timer <= 0:
        v.update(1 / 10)
    assert sorted(v.results) == list(range(6))
    v.draw()
    while v.board_timer > 0:
        v.update(1 / 10)
    assert v.index == 0 and not v.results


def test_changing_the_traffic_throws_out_old_waits():
    v = Junctions(get_sim_display())
    v.results = {0: 5.0}
    press = InputState()
    press.up_pressed = True
    before = v.traffic_idx
    v.handle_input(press)
    assert v.traffic_idx == before + 1 and not v.results


def test_button_steps_through_all_six_without_an_empty_board():
    v = Junctions(get_sim_display())
    press = InputState()
    press.action_l = True
    seen = []
    for _ in range(6):
        seen.append(v.plan.name)
        v.handle_input(press)
    assert seen == list(NAMES)
    assert v.index == 0 and v.board_timer == 0
    v.draw()
