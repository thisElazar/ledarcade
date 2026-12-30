"""
Chladni Plates – Vibrating Plate Nodal Patterns
================================================
Sand settles at nodal lines on a vibrating plate,
revealing standing wave patterns.

Six plate shapes. Only the circle is a solved plate:
  Circle    — free-edge plate modes [J_m(kr) + C·I_m(kr)]·cos(mθ)
  Square    — Ritz's approximation: cos(nπx)cos(mπy) − cos(mπx)cos(nπy)
  Rectangle — the same formula stretched to 3:2
  Hexagon, Triangle, Annular — wave patterns that fit the outline, made for
              their looks and not solved from plate theory

Controls:
  Left/Right (held) - Sweep frequency continuously
  Up/Down (pressed) - Cycle plate shape
  Action            - Scatter sand
"""

import math
import random
from . import Visual, Display, Colors, GRID_SIZE

SHAPES = [
    ('SQUARE', 'square'),
    ('CIRCLE', 'circle'),
    ('RECTANGLE', 'rect'),
    ('HEXAGON', 'hex'),
    ('TRIANGLE', 'tri'),
    ('ANNULAR', 'ring'),
]

# Sand color palette — slight per-pixel variation for texture
SAND_COLORS = [
    (220, 190, 130),
    (240, 210, 150),
    (200, 170, 110),
    (230, 200, 140),
    (250, 220, 160),
]

PLATE_COLOR = (15, 12, 10)

DRAW_SIZE = 48
DRAW_OFFSET_X = (GRID_SIZE - DRAW_SIZE) // 2
DRAW_OFFSET_Y = 8

# Gaussian width controlling sand line thickness in amplitude space
LINE_SIGMA = 0.10

# ── Geometry constants ────────────────────────────────────────────
_S3 = math.sqrt(3)
_S3_2 = _S3 / 2.0

# Hexagon (flat-top, circumradius)
_HEX_R = 0.49
_HEX_HALF_H = _HEX_R * _S3_2   # half-height
_HEX_EDGE = _S3_2 * _HEX_R     # for angled-facet test

# Equilateral triangle (apex up, circumradius)
_TRI_R = 0.49
_TRI_V1 = (0.5, 0.5 - _TRI_R)                          # top
_TRI_V2 = (0.5 - _TRI_R * _S3_2, 0.5 + _TRI_R * 0.5)  # bottom-left
_TRI_V3 = (0.5 + _TRI_R * _S3_2, 0.5 + _TRI_R * 0.5)  # bottom-right
_TRI_DENOM = ((_TRI_V2[1] - _TRI_V3[1]) * (_TRI_V1[0] - _TRI_V3[0])
              + (_TRI_V3[0] - _TRI_V2[0]) * (_TRI_V1[1] - _TRI_V3[1]))
# Precompute coefficients for barycentric lambda calc
_TRI_A1 = _TRI_V2[1] - _TRI_V3[1]
_TRI_B1 = _TRI_V3[0] - _TRI_V2[0]
_TRI_A2 = _TRI_V3[1] - _TRI_V1[1]
_TRI_B2 = _TRI_V1[0] - _TRI_V3[0]
_TRI_INV_D = 1.0 / _TRI_DENOM

# Annular plate (ring) — radii in the r ∈ [0,1] space used by circle
_RING_INNER = 0.30
_RING_SPAN = 1.0 - _RING_INNER    # width of ring
_RING_INNER2 = (_RING_INNER * 0.5) ** 2  # squared inner radius in (cx,cy) space


class Chladni(Visual):
    name = "CHLADNI"
    # idle_exclude removed: auto-sweep makes it active on the attract screen
    description = "Vibrating plate nodal patterns"
    category = "science_bench"
    GUIDE = {
        'desc': 'Sand on a vibrating plate collects where the plate stands still, revealing standing wave patterns. The circle shows the true modes of a free round plate, and the square a classic approximation. The hexagon, triangle and ring are patterns in the same spirit, not solved plates.',
        'credit': 'Ernst Chladni, 1787',
        'legend': {
            'MODE #.#': 'Which pattern is showing. On the circle: how many still lines cross the center, then how many still rings.',
        },
    }

    # Sorted by n² + m², which sets the order of a square plate's pitches
    MODES = [
        (1, 2),  # 5
        (1, 3),  # 10
        (2, 3),  # 13
        (1, 4),  # 17
        (2, 4),  # 20
        (3, 4),  # 25
        (1, 5),  # 26
        (2, 5),  # 29
        (3, 5),  # 34
        (4, 5),  # 41
        (3, 7),  # 58
        (5, 6),  # 61
        (4, 7),  # 65
        (6, 7),  # 85
        (5, 8),  # 89
        (6, 8),  # 100
        (5, 9),  # 106
        (7, 8),  # 113
        (6, 9),  # 117
        (7, 9),  # 130
        (8, 9),  # 145
        (7,10),  # 149
        (9,10),  # 181
    ]

    # Free circular plate, Poisson's ratio 1/3: (diameters, circles) ->
    # (k, C, scale to unit peak). k and C solve the zero-moment and zero-force
    # conditions at the edge; pitch goes as k², given at the end of each line.
    CIRCLE_MODES = {
        (2, 0): (2.2915, 0.222872, 1.577),  # 5.25
        (0, 1): (3.0127, -0.0836072, 1.091),  # 9.08
        (3, 0): (3.4959, 0.0969584, 1.778),  # 12.22
        (1, 1): (4.5296, -0.0189841, 1.797),  # 20.52
        (4, 0): (4.6359, 0.0461764, 1.949),  # 21.49
        (5, 0): (5.7456, 0.0229981, 2.096),  # 33.01
        (2, 1): (5.9364, -0.00556386, 2.107),  # 35.24
        (0, 2): (6.2060, 0.00311566, 0.997),  # 38.51
        (6, 0): (6.8369, 0.011776, 2.228),  # 46.74
        (3, 1): (7.2740, -0.00186472, 2.305),  # 52.91
        (1, 2): (7.7372, 0.000704446, 1.716),  # 59.86
        (7, 0): (7.9156, 0.00614638, 2.346),  # 62.66
        (4, 1): (8.5650, -0.000679751, 2.472),  # 73.36
        (8, 0): (8.9851, 0.00325372, 2.455),  # 80.73
        (2, 2): (9.1857, 0.000189745, 2.054),  # 84.38
        (0, 3): (9.3712, -0.000127602, 1.000),  # 87.82
        (5, 1): (9.8224, -0.000262749, 2.621),  # 96.48
        (9, 0): (10.0474, 0.00174134, 2.555),  # 100.95
        (3, 2): (10.5782, 5.71551e-05, 2.301),  # 111.90
        (1, 3): (10.9094, -2.84312e-05, 1.719),  # 119.01
        (6, 1): (11.0542, -0.0001061, 2.756),  # 122.20
        (4, 2): (11.9297, 1.86237e-05, 2.501),  # 142.32
    }

    @staticmethod
    def _bessel(n, x, sign):
        """J_n(x) for sign -1, I_n(x) for sign +1, by power series."""
        half_x = x * 0.5
        if abs(half_x) < 1e-12:
            return 1.0 if n == 0 else 0.0
        # First term: (x/2)^n / n!
        term = 1.0
        for i in range(1, n + 1):
            term *= half_x / i
        total = term
        hx2 = sign * half_x * half_x
        for k in range(1, 30):
            term *= hx2 / (k * (n + k))
            total += term
            if abs(term) < abs(total) * 1e-12:
                break
        return total

    def _modes(self, shape):
        return list(self.CIRCLE_MODES) if shape == 'circle' else self.MODES

    # ── lifecycle ─────────────────────────────────────────────────

    def reset(self):
        self.time = 0.0
        self.shape_idx = 0
        self.frequency = 2.5
        self.label_timer = 0.0
        self.overlay_timer = 0.0
        self.settle = 1.0  # 0 = just scattered, 1 = settled

        self._init_texture()

    def _init_texture(self):
        """Per-pixel sand colour, grain, and scatter displacement field."""
        self.grain = [[random.uniform(0.8, 1.0)
                       for _ in range(DRAW_SIZE)] for _ in range(DRAW_SIZE)]
        self.pix_color = [[random.choice(SAND_COLORS)
                           for _ in range(DRAW_SIZE)] for _ in range(DRAW_SIZE)]
        self.disp_x = [[random.uniform(-0.3, 0.3)
                        for _ in range(DRAW_SIZE)] for _ in range(DRAW_SIZE)]
        self.disp_y = [[random.uniform(-0.3, 0.3)
                        for _ in range(DRAW_SIZE)] for _ in range(DRAW_SIZE)]

    # ── physics ───────────────────────────────────────────────────

    def _chladni_amp(self, x, y, n, m, shape):
        """Chladni amplitude at normalised (x, y) ∈ [0, 1]²."""
        if shape == 'circle':
            cx, cy = x - 0.5, y - 0.5
            r = math.sqrt(cx * cx + cy * cy) * 2.0  # r ∈ [0, 1]
            if r > 1.0:
                return 1.0
            theta = math.atan2(cy, cx)
            k, c, scale = self.CIRCLE_MODES[(n, m)]
            w = self._bessel(n, k * r, -1) + c * self._bessel(n, k * r, 1)
            return scale * w * math.cos(n * theta)

        if shape == 'rect':
            return (math.cos(n * math.pi * x) * math.cos(m * math.pi * y * 1.5)
                    - math.cos(m * math.pi * x) * math.cos(n * math.pi * y * 1.5))

        if shape == 'hex':
            cx, cy = x - 0.5, y - 0.5
            # Three axis projections at 120° intervals
            d1 = cx
            d2 = -0.5 * cx + _S3_2 * cy
            d3 = -0.5 * cx - _S3_2 * cy
            s = 3.0  # density scale
            return (math.cos(n * math.pi * d1 * s) * math.cos(m * math.pi * d2 * s)
                    - math.cos(m * math.pi * d1 * s) * math.cos(n * math.pi * d3 * s))

        if shape == 'tri':
            # Barycentric coordinates on equilateral triangle
            px, py = x - _TRI_V3[0], y - _TRI_V3[1]
            l1 = (_TRI_A1 * px + _TRI_B1 * py) * _TRI_INV_D
            l2 = (_TRI_A2 * px + _TRI_B2 * py) * _TRI_INV_D
            _sin = math.sin
            _pi = math.pi
            return (_sin(n * _pi * l1) * _sin(m * _pi * l2)
                    - _sin(m * _pi * l1) * _sin(n * _pi * l2))

        if shape == 'ring':
            cx, cy = x - 0.5, y - 0.5
            r = math.sqrt(cx * cx + cy * cy) * 2.0
            if r < _RING_INNER or r > 1.0:
                return 1.0
            theta = math.atan2(cy, cx)
            ring_r = (r - _RING_INNER) / _RING_SPAN
            return math.sin(n * math.pi * ring_r) * math.cos(m * theta)

        # Square — classic Chladni (Ritz antisymmetric combination)
        return (math.cos(n * math.pi * x) * math.cos(m * math.pi * y)
                - math.cos(m * math.pi * x) * math.cos(n * math.pi * y))

    # ── input ─────────────────────────────────────────────────────

    def handle_input(self, input_state) -> bool:
        consumed = False
        if input_state.left:
            self.frequency = max(0.0, self.frequency - 0.04)
            consumed = True
        if input_state.right:
            self.frequency += 0.04
            consumed = True
        if input_state.up_pressed:
            self.shape_idx = (self.shape_idx - 1) % len(SHAPES)
            self.overlay_timer = 2.5
            consumed = True
        if input_state.down_pressed:
            self.shape_idx = (self.shape_idx + 1) % len(SHAPES)
            self.overlay_timer = 2.5
            consumed = True
        if input_state.action_l or input_state.action_r:
            self._scatter()
            consumed = True
        return consumed

    def _scatter(self):
        """Randomise displacement field and restart settle animation."""
        self.settle = 0.0
        for py in range(DRAW_SIZE):
            for px in range(DRAW_SIZE):
                self.disp_x[py][px] = random.uniform(-0.3, 0.3)
                self.disp_y[py][px] = random.uniform(-0.3, 0.3)
                self.grain[py][px] = random.uniform(0.8, 1.0)

    # ── update / draw ─────────────────────────────────────────────

    def update(self, dt: float):
        self.time += dt
        self.label_timer += dt
        if self.overlay_timer > 0:
            self.overlay_timer = max(0.0, self.overlay_timer - dt)
        if self.settle < 1.0:
            self.settle = min(1.0, self.settle + dt * 0.4)  # ~2.5 s to settle

        # Auto-sweep frequency so patterns evolve on the attract screen
        self.frequency += dt * 0.15

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)

        shape_name, shape_key = SHAPES[self.shape_idx]

        # Resolve current mode blend once for the whole frame
        idx = self.frequency
        modes = self._modes(shape_key)
        i = int(idx) % len(modes)
        j = (i + 1) % len(modes)
        blend = idx - int(idx)
        n1, m1 = modes[i]
        n2, m2 = modes[j]
        inv_blend = 1.0 - blend

        # Scatter animation state
        disp_amt = (1.0 - self.settle) ** 2          # ease-in settle
        sigma = LINE_SIGMA + 0.25 * disp_amt         # wide → narrow
        inv_2s2 = 1.0 / (2.0 * sigma * sigma)

        # Local refs for hot loop
        _amp = self._chladni_amp
        _exp = math.exp
        DS1 = float(DRAW_SIZE - 1)

        for py in range(DRAW_SIZE):
            sy = DRAW_OFFSET_Y + py
            ny_base = py / DS1
            dy_row = self.disp_y[py]
            dx_row = self.disp_x[py]
            g_row = self.grain[py]
            c_row = self.pix_color[py]

            for px in range(DRAW_SIZE):
                nx_base = px / DS1

                # Plate boundary check
                if shape_key == 'circle':
                    cx = nx_base - 0.5
                    cy = ny_base - 0.5
                    if cx * cx + cy * cy > 0.25:
                        continue
                elif shape_key == 'hex':
                    ax = abs(nx_base - 0.5)
                    ay = abs(ny_base - 0.5)
                    if ax > _HEX_R or ay > _HEX_HALF_H or _S3_2 * ax + 0.5 * ay > _HEX_EDGE:
                        continue
                elif shape_key == 'tri':
                    tpx = nx_base - _TRI_V3[0]
                    tpy = ny_base - _TRI_V3[1]
                    tl1 = (_TRI_A1 * tpx + _TRI_B1 * tpy) * _TRI_INV_D
                    tl2 = (_TRI_A2 * tpx + _TRI_B2 * tpy) * _TRI_INV_D
                    if tl1 < 0 or tl2 < 0 or tl1 + tl2 > 1.0:
                        continue
                elif shape_key == 'ring':
                    cx = nx_base - 0.5
                    cy = ny_base - 0.5
                    r2 = cx * cx + cy * cy
                    if r2 > 0.25 or r2 < _RING_INNER2:
                        continue

                # Apply scatter displacement
                if disp_amt > 0.001:
                    nx = max(0.0, min(1.0, nx_base + dx_row[px] * disp_amt))
                    ny = max(0.0, min(1.0, ny_base + dy_row[px] * disp_amt))
                else:
                    nx, ny = nx_base, ny_base

                # Blended amplitude between adjacent modes
                a1 = _amp(nx, ny, n1, m1, shape_key)
                a2 = _amp(nx, ny, n2, m2, shape_key)
                amp = abs(a1 * inv_blend + a2 * blend)

                # Sand brightness: Gaussian peak at nodal lines (amp ≈ 0)
                bri = _exp(-amp * amp * inv_2s2) * g_row[px]

                sx = DRAW_OFFSET_X + px
                if bri > 0.02:
                    sc = c_row[px]
                    d.set_pixel(sx, sy, (int(sc[0] * bri),
                                         int(sc[1] * bri),
                                         int(sc[2] * bri)))
                else:
                    d.set_pixel(sx, sy, PLATE_COLOR)

        # ── HUD ───────────────────────────────────────────────────
        d.draw_text_small(2, 2, f"MODE {n1}.{m1}", (220, 190, 130))

        if self.overlay_timer > 0:
            alpha = min(1.0, self.overlay_timer / 0.5)
            oc = (int(220 * alpha), int(190 * alpha), int(130 * alpha))
            d.draw_text_small(2, 58, shape_name, oc)
        else:
            d.draw_text_small(2, 58, shape_name, Colors.WHITE)
