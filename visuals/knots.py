"""Knots - Animated knot-tying reference on 64x64 LED matrix.

Each knot is a rope path in three dimensions: (x, y) on the panel plus a height
that says which strand lies on top where two cross.  The working end travels
along that path, so every crossing is formed the way it is when tying.
Below: step name, use description.

Nine knots across three families: Essential, Hitches, Loops & Bends.
"""

import math
from . import Visual

# ── Rope colors ──────────────────────────────────────────────────
ROPE_MAIN = (200, 170, 110)
ROPE_HI   = (230, 205, 150)
ROPE_TIP  = (255, 245, 210)    # bright working-end marker

# Second rope (for sheet bend, square knot)
ROPE2_MAIN = (140, 90, 60)
ROPE2_HI   = (175, 120, 85)
ROPE2_TIP  = (220, 160, 110)

# Speed multipliers
SPEEDS = [0.5, 0.75, 1.0, 1.5, 2.0]
SPEED_LABELS = ['.5X', '.75X', '1X', '1.5X', '2X']
DEFAULT_SPEED_IDX = 2  # 1.0x

# UI
HEADER_BG = (20, 20, 30)
TEXT_DIM = (100, 100, 120)
SEP_COLOR = (50, 50, 70)
LABEL_DIM = (70, 70, 90)

# Families
FAMILIES = ["ESSENTIAL", "HITCHES", "LOOPS & BENDS"]
FAMILY_COLORS = [
    (180, 140, 80),    # ESSENTIAL = warm tan
    (120, 160, 200),   # HITCHES = steel blue
    (160, 130, 100),   # LOOPS & BENDS = brown
]

# ── Knot data ─────────────────────────────────────────────────────
# 'ropes': each rope is a list of (x, y, z) control points from its standing
# end to its working end. x is 0..63, y stays inside the animation area
# (8..43). Where strands cross, the one with the larger z is on top. Against a
# post or cleat, z < 0 passes behind it and z > 0 in front.
# 'steps': (label, number of control points laid down so far, over all ropes).

KNOTS = [
    # ── ESSENTIAL (0) ──
    {'name': 'OVERHAND', 'family': 0, 'num': 1,
     'desc': 'SIMPLEST KNOT / STOPPER / BASE FOR OTHERS',
     'steps': [('ROPE', 3), ('LOOP', 9), ('BEHIND', 11), ('UP THRU', 14),
               ('OVERHAND', 16)],
     'ropes': [
         [(1, 28, 1), (18, 28, 1), (27, 28, 0), (36, 28, -1), (46, 27, 0),
          (52, 21, 0), (49, 15, 1), (41, 14, 1), (26, 16, 0), (18, 28, -1),
          (20, 36, 0), (28, 37, 0), (36, 28, 1), (41, 14, -1), (47, 9, 0),
          (60, 10, 0)],
     ]},

    {'name': 'FIGURE EIGHT', 'family': 0, 'num': 2,
     'desc': 'STOPPER KNOT / SAILING / EASY TO UNTIE',
     'steps': [('ROPE', 4), ('LOOP', 9), ('BEHIND', 13), ('DOWN THRU', 16),
               ('FIGURE 8', 18)],
     'ropes': [
         [(1, 25, 1), (12, 25, 1), (24, 25, -1), (36, 30, 0), (48, 27, 1),
          (53, 19, 0), (47, 12, 0), (36, 14, -1), (24, 25, 1), (19, 34, 0),
          (13, 34, 0), (12, 25, -1), (15, 14, 0), (25, 11, 0), (36, 14, 1),
          (42, 21, 0), (48, 27, -1), (59, 34, 0)],
     ]},

    {'name': 'SQUARE KNOT', 'family': 0, 'num': 3,
     'desc': 'REEF KNOT / TIES A PARCEL OR BANDAGE / NEVER JOIN TWO ROPES WITH IT',
     'steps': [('TWO ENDS', 7), ('UP THRU', 11), ('BEHIND', 15),
               ('BACK DOWN', 18), ('SQUARE', 20)],
     'ropes': [
         [(1, 18, 0), (14, 18, 0), (30, 18, 0), (42, 19, 0), (48, 26, 0),
          (42, 33, 0), (30, 34, 0), (14, 34, 0), (1, 34, 0)],
         [(62, 22, 0), (47, 22, -1), (38, 21, 0), (30, 18, 1), (22, 12, 0),
          (15, 13, 0), (14, 18, -1), (13, 26, -1), (14, 34, -1), (15, 39, 0),
          (22, 40, 0), (30, 34, 1), (38, 31, 0), (47, 30, -1), (62, 30, 0)],
     ]},

    {'name': 'SLIP KNOT', 'family': 0, 'num': 4,
     'desc': 'QUICK RELEASE / TEMPORARY TIE / PULL THE END TO UNDO',
     'steps': [('ROPE', 3), ('LOOP', 8), ('BEHIND', 10), ('PUSH BIGHT', 15),
               ('SLIP KNOT', 20)],
     'ropes': [
         [(1, 27, 1), (14, 27, 1), (28, 27, -1), (36, 26, -1), (42, 21, 1),
          (41, 14, 1), (34, 9, 0), (22, 12, 0), (14, 27, -1), (15, 36, 0),
          (22, 36, 0), (28, 27, 1), (33, 18, 0), (41, 14, -1), (53, 11, 0),
          (60, 16, 0), (54, 22, 0), (42, 21, -1), (36, 26, 1), (34, 36, 0),
          (44, 39, 0), (60, 39, 0)],
     ]},

    # ── HITCHES (1) ──
    {'name': 'CLOVE HITCH', 'family': 1, 'num': 5,
     'desc': 'QUICK TIE TO A POST / ADJUSTABLE / CAN SLIP OR ROLL',
     'post': (25, 8, 39, 43),  # x0, y0, x1, y1
     'steps': [('ROPE', 2), ('WRAP 1', 7), ('CROSS OVER', 10), ('WRAP 2', 13),
               ('TUCK UNDER', 15), ('CLOVE HITCH', 16)],
     'ropes': [
         [(1, 21, 1), (20, 21, 1), (44, 29, 1), (48, 34, 0), (42, 38, -1),
          (22, 38, -1), (16, 35, 0), (20, 31, 2), (32, 23, 2), (44, 14, 2),
          (47, 10, 0), (42, 9, -1), (21, 9, -1), (17, 12, 0), (21, 14, 1),
          (44, 22, 1), (62, 22, 1)],
     ]},

    {'name': 'CLEAT HITCH', 'family': 1, 'num': 6,
     'desc': 'DOCKING BOATS / SECURING TO CLEATS / NAUTICAL',
     'cleat': (5, 24, 59, 27),  # x0, y0, x1, y1
     'steps': [('ROPE', 2), ('AROUND', 9), ('CROSS OVER', 13),
               ('FIGURE 8', 18), ('LOCK UNDER', 24), ('CLEAT HITCH', 25)],
     'ropes': [
         [(1, 41, 0), (26, 41, 0), (39, 38, 0), (44, 32, 0), (44, 25, -1),
          (41, 17, 0), (32, 14, 0), (24, 17, 0), (21, 25, -1), (24, 31, 0),
          (33, 25, 1), (43, 14, 1), (50, 14, 1), (54, 25, -1), (50, 34, 1),
          (42, 31, 2), (32, 25, 3), (20, 14, 3), (13, 14, 0), (9, 25, -1),
          (12, 36, 0), (22, 38, 0), (40, 29.6, 1), (51, 18, 3), (57, 10, 3)],
     ]},

    {'name': 'TAUT-LINE', 'family': 1, 'num': 7,
     'desc': 'TENT GUY LINES / SLIDES WHEN SLACK / HOLDS UNDER LOAD',
     'post': (4, 8, 9, 43),
     'steps': [('ROPE', 3), ('ROUND POST', 8), ('WRAP 1', 14), ('WRAP 2', 19),
               ('OVER BOTH', 26), ('TUCK UNDER', 31), ('TAUT-LINE', 32)],
     'ropes': [
         [(62, 20, 0), (30, 20, 0), (12, 20, 1), (4, 21, 1), (1, 26, 0),
          (4, 32, -1), (12, 38, -1), (24, 40, 0), (38, 39, 0), (42, 34, 0),
          (42, 27, 1), (42, 20, 1), (41, 12, 0), (37, 13, -1), (35, 20, -1),
          (33, 28, -1), (31, 27, 1), (31, 20, 1), (30, 12, 0), (26, 13, -1),
          (24, 20, -1), (22, 28, 0), (27, 29, 2), (37, 25, 2), (45, 20, 2),
          (52, 12, 2), (57, 13, 0), (57, 20, -1), (56, 27, 0), (52, 27, 1),
          (51, 20, 1), (47, 9, 1)],
     ]},

    # ── LOOPS & BENDS (2) ──
    {'name': 'BOWLINE', 'family': 2, 'num': 8,
     'desc': 'FIXED LOOP / SAILING / CAN SHAKE LOOSE WHEN SLACK',
     'steps': [('ROPE', 3), ('SMALL LOOP', 13), ('BIG LOOP', 21),
               ('UP THRU', 24), ('BEHIND', 26), ('DOWN THRU', 28),
               ('BOWLINE', 29)],
     'ropes': [
         [(62, 25, 1), (57, 25, 1), (49, 25, -1), (40, 17, -1), (34, 13, 0),
          (29, 13, 0), (28, 17, 1), (27, 25, 1), (28, 33, 1), (31, 38, 0),
          (36, 38, 0), (40, 33, -1), (49, 25, 1), (52, 17, -1), (52, 12, 0),
          (47, 9, 0), (30, 9, 0), (11, 9, 0), (4, 16, 0), (4, 27, 0),
          (10, 33, 0), (28, 33, -1), (40, 33, 1), (50, 32, 0), (57, 25, -1),
          (52, 17, 1), (40, 17, 1), (28, 17, -1), (17, 19, 0)],
     ]},

    {'name': 'SHEET BEND', 'family': 2, 'num': 9,
     'desc': 'JOINS TWO ROPES / THICK ONE MAKES THE U / SHORT ENDS ON THE SAME SIDE',
     'steps': [('TWO ROPES', 9), ('UP THRU', 13), ('BEHIND', 18),
               ('TUCK UNDER', 23), ('SHEET BEND', 24)],
     'ropes': [
         [(1, 34, 0), (14, 34, 0), (28, 34, 0), (46, 33, 0), (55, 26, 0),
          (46, 18, 0), (32, 18, 0), (14, 18, 0), (6, 18, 0)],
         [(62, 26, 0), (55, 26, -1), (42, 25, 2), (32, 18, 1), (24, 12, 0),
          (15, 13, 0), (14, 18, -1), (13, 26, -1), (14, 34, -1), (16, 40, 0),
          (23, 40, 0), (30, 34, 1), (42, 25, 0.5), (46, 18, 1), (48, 10, 0)],
     ]},
]

# Build per-family index
_FAMILY_KNOTS = [[] for _ in range(len(FAMILIES))]
for _i, _k in enumerate(KNOTS):
    _FAMILY_KNOTS[_k['family']].append(_i)


def _dim(color, factor=0.4):
    return (int(color[0] * factor), int(color[1] * factor), int(color[2] * factor))


def _spline(points, n_sub=6):
    """Catmull-Rom through (x, y, z) control points; z is blended linearly.

    Returns samples (x, y, z, u) where u counts control points passed.
    """
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for j in range(n_sub):
            t = j / n_sub
            xy = [0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t +
                         (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t +
                         (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t * t * t)
                  for k in (0, 1)]
            out.append((xy[0], xy[1], p1[2] + (p2[2] - p1[2]) * t, i - 1 + t))
    last = points[-1]
    out.append((float(last[0]), float(last[1]), float(last[2]),
                float(len(points) - 1)))
    return out


def _seg_intersect(a, b, c, d):
    """Where segments AB and CD cross: (x, y, t, u), or None."""
    dx1, dy1 = b[0] - a[0], b[1] - a[1]
    dx2, dy2 = d[0] - c[0], d[1] - c[1]
    denom = dx1 * dy2 - dy1 * dx2
    if abs(denom) < 1e-10:
        return None
    t = ((c[0] - a[0]) * dy2 - (c[1] - a[1]) * dx2) / denom
    u = ((c[0] - a[0]) * dy1 - (c[1] - a[1]) * dx1) / denom
    if 0 <= t < 1 and 0 <= u < 1:
        return (a[0] + t * dx1, a[1] + t * dy1, t, u)
    return None


def find_crossings(paths):
    """Every crossing in a set of sampled ropes.

    Returns (x, y, over, under); over and under are (rope, position), with
    position in samples from the standing end. The higher strand is over.
    """
    segs = [(r, i) for r, p in enumerate(paths) for i in range(len(p) - 1)]
    found = []
    for m, (r1, i) in enumerate(segs):
        a, b = paths[r1][i], paths[r1][i + 1]
        for r2, j in segs[m + 1:]:
            if r1 == r2 and j - i < 2:
                continue
            c, d = paths[r2][j], paths[r2][j + 1]
            if (max(a[0], b[0]) < min(c[0], d[0])
                    or max(c[0], d[0]) < min(a[0], b[0])):
                continue
            hit = _seg_intersect(a, b, c, d)
            if hit:
                x, y, t, u = hit
                # A crossing on a sample point can hit both segments beside it
                if any(abs(x - f[0]) + abs(y - f[1]) < 0.01 for f in found):
                    continue
                z1 = a[2] + (b[2] - a[2]) * t
                z2 = c[2] + (d[2] - c[2]) * u
                one, two = (r1, i + t), (r2, j + u)
                found.append((x, y, one, two) if z1 > z2 else (x, y, two, one))
    return found


ROPE_COLORS = [(ROPE_MAIN, ROPE_HI, ROPE_TIP), (ROPE2_MAIN, ROPE2_HI, ROPE2_TIP)]


class _Diagram:
    """One knot's rope, sampled and turned into pixels once."""

    OVER_R = 4     # px of the upper strand redrawn on each side of a crossing
    UNDER_R = 7    # px of the lower strand the gap may be cut from

    def __init__(self, knot):
        self.paths = [_spline(r) for r in knot['ropes']]
        self.crossings = find_crossings(self.paths)
        self.solid = set()
        for key in ('post', 'cleat'):
            if key in knot:
                x0, y0, x1, y1 = knot[key]
                self.solid = {(x, y) for x in range(x0, x1 + 1)
                              for y in range(y0, y1 + 1)}

        # Position along all ropes laid end to end, in px
        self.arc = []
        self.control_arc = []
        total = 0.0
        for path in self.paths:
            arc = [total]
            for a, b in zip(path, path[1:]):
                total += math.hypot(b[0] - a[0], b[1] - a[1])
                arc.append(total)
            self.arc.append(arc)
            self.control_arc += [s for s, p in zip(arc, path) if p[3] == int(p[3])]
        self.length = total

        # A 2x2 brush every half px, in the order the rope is laid
        self.dabs = []
        for r, path in enumerate(self.paths):
            for i in range(len(path) - 1):
                a, b = path[i], path[i + 1]
                s0, s1 = self.arc[r][i], self.arc[r][i + 1]
                n = max(1, int(2 * (s1 - s0)))
                for k in range(n):
                    t = k / n
                    self.dabs.append((s0 + (s1 - s0) * t, r,
                                      int(a[0] + (b[0] - a[0]) * t),
                                      int(a[1] + (b[1] - a[1]) * t),
                                      a[2] + (b[2] - a[2]) * t))

        self.overlaps = []
        for _x, _y, over, under in self.crossings:
            so, su = self._arc_at(over), self._arc_at(under)
            top = [d for d in self.dabs if abs(d[0] - so) <= self.OVER_R]
            low = {q for d in self.dabs if abs(d[0] - su) <= self.UNDER_R
                   for q in self._cells(d)}
            halo = {(d[2] + i, d[3] + j) for d in top
                    for i in range(-1, 3) for j in range(-1, 3)}
            self.overlaps.append((max(so, su), top, halo & low, top[0][4]))
        self.overlaps.sort(key=lambda o: o[3])

    def _arc_at(self, pos):
        r, s = pos
        i = int(s)
        arc = self.arc[r]
        return arc[i] + (arc[min(i + 1, len(arc) - 1)] - arc[i]) * (s - i)

    @staticmethod
    def _cells(dab):
        _s, _r, x, y, _z = dab
        return ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))

    def _paint(self, out, dab):
        s, r, _x, _y, z = dab
        main, hi, _tip = ROPE_COLORS[r]
        f = 0.6 + 0.4 * s / self.length
        c = _dim(hi if int(s / 2) % 3 else main, f)
        for q in self._cells(dab):
            if z >= 0 or q not in self.solid:
                out[q] = c

    def pixels(self, laid):
        """{(x, y): color} with the first `laid` px of rope in place."""
        out = {}
        for dab in self.dabs:
            if dab[0] > laid:
                break
            self._paint(out, dab)
        for needed, top, gap, _z in self.overlaps:
            if needed > laid:
                continue
            for q in gap:
                out.pop(q, None)
            for dab in top:
                if dab[0] <= laid:
                    self._paint(out, dab)
        return out

    def tip(self, laid):
        """(x, y, color, hidden) of the working end."""
        last = self.dabs[0]
        for dab in self.dabs:
            if dab[0] > laid:
                break
            last = dab
        _s, r, x, y, z = last
        return x, y, ROPE_COLORS[r][2], z < 0


_diagrams = {}


def diagram(idx):
    """The drawn form of KNOTS[idx], built on first use."""
    if idx not in _diagrams:
        _diagrams[idx] = _Diagram(KNOTS[idx])
    return _diagrams[idx]


class Knots(Visual):
    name = "KNOTS"
    description = "Knot-tying reference"
    category = "household"
    GUIDE = {
        'desc': 'Animated knot tying. Nine knots, from overhand to bowline, laid out loose so you can see which strand goes over and which goes under at every crossing. Snug the knot up by hand after the last step. A picture guide only: do not trust a life to it.',
        'controls': {
            'Up/Down': 'Previous / next knot',
            'Left/Right': 'Slow down / speed up',
            'Button': 'Restart the tie',
        },
        'legend': {
            'header number': "This knot's number in the list of 9.",
            '#/#': 'Current knot position out of 9 total knots.',
        },
    }

    SCROLL_DELAY = 0.4
    SCROLL_RATE = 0.12
    SCROLL_LEAD_IN = 30

    # Layout
    NAME_Y = 1
    SEP1_Y = 7
    ANIM_TOP = 8
    ANIM_BOT = 43
    LABEL_Y = 44
    SEP2_Y = 50
    DESC_Y = 51
    FOOT_SEP_Y = 57
    FOOT_Y = 59

    # Timing at 1x
    ROPE_SPEED = 26.0   # px of rope per second
    HOLD = 0.8          # seconds between steps
    HOLD_DONE = 4.0     # seconds on the finished knot

    def reset(self):
        self.time = 0.0
        self.knot_idx = 0
        self.speed_idx = DEFAULT_SPEED_IDX
        self._restart()
        self._name_scroll_x = 0.0
        self._desc_scroll_x = 0.0

    def _restart(self):
        self.frame = 0
        self.frame_timer = 0.0
        self.laid = self._goal()

    def _goal(self):
        """Px of rope in place once the current step is done."""
        points = self._current()['steps'][self.frame][1]
        dia = diagram(self.knot_idx % len(KNOTS))
        if self.frame == len(self._current()['steps']) - 1:
            return dia.length
        return dia.control_arc[points - 1]

    def _current(self):
        return KNOTS[self.knot_idx % len(KNOTS)]

    def _step(self, direction):
        self.knot_idx = (self.knot_idx + direction) % len(KNOTS)
        self._name_scroll_x = 0.0
        self._desc_scroll_x = 0.0
        self._restart()

    def _jump_family(self, direction):
        cur = self._current()['family']
        target = (cur + direction) % len(FAMILIES)
        if _FAMILY_KNOTS[target]:
            self.knot_idx = _FAMILY_KNOTS[target][0]
        self._name_scroll_x = 0.0
        self._desc_scroll_x = 0.0
        self._restart()

    def handle_input(self, input_state) -> bool:
        consumed = False

        if input_state.up_pressed:
            self._step(-1)
            consumed = True
        elif input_state.down_pressed:
            self._step(1)
            consumed = True

        if input_state.left_pressed:
            self.speed_idx = max(0, self.speed_idx - 1)
            consumed = True
        elif input_state.right_pressed:
            self.speed_idx = min(len(SPEEDS) - 1, self.speed_idx + 1)
            consumed = True

        if input_state.action_l or input_state.action_r:
            # Restart current knot animation
            self._restart()
            consumed = True

        return consumed

    def update(self, dt: float):
        self.time += dt
        speed = SPEEDS[self.speed_idx]

        # Feed rope up to the current step, then hold before the next one
        steps = self._current()['steps']
        goal = self._goal()
        if self.laid < goal:
            self.laid = min(goal, self.laid + dt * speed * self.ROPE_SPEED)
        else:
            self.frame_timer += dt * speed
            last = self.frame == len(steps) - 1
            if self.frame_timer >= (self.HOLD_DONE if last else self.HOLD):
                if last:
                    self._restart()
                else:
                    self.frame += 1
                    self.frame_timer = 0.0

        # Scroll text
        knot = self._current()
        self._name_scroll_x = self._advance_scroll(
            self._name_scroll_x, knot['name'], 48, dt, 18)
        self._desc_scroll_x = self._advance_scroll(
            self._desc_scroll_x, knot['desc'], 60, dt, 16)

    def _advance_scroll(self, scroll_x, text, avail_px, dt, speed):
        text_px = len(text) * 4
        if text_px > avail_px:
            scroll_x += dt * speed
            total = self.SCROLL_LEAD_IN + text_px + 20
            if scroll_x >= total:
                scroll_x -= total
        return scroll_x

    # ── Drawing ───────────────────────────────────────────────────

    def draw(self):
        d = self.display
        d.clear()

        knot = self._current()
        fam = knot['family']
        fam_color = FAMILY_COLORS[fam]

        # ── Header ──
        d.draw_rect(0, 0, 64, self.SEP1_Y, HEADER_BG)
        num_str = str(knot['num'])
        d.draw_text_small(1, self.NAME_Y, num_str, _dim(fam_color, 0.6))
        name_x = len(num_str) * 4 + 2
        self._draw_scrolling_text(d, name_x, self.NAME_Y,
                                  knot['name'], fam_color,
                                  self._name_scroll_x, 63 - name_x)
        self._draw_sep(d, self.SEP1_Y)

        # ── Animation area ──
        self._draw_animation(d, knot)
        self._draw_sep(d, self.SEP2_Y)

        # ── Description (scrolling) ──
        self._draw_scrolling_text(d, 2, self.DESC_Y,
                                  knot['desc'], TEXT_DIM,
                                  self._desc_scroll_x, 60)

        # ── Footer ──
        self._draw_sep(d, self.FOOT_SEP_Y)
        d.draw_rect(0, self.FOOT_SEP_Y + 1, 64, 6, HEADER_BG)
        pos_str = f'{self.knot_idx + 1}/{len(KNOTS)}'
        d.draw_text_small(1, self.FOOT_Y, pos_str, TEXT_DIM)
        spd_str = SPEED_LABELS[self.speed_idx]
        spd_px = len(spd_str) * 4
        d.draw_text_small(63 - spd_px, self.FOOT_Y, spd_str, TEXT_DIM)

    def _draw_animation(self, d, knot):
        dia = diagram(self.knot_idx)

        # Step label — below the animation area
        label = knot['steps'][self.frame][0]
        d.draw_text_small((64 - len(label) * 4) // 2, self.LABEL_Y, label, LABEL_DIM)

        if 'post' in knot:
            self._draw_post(d, knot['post'])
        if 'cleat' in knot:
            self._draw_cleat(d, knot['cleat'])

        for (x, y), color in dia.pixels(self.laid).items():
            if self.ANIM_TOP <= y <= self.ANIM_BOT and 0 <= x < 64:
                d.set_pixel(x, y, color)

        # Bright working end while the rope is moving
        if self.laid < dia.length:
            x, y, color, behind = dia.tip(self.laid)
            for q in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)):
                if not (behind and q in dia.solid):
                    d.set_pixel(q[0], q[1], color)

    def _draw_post(self, d, box):
        """Vertical post, lit from the left."""
        x0, y0, x1, y1 = box
        for x in range(x0, x1 + 1):
            f = 1.0 - 0.6 * (x - x0) / max(1, x1 - x0)
            c = _dim((95, 80, 60), f)
            for y in range(y0, y1 + 1):
                d.set_pixel(x, y, c)

    def _draw_cleat(self, d, box):
        """Cleat seen from above: a long bar with a bolted middle."""
        x0, y0, x1, y1 = box
        mid = (x0 + x1) // 2
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if x in (x0, x1) and y in (y0, y1):
                    continue
                d.set_pixel(x, y, (75, 80, 95) if y < y1 else (45, 48, 60))
        for bx in (mid - 5, mid + 5):
            d.set_pixel(bx, y0 + 1, (30, 32, 40))

    # ── Text helpers ──────────────────────────────────────────────

    def _draw_scrolling_text(self, d, start_x, y, text, color, scroll_x, avail_px):
        text_px = len(text) * 4
        if text_px <= avail_px:
            x = start_x + (avail_px - text_px) // 2
            d.draw_text_small(x, y, text, color)
        else:
            lead = self.SCROLL_LEAD_IN
            total = lead + text_px + 20
            sx = int(scroll_x) % total
            d.draw_text_clipped(start_x + lead - sx, y, text, color,
                                start_x, min(start_x + avail_px, 63))

    def _draw_sep(self, d, y):
        for x in range(64):
            d.set_pixel(x, y, SEP_COLOR)



# The 3x5 glyphs are the cabinet's own font, shared by every renderer. This
# module used to carry a private copy; the copies drifted, losing characters and
# drawing '(', ')' and '/' differently from the rest of the cabinet.
from arcade import _FONT_3X5 as _FONT  # noqa: E402
