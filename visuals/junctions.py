"""
Junctions - One stream of traffic, six ways to cross
======================================================
Two roads meet, one lane each way. The same cars arrive at the same moments at
each of six junctions: traffic signals, signals with left-turn arrows, a
rotary, and a diamond, cloverleaf and turbine interchange. Cars turn from green
to red the longer they are held up, and a board at the end compares the six.

Controls:
  Left/Right - Adjust speed
  Up/Down    - Adjust traffic
  Button     - Next junction
"""

import math
import random
from . import Visual, GRID_SIZE

MIDDLE = GRID_SIZE // 2
# One lane each way, driving on the right: northbound at x = 33
LANE = 33

CAR_SPEED = 20.0        # pixels a second on an open road
ACCELERATION = 24.0
CAR_SPACE = 3.5         # pixels from one car to the next in a standing line
LOOK_AHEAD = 13
CURVE_GRIP = 20.0       # sideways pull a driver accepts: slower on tight curves
PATIENCE = 2.5          # seconds at a merge before taking any space that fits

ROUTES = ('NB_thru', 'EB_thru', 'SB_thru', 'WB_thru',
          'NB_right', 'EB_right', 'SB_right', 'WB_right',
          'NB_left', 'EB_left', 'SB_left', 'WB_left')
ROADS = ('NB', 'EB', 'SB', 'WB')

RUN_TIME = 28.0         # seconds at each junction
BOARD_TIME = 8.0
TRAFFIC = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)     # cars a second, all roads together
SEED = 1908


# ── Lines ────────────────────────────────────────────────────────────

def _turned(pts, quarter_turns):
    """Turn points clockwise about the middle: NB becomes EB, then SB, then WB."""
    for _ in range(quarter_turns):
        pts = [(GRID_SIZE - y, x) for x, y in pts]
    return pts


def _arc(cx, cy, r, start, sweep, n=30):
    """Positive sweep is clockwise on the panel."""
    return [(cx + r * math.cos(math.radians(start + sweep * i / n)),
             cy + r * math.sin(math.radians(start + sweep * i / n)))
            for i in range(n + 1)]


def _bezier(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append(tuple(u*u*u*a + 3*u*u*t*b + 3*u*t*t*c + t*t*t*d
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return pts


def _even(waypoints):
    """The same line as points one pixel apart, so an index is a distance."""
    pts = [waypoints[0]]
    carry = 0.0
    for (x0, y0), (x1, y1) in zip(waypoints, waypoints[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        at = 1.0 - carry
        while at <= length:
            pts.append((x0 + (x1 - x0) * at / length, y0 + (y1 - y0) * at / length))
            at += 1.0
        carry = length - (at - 1.0)
    return pts


class Path:
    """One way through a junction."""

    def __init__(self, waypoints):
        self.pts = _even(waypoints)
        n = len(self.pts)
        self.heading = []
        for i in range(n):
            (x0, y0), (x1, y1) = self.pts[max(0, i - 1)], self.pts[min(n - 1, i + 1)]
            d = math.hypot(x1 - x0, y1 - y0) or 1.0
            self.heading.append(((x1 - x0) / d, (y1 - y0) / d))
        self.cells = [(round(x), round(y)) for x, y in self.pts]
        # Slow down for curves, and early enough to have done it
        self.limit = []
        for i in range(n):
            (ax, ay), (bx, by) = self.heading[max(0, i - 2)], self.heading[min(n - 1, i + 2)]
            turn = abs(math.atan2(ax * by - ay * bx, ax * bx + ay * by)) / 4
            self.limit.append(min(CAR_SPEED, max(6.0, math.sqrt(CURVE_GRIP / turn) if turn > .01 else CAR_SPEED)))
        for i in range(n - 2, -1, -1):
            self.limit[i] = min(self.limit[i], self.limit[i + 1] + 1.5)
        # Where it has to hold: (distance, phase or None, [gaps to wait for])
        self.holds = []

    def near(self, x, y):
        """Distance along the path of its closest point to (x, y)."""
        return min(range(len(self.pts)),
                   key=lambda i: (self.pts[i][0] - x) ** 2 + (self.pts[i][1] - y) ** 2)


def _meet(a, b, start=0):
    """Where path a first touches path b going the same way: (along a, along b)."""
    where = {}
    for j, cell in enumerate(b.cells):
        where.setdefault(cell, j)
    for i in range(start, len(a.cells)):
        x, y = a.cells[i]
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            j = where.get((x + dx, y + dy))
            if j is not None:
                ha, hb = a.heading[i], b.heading[j]
                if ha[0] * hb[0] + ha[1] * hb[1] > 0.6:
                    return i, j
    return None


def _four_ways(**northbound):
    """The northbound ways through, turned to serve all four roads."""
    return {f'{road}_{way}': Path(_turned(pts, k))
            for way, pts in northbound.items() for k, road in enumerate(ROADS)}


# ── The six junctions ────────────────────────────────────────────────

class Plan:
    """A junction: its paths, and the lights that run it."""

    def __init__(self, name, paths, width=3, phases=(), ring=None):
        self.name = name
        self.paths = paths
        self.phases = phases        # [(name, seconds of green)]
        self.width = width          # half the width of the two main roads
        self.ring = ring
        self.cycle = sum(g + 1.0 for _, g in phases)

    def light(self, t):
        """(phase, still green?) at time t. Each green ends with a yellow and
        a moment of red all round."""
        t %= self.cycle
        for name, green in self.phases:
            if t < green:
                return name, True
            if t < green + 1.0:
                return (name, False) if t < green + 0.6 else (None, False)
            t -= green + 1.0
        return None, False

    def merge(self, way, join, hold, look):
        """Cars on this way in from the side wait for a gap in the lane they join."""
        path = self.paths[way]
        gaps = []
        for other, b in self.paths.items():
            if other[:2] == way[:2]:
                continue
            met = _meet(path, b, max(0, join - 3))
            if met and met[0] <= join + 4 and not (
                    getattr(b, 'join', None) is not None
                    and abs(b.join - met[1]) <= 4 and ROUTES.index(other) > ROUTES.index(way)):
                gaps.append((other, met[1] - look, met[1] + 3.5, None))
        path.join = join
        if gaps:
            path.holds.append((hold, None, gaps))


def _last_off_lane(path):
    """Where a ramp finally settles into the lane it leaves by."""
    (x, y), (hx, hy) = path.pts[-1], path.heading[-1]
    for i in range(len(path.pts) - 1, -1, -1):
        px, py = path.pts[i]
        if abs((px - x) * hy - (py - y) * hx) > 0.7:
            return i + 1
    return 0


def _merges(plan, ways, look=9):
    for way in ways:
        plan.paths[way].join = _last_off_lane(plan.paths[way])
    for way in ways:
        join = plan.paths[way].join
        plan.merge(way, join, join - 4, look)


def _signals(arrows):
    """Left turns leave from a short lane of their own. Without arrows they have
    to find a gap in the cars coming the other way."""
    out, pocket, back = 35, 33, 29          # lanes: ours, left turns, oncoming
    line = MIDDLE + 8
    paths = _four_ways(
        thru=[(out, 66), (out, -3)],
        right=[(out, 66), (out, 40)] + _bezier((out, 39), (out, 36), (36, out), (40, out)) + [(66, out)],
        left=[(out, 66), (out, 59), (pocket, 55)]
             + _bezier((pocket, 38), (pocket, 35), (29, back), (25, back)) + [(-3, back)])
    if arrows:
        phases = (('NS_left', 2.6), ('NS', 4.0), ('EW_left', 2.6), ('EW', 4.0))
    else:
        phases = (('NS', 4.5), ('EW', 4.5))
    plan = Plan('ARROWS' if arrows else 'SIGNALS', paths, 5, phases)
    for k, road in enumerate(ROADS):
        axis = 'NS' if road in ('NB', 'SB') else 'EW'
        crossing = [r for r in ROADS if (r in ('NB', 'SB')) != (axis == 'NS')]
        opposite = ROADS[(k + 2) % 4]
        for way in ('thru', 'right', 'left'):
            path = paths[f'{road}_{way}']
            x, y = _turned([(pocket if way == 'left' else out, line)], k)[0]
            at = path.near(x, y)
            phase = axis + '_left' if arrows and way == 'left' else axis
            # Green means go once the last of the cross traffic is clear
            clear = [(f'{r}_{w}', at + 1, at + 17, None) for r in crossing for w in ('thru', 'left')]
            if arrows:
                clear += [(f'{opposite}_{w}', at + 1, at + 17, None)
                          for w in (('thru',) if way == 'left' else ('left',))]
            path.holds.append((at, phase, clear))
            if way == 'left' and not arrows:
                # Wait in the middle for the oncoming cars, or for their red
                path.holds.append((at + 5, None, [
                    (f'{opposite}_{w}', at - 11, at + 13, at) for w in ('thru', 'right')]))
    _merges(plan, [f'{r}_right' for r in ROADS], look=3)
    return plan


def _rotary():
    r, gore = 11.0, 24          # the ring, and degrees between its ways in and out
    enter = 90 - gore

    def way(leave):
        ring = _arc(MIDDLE, MIDDLE, r, enter, -((enter - leave) % 360))
        return [(LANE, 66), (LANE, 48)] + ring

    paths = _four_ways(
        right=way(gore) + [(48, LANE), (66, LANE)],
        thru=way(270 + gore) + [(LANE, 16), (LANE, -3)],
        left=way(180 + gore) + [(16, 31), (-3, 31)])
    plan = Plan('ROTARY', paths, 3, ring=r)
    x, y = paths['NB_thru'].pts[0]
    entry = paths['NB_thru'].near(*_arc(MIDDLE, MIDDLE, r, enter, 0, 1)[0])
    for way_ in paths:
        plan.merge(way_, entry, entry - 6, 9)
    return plan


def _diamond():
    """The north-south road runs free; its ramps end at two lights on the other."""
    east, west = MIDDLE + 13, MIDDLE - 13
    wb = GRID_SIZE - LANE
    off = [(LANE, 66), (LANE, 60), (east, 37)]
    on = [(east, 27), (LANE, 4), (LANE, -3)]
    ways = {
        'NB_thru': [(LANE, 66), (LANE, -3)],
        'EB_thru': [(-3, LANE), (66, LANE)],
        'NB_right': off + [(east + 2, LANE), (66, LANE)],
        'NB_left': off + [(east, wb), (-3, wb)],
        'EB_left': [(-3, LANE), (east, LANE)] + on,
        'WB_right': [(66, wb), (east + 2, wb)] + on,
    }
    opposite = {'NB': 'SB', 'SB': 'NB', 'EB': 'WB', 'WB': 'EB'}
    for key, pts in list(ways.items()):
        road, way = key.split('_')
        ways[f'{opposite[road]}_{way}'] = _turned(pts, 2)
    plan = Plan('DIAMOND', {k: Path(p) for k, p in ways.items()}, 3,
                (('EB', 3.0), ('WB', 3.0), ('RAMP', 3.0)))
    for key, path in plan.paths.items():
        road, way = key.split('_')
        if road in ('NB', 'SB'):
            if way != 'thru':
                at = next(i for i, (x, y) in enumerate(path.pts) if abs(y - MIDDLE) <= 6)
                path.holds.append((at, 'RAMP', []))
            continue
        ahead = 1 if road == 'EB' else -1
        for junction in (west, east):
            x = junction - 4 * ahead
            at = path.near(x, LANE if road == 'EB' else wb)
            if abs(path.pts[at][1] - MIDDLE) < 2 and abs(path.pts[at][0] - x) < 1:
                path.holds.append((at, road, []))
    _merges(plan, ['NB_right', 'SB_right'], look=3)
    _merges(plan, ['EB_left', 'EB_right', 'WB_left', 'WB_right'])
    return plan


def _right_turn(c1, c2):
    return [(LANE, 66)] + _bezier((LANE, 63), c1, c2, (63, LANE)) + [(66, LANE)]


def _cloverleaf():
    """Left turns go past, then loop round to the right and join."""
    loop = _arc(42, 22, 7, 180, 270)
    plan = Plan('CLOVERLEAF', _four_ways(
        thru=[(LANE, 66), (LANE, -3)],
        right=_right_turn((42, 58), (58, 42)),
        left=[(LANE, 66), (LANE, 26), (34, 24)] + loop + [(40, 30), (38, 31), (-3, 31)]))
    _merges(plan, [f'{r}_{w}' for w in ('right', 'left') for r in ROADS])
    return plan


def _turbine():
    """Left turns leave on the right and sweep round the middle."""
    plan = Plan('TURBINE', _four_ways(
        thru=[(LANE, 66), (LANE, -3)],
        right=_right_turn((46, 60), (60, 46)),
        left=[(LANE, 66)] + _bezier((LANE, 60), (LANE, 50), (49, 44), (49, 32))
             + _bezier((49, 32), (49, 24), (41, 20), (32, 20))[1:]
             + _bezier((32, 20), (26, 20), (25, 31), (18, 31))[1:] + [(-3, 31)]))
    _merges(plan, [f'{r}_{w}' for w in ('right', 'left') for r in ROADS])
    return plan


BUILDERS = (lambda: _signals(False), lambda: _signals(True), _rotary,
            _diamond, _cloverleaf, _turbine)
NAMES = ('SIGNALS', 'ARROWS', 'ROTARY', 'DIAMOND', 'CLOVERLEAF', 'TURBINE')


# ── The traffic ──────────────────────────────────────────────────────

def _arrivals(rate, seconds=RUN_TIME):
    """Who turns up when: [(time, route)]. The same list every time for the same
    traffic, so that every junction faces the same cars."""
    rng = random.Random(SEED)
    out, t = [], 0.0
    while True:
        t += rng.expovariate(rate)
        if t >= seconds:
            return out
        way = rng.choices(('thru', 'right', 'left'), (60, 20, 20))[0]
        out.append((t, f'{rng.choice(ROADS)}_{way}'))


class Traffic:
    """The cars at one junction."""

    def __init__(self, plan, arrivals):
        self.plan = plan
        self.arrivals = arrivals
        self.time = 0.0
        self.came = 0               # arrivals so far
        self.queues = {road: [] for road in ROADS}      # waiting off the panel
        self.cars = []
        self.done_wait = 0.0
        self.through = 0

    def average_wait(self):
        """Seconds lost per car, counting everyone who has turned up."""
        waiting = sum(c['wait'] for c in self.cars)
        waiting += sum(c['wait'] for q in self.queues.values() for c in q)
        return (self.done_wait + waiting) / max(1, self.came)

    def step(self, dt):
        self.time += dt
        while self.came < len(self.arrivals) and self.arrivals[self.came][0] <= self.time:
            key = self.arrivals[self.came][1]
            self.queues[key[:2]].append(
                {'key': key, 's': 0.0, 'v': CAR_SPEED, 'wait': 0.0, 'held': 0.0})
            self.came += 1

        # Who is where
        spots = {}
        for car in self.cars:
            path = self.plan.paths[car['key']]
            spots.setdefault(path.cells[int(car['s'])], []).append((car, path.heading[int(car['s'])]))

        for road, queue in self.queues.items():
            if queue and not any(c['key'][:2] == road and c['s'] < CAR_SPACE + 1 for c in self.cars):
                car = queue.pop(0)
                car['v'] = CAR_SPEED if car['wait'] < 0.2 else 8.0
                self.cars.append(car)
            for car in queue:
                car['wait'] += dt

        phase = self.plan.light(self.time) if self.plan.phases else (None, False)
        for car in self.cars:
            self._drive(car, spots, phase, dt)

        staying = []
        for car in self.cars:
            if car['s'] >= len(self.plan.paths[car['key']].pts) - 1:
                self.through += 1
                self.done_wait += car['wait']
            else:
                staying.append(car)
        self.cars = staying

    def _drive(self, car, spots, phase, dt):
        path = self.plan.paths[car['key']]
        at = int(car['s'])
        room = self._room(car, path, at, spots)
        for hold in path.holds:
            short = hold[0] - car['s']
            if -0.5 <= short < room and short < LOOK_AHEAD and not self._may_pass(hold, phase, car):
                room = min(room, short + CAR_SPACE - 0.3)
        target = min(path.limit[at], max(0.0, (room - CAR_SPACE) * 3.0))
        if target > car['v']:
            car['v'] = min(target, car['v'] + ACCELERATION * dt)
        else:
            car['v'] = target
        car['s'] += car['v'] * dt
        car['held'] = car['held'] + dt if car['v'] < 1.0 else 0.0
        car['wait'] += dt * (1 - car['v'] / CAR_SPEED)

    def _room(self, car, path, at, spots):
        """Distance to the next car ahead on this path. Roads that cross at
        different levels, or at right angles, do not count."""
        end = len(path.cells)
        for i in range(at, min(end, at + LOOK_AHEAD)):
            for other, (hx, hy) in spots.get(path.cells[i], ()):
                if other is car:
                    continue
                gx, gy = path.heading[i]
                if hx * gx + hy * gy < 0.6:
                    continue
                if other['key'] == car['key']:
                    gap = other['s'] - car['s']
                else:
                    gap = i + other['s'] % 1 - car['s']
                if gap > 0.01 or (gap > -0.99 and id(other) < id(car)):
                    return max(0.0, gap)
        return 99.0

    def _may_pass(self, hold, phase, car):
        _, wants, gaps = hold
        if wants is not None and phase != (wants, True):
            return False
        hurried = wants is None and car['held'] > PATIENCE
        for key, low, high, line in gaps:
            if hurried and line is None:
                low = high - 7.0
            for other in self.cars:
                if other['key'] == key and low <= other['s'] <= high:
                    if line is not None and other['s'] <= line:
                        # Still short of its own light: it only counts if green
                        if phase != (self.plan.paths[key].holds[0][1], True):
                            continue
                    return False
        return True


# ── On the panel ─────────────────────────────────────────────────────

GROUND = (26, 40, 26)
ROAD = (52, 52, 58)
RAMP = (44, 44, 50)
DASH = (80, 70, 20)
ISLAND = (30, 70, 30)
LIGHTS = {'green': (0, 200, 60), 'yellow': (220, 180, 0), 'red': (200, 0, 0)}
MOODS = ((0.0, (70, 255, 90)), (3.0, (255, 230, 40)), (9.0, (255, 50, 40)))


def _mood(wait):
    """Green for a clear run, through yellow, to red for a long wait."""
    for (w0, a), (w1, b) in zip(MOODS, MOODS[1:]):
        if wait < w1:
            t = (wait - w0) / (w1 - w0)
            return tuple(int(p + (q - p) * t) for p, q in zip(a, b))
    return MOODS[-1][1]


def _ground(plan):
    """The still picture under the cars, as rows of colors."""
    rows = [[GROUND] * GRID_SIZE for _ in range(GRID_SIZE)]

    def put(x, y, color):
        if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
            rows[y][x] = color

    for path in plan.paths.values():
        for x, y in path.pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    put(int(x + dx), int(y + dy), RAMP)
    near, far = MIDDLE - plan.width, MIDDLE + plan.width
    for along in range(GRID_SIZE):
        for across in range(near, far):
            if plan.ring and abs(along - MIDDLE) < plan.ring:
                continue
            put(across, along, ROAD)
            put(along, across, ROAD)
    clear = plan.ring + 3 if plan.ring else plan.width + 1
    for along in range(GRID_SIZE):
        if along % 4 < 2 and abs(along - MIDDLE) > clear:
            put(MIDDLE, along, DASH)
            put(along, MIDDLE, DASH)
    if plan.ring:
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                r = math.hypot(x + 0.5 - MIDDLE, y + 0.5 - MIDDLE)
                if r < plan.ring - 2.2:
                    put(x, y, ISLAND)
                elif r < plan.ring + 2.2:
                    put(x, y, ROAD)
    return rows


class Junctions(Visual):
    name = "JUNCTIONS"
    description = "Same traffic, six crossings"
    category = "road_rail"
    GUIDE = {
        'desc': 'Which junction jams? The same cars turn up at the same moments at six crossings: traffic signals, signals with left-turn arrows, a rotary, and a diamond, cloverleaf and turbine interchange. Cars start green and turn red the longer they are held up. After the last one a board compares the average wait. These are simple cars, so the order can change with the traffic, and a real road has its own answer.',
        'legend': {
            'car color': 'Green has had a clear run, yellow has lost a few seconds, red has been held up for a long time.',
            'number at the bottom': 'Average seconds lost per car so far, counting cars still queuing off the panel.',
        },
    }

    def reset(self):
        self.time = 0.0
        self.speed = 1.0
        self.traffic_idx = 2
        self.index = 0
        self.plans = {}
        self._new_round()

    def _new_round(self):
        self.results = {}
        self.board_timer = 0.0
        self._open(self.index)

    def _open(self, index):
        self.index = index
        if index not in self.plans:
            plan = BUILDERS[index]()
            self.plans[index] = (plan, _ground(plan))
        self.plan, self.ground = self.plans[index]
        self.traffic = Traffic(self.plan, _arrivals(TRAFFIC[self.traffic_idx]))
        self.name_timer = 3.0

    def _next(self):
        if self.index + 1 < len(NAMES):
            self._open(self.index + 1)
        elif self.results:
            self.board_timer = BOARD_TIME
        else:
            self._open(0)

    def handle_input(self, input_state) -> bool:
        if input_state.action_l or input_state.action_r:
            if self.board_timer > 0:
                self.index = 0
                self._new_round()
            else:
                self._next()
            return True
        step = input_state.up_pressed - input_state.down_pressed
        if step:
            self.traffic_idx = max(0, min(len(TRAFFIC) - 1, self.traffic_idx + step))
            self.show_label(f"TRAFFIC {self.traffic_idx + 1}/{len(TRAFFIC)}")
            if self.board_timer > 0:
                self.index = 0
            self._new_round()       # old waits were for different traffic
            self.name_timer = 0.0
            return True
        return self.speed_input(input_state, 'speed', 0.25, 0.25, 3.0)

    def update(self, dt: float):
        super().update(dt)
        if self.board_timer > 0:
            self.board_timer -= dt
            if self.board_timer <= 0:
                self.index = 0
                self._new_round()
            return
        self.name_timer = max(0.0, self.name_timer - dt)
        left = dt * self.speed
        while left > 1e-6:
            step = min(left, 1 / 30)
            self.traffic.step(step)
            left -= step
        if self.traffic.time >= RUN_TIME:
            self.results[self.index] = self.traffic.average_wait()
            self._next()

    def draw(self):
        d = self.display
        if self.board_timer > 0:
            self._draw_board(d)
            self.draw_label()
            return
        if hasattr(d, '_fb'):
            d._fb[:] = bytes(c for row in self.ground for px in row for c in px)
        else:
            for y, row in enumerate(self.ground):
                d.buffer[y][:] = row
        self._draw_lights(d)
        for car in self.traffic.cars:
            path = self.plan.paths[car['key']]
            color = _mood(car['wait'])
            at = int(car['s'])
            for i in (max(0, at - 1), at):
                x, y = path.pts[i]
                d.set_pixel(int(x), int(y), color)
        wait = self.traffic.average_wait()
        d.draw_text_small(2, 57, f"{wait:.1f}S", _mood(wait))
        if self.name_timer > 0:
            d.draw_rect(0, 0, 3 + 4 * len(self.plan.name), 8, (0, 0, 0))
            d.draw_text_small(2, 1, self.plan.name, (200, 200, 200))
        self.draw_label()

    def _draw_lights(self, d):
        """A lamp to the right of each stop line, or ahead of it for left turns."""
        if not self.plan.phases:
            return
        now, green = self.plan.light(self.traffic.time)
        for key, path in self.plan.paths.items():
            for at, wants, _ in path.holds:
                if wants is None or key.endswith('_right') and self.plan.name != 'DIAMOND':
                    continue
                (x, y), (hx, hy) = path.pts[at], path.heading[at]
                if key.endswith('_left') and self.plan.name != 'DIAMOND':
                    if self.plan.name == 'SIGNALS':
                        continue
                    x, y = x + hx, y + hy
                else:
                    x, y = x - hy * 3, y + hx * 3
                lamp = 'red' if now != wants else 'green' if green else 'yellow'
                d.set_pixel(int(x), int(y), LIGHTS[lamp])

    def _draw_board(self, d):
        d.clear()
        d.draw_text_small(2, 1, "AVERAGE WAIT", (200, 200, 200))
        worst = max(1.0, max(self.results.values()))
        ranked = sorted(self.results.items(), key=lambda r: r[1])
        for row, (index, wait) in enumerate(ranked):
            y = 10 + row * 9
            color = _mood(wait)
            d.draw_rect(0, y - 1, max(1, int(63 * wait / worst)), 7,
                        tuple(c // 5 for c in color))
            d.draw_text_small(2, y, NAMES[index], (200, 200, 200))
            value = f"{wait:.1f}"
            d.draw_text_small(63 - 4 * len(value), y, value, color)
