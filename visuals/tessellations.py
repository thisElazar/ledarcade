"""
TESSELLATIONS - Mathematical tilings
======================================
Six tiling patterns: triangles, squares, hexagons,
Cairo pentagons, Penrose rhombuses, and herringbone.
Five repeat, so one period is rasterised and wrapped. Penrose never
repeats, so the view wanders back and forth over one large patch.

Controls:
  Up/Down    - Cycle palette
  Left/Right - Adjust scroll speed
  Button     - Cycle tiling pattern
"""

import math
from . import Visual, Display, Colors, GRID_SIZE


MODE_NAMES = ['TRIANGLES', 'SQUARES', 'HEXAGONS', 'CAIRO', 'PENROSE', 'HERRINGBONE']

PALETTE_NAMES = ['WARM', 'COOL', 'EARTH', 'NEON', 'PASTEL', 'MONO']

PALETTES = [
    # Warm
    [(200, 80, 60), (220, 150, 50), (180, 120, 80), (240, 100, 70), (200, 180, 60), (160, 90, 50)],
    # Cool
    [(60, 100, 200), (80, 180, 180), (100, 140, 220), (50, 160, 200), (120, 100, 200), (70, 200, 160)],
    # Earth
    [(140, 100, 60), (100, 130, 70), (170, 140, 80), (120, 90, 50), (90, 120, 80), (160, 120, 70)],
    # Neon
    [(255, 50, 100), (50, 255, 150), (100, 50, 255), (255, 200, 50), (50, 200, 255), (255, 100, 255)],
    # Pastel
    [(220, 180, 180), (180, 220, 180), (180, 180, 220), (220, 220, 180), (180, 220, 220), (220, 180, 220)],
    # Monochrome
    [(60, 60, 60), (100, 100, 100), (140, 140, 140), (180, 180, 180), (80, 80, 80), (120, 120, 120)],
]


# ---------------------------------------------------------------------------
# Tilings. Each builder returns (width, height, tiles); a tile is
# (colour index, [(x, y), ...]). Repeating tilings give one period.
# ---------------------------------------------------------------------------

def _triangles():
    side, h = 14, 12            # equilateral height is 12.12
    tiles = []
    for j in range(6):
        for i in range(3):
            x, y = i * side + j * side / 2, j * h
            up = (i - j) % 3
            tiles.append((2 * up, [(x, y + h), (x + side, y + h), (x + side / 2, y)]))
            tiles.append((2 * up + 1, [(x + side / 2, y), (x + side * 1.5, y), (x + side, y + h)]))
    return 3 * side, 6 * h, tiles


def _squares():
    side = 10
    return 6 * side, 6 * side, [
        ((i + j) % 6, [(i * side, j * side), ((i + 1) * side, j * side),
                       ((i + 1) * side, (j + 1) * side), (i * side, (j + 1) * side)])
        for i in range(6) for j in range(6)]


def _hexagons():
    r, half = 8, 7              # regular half-height is 6.93
    tiles = []
    for q in range(6):
        for k in range(3):
            x, y = q * r * 1.5, (2 * k + q) * half
            tiles.append(((k - q) % 3 + 3 * (q % 2),
                          [(x - r, y), (x - r / 2, y - half), (x + r / 2, y - half),
                           (x + r, y), (x + r / 2, y + half), (x - r / 2, y + half)]))
    return 9 * r, 6 * half, tiles


def _cairo():
    """Square cells holding a bar, horizontal and vertical by turns, with the
    bar ends joined to the cell corners. Angles 120, 120, 90, 120, 90."""
    cell, half, e = 14, 7, 4    # e = distance from bar end to cell side (4.04)
    tiles = []
    for i in range(2):
        for j in range(2):
            x, y = i * cell, j * cell
            if (i + j) % 2 == 0:
                # Ends of the horizontal bar, reaching into left/right cells
                tiles.append((0, [(x, y), (x + e, y + half), (x, y + cell),
                                  (x - half, y + cell - e), (x - half, y + e)]))
                tiles.append((1, [(x + cell, y), (x + cell - e, y + half), (x + cell, y + cell),
                                  (x + cell + half, y + cell - e), (x + cell + half, y + e)]))
            else:
                tiles.append((3, [(x, y), (x + half, y + e), (x + cell, y),
                                  (x + cell - e, y - half), (x + e, y - half)]))
                tiles.append((4, [(x, y + cell), (x + half, y + cell - e), (x + cell, y + cell),
                                  (x + cell - e, y + cell + half), (x + e, y + cell + half)]))
    return 2 * cell, 2 * cell, tiles


def _herringbone():
    w, n = 5, 3                 # brick width in px, and length in widths
    tiles = []
    for k in range(2 * n):
        x, y = k * w, k * w
        tiles.append((2 * (k % 3), [(x, y), (x + n * w, y), (x + n * w, y + w), (x, y + w)]))
        tiles.append((2 * (k % 3) + 1, [(x, y + w), (x + w, y + w),
                                        (x + w, y + (n + 1) * w), (x, y + (n + 1) * w)]))
    return 2 * n * w, 2 * n * w, tiles


PENROSE_SIZE = 256
PENROSE_EDGE = 12.0
# Line offsets of the five families: they sum to 0, which makes the rhombs a
# Penrose tiling, and no three lines meet in a point.
PENROSE_GAMMA = (0.13, 0.29, -0.37, 0.41, -0.46)
PENROSE_DIRS = [(math.cos(2 * math.pi * k / 5), math.sin(2 * math.pi * k / 5)) for k in range(5)]


def _penrose():
    """De Bruijn's pentagrid: every crossing of two lines is one rhomb."""
    half = PENROSE_SIZE / 2
    reach = half * 1.45 / (2.5 * PENROSE_EDGE) + 2     # patch corner, in grid units
    n = int(reach) + 2
    margin = half + 2 * PENROSE_EDGE
    ring = (0, 1, 0, 1, 2)      # 3-colours each kind's ring of five orientations
    tiles = []
    for r in range(5):
        for s in range(r + 1, 5):
            (ax, ay), (bx, by) = PENROSE_DIRS[r], PENROSE_DIRS[s]
            det = ax * by - ay * bx
            step = s - r
            if step in (1, 4):      # 72 degrees: thick, between r and r+1
                colour = ring[r if step == 1 else s]
            else:                   # 144 degrees: thin, between r and r+2
                colour = 3 + ring[(3 * (r if step == 2 else s)) % 5]
            for kr in range(-n, n + 1):
                for ks in range(-n, n + 1):
                    p, q = kr - PENROSE_GAMMA[r], ks - PENROSE_GAMMA[s]
                    x, y = (p * by - q * ay) / det, (q * ax - p * bx) / det
                    if x * x + y * y > reach * reach:
                        continue
                    ks5 = [math.ceil(x * dx + y * dy + g)
                           for (dx, dy), g in zip(PENROSE_DIRS, PENROSE_GAMMA)]
                    ks5[r], ks5[s] = kr, ks
                    vx = sum(k * dx for k, (dx, _) in zip(ks5, PENROSE_DIRS)) * PENROSE_EDGE
                    vy = sum(k * dy for k, (_, dy) in zip(ks5, PENROSE_DIRS)) * PENROSE_EDGE
                    if abs(vx) > margin or abs(vy) > margin:
                        continue
                    vx, vy = vx + half, vy + half
                    ux, uy = ax * PENROSE_EDGE, ay * PENROSE_EDGE
                    wx, wy = bx * PENROSE_EDGE, by * PENROSE_EDGE
                    tiles.append((colour, [(vx, vy), (vx + ux, vy + uy),
                                           (vx + ux + wx, vy + uy + wy), (vx + wx, vy + wy)]))
    return PENROSE_SIZE, PENROSE_SIZE, tiles


BUILDERS = [_triangles, _squares, _hexagons, _cairo, _penrose, _herringbone]
PENROSE = MODE_NAMES.index('PENROSE')


def rasterise(width, height, tiles, wrap):
    """Give every pixel the index of the tile over its centre."""
    owner = [[-1] * width for _ in range(height)]
    for t, (_, pts) in enumerate(tiles):
        ys = [y for _, y in pts]
        for py in range(math.ceil(min(ys) - 0.5), math.ceil(max(ys) - 0.5)):
            cy = py + 0.5
            if not wrap and not 0 <= py < height:
                continue
            # Convex tile: the row crosses its outline twice
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= cy) != (y2 <= cy):
                    xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
            # Rounded so that neighbours agree on their shared edge
            lo, hi = round(min(xs) - 0.5, 6), round(max(xs) - 0.5, 6)
            row = owner[py % height]
            for px in range(math.ceil(lo), math.ceil(hi)):
                if wrap:
                    row[px % width] = t
                elif 0 <= px < width:
                    row[px] = t
    return owner


def _bounce(v, span):
    """Fold v into 0..span, reversing at each end."""
    v %= 2 * span
    return v if v <= span else 2 * span - v


class Tessellations(Visual):
    name = "TESSELLATIONS"
    description = "Mathematical tilings"
    category = "math"
    GUIDE = {
        'desc': 'Tile patterns that cover the plane without gaps or overlaps: the three regular tilings, Cairo pentagons, herringbone bricks, and Penrose rhombs, whose pattern never repeats.',
    }

    def reset(self):
        self.time = 0.0
        self.mode = 0
        self.palette_idx = 0
        self.overlay_timer = 0.0
        self.scroll_speed = 8.0
        self.scroll_x = 0.0
        self.scroll_y = 0.0
        self._rasters = {}
        self._raster(self.mode)

    def _raster(self, mode):
        """Colour-index rows for a tiling, built the first time it is shown."""
        if mode not in self._rasters:
            width, height, tiles = BUILDERS[mode]()
            owner = rasterise(width, height, tiles, wrap=mode != PENROSE)
            self._rasters[mode] = [[tiles[t][0] for t in row] for row in owner]
        return self._rasters[mode]

    def handle_input(self, input_state):
        consumed = False
        # Up/Down cycle palette (colors)
        if input_state.up_pressed:
            self.palette_idx = (self.palette_idx - 1) % len(PALETTES)
            self.overlay_timer = 2.0
            consumed = True
        if input_state.down_pressed:
            self.palette_idx = (self.palette_idx + 1) % len(PALETTES)
            self.overlay_timer = 2.0
            consumed = True
        # Left/Right adjust scroll speed
        if input_state.left:
            self.scroll_speed = max(-20, self.scroll_speed - 1)
            consumed = True
        if input_state.right:
            self.scroll_speed = min(20, self.scroll_speed + 1)
            consumed = True
        # Button cycles tiling pattern
        if input_state.action_l or input_state.action_r:
            self.mode = (self.mode + 1) % len(MODE_NAMES)
            self.overlay_timer = 2.0
            consumed = True
        return consumed

    def update(self, dt):
        self.time += dt
        if self.overlay_timer > 0:
            self.overlay_timer = max(0.0, self.overlay_timer - dt)
        self.scroll_x += self.scroll_speed * dt
        self.scroll_y += self.scroll_speed * 0.7 * dt

    def draw(self):
        d = self.display
        pal = PALETTES[self.palette_idx]
        rows = self._raster(self.mode)
        if self.mode == PENROSE:
            span = PENROSE_SIZE - GRID_SIZE
            ox = int(_bounce(self.scroll_x, span))
            oy = int(_bounce(self.scroll_y, span))
        else:
            ox, oy = int(self.scroll_x), int(self.scroll_y)
        height, width = len(rows), len(rows[0])

        for py in range(GRID_SIZE):
            row = rows[(py + oy) % height]
            for px in range(GRID_SIZE):
                d.set_pixel(px, py, pal[row[(px + ox) % width]])

        # Label
        d.draw_text_small(2, 58, MODE_NAMES[self.mode], Colors.WHITE)

        if self.overlay_timer > 0:
            alpha = min(1.0, self.overlay_timer / 0.5)
            c = (int(200 * alpha), int(200 * alpha), int(200 * alpha))
            d.draw_text_small(2, 2, MODE_NAMES[self.mode], c)
            d.draw_text_small(2, 9, PALETTE_NAMES[self.palette_idx],
                              (int(160 * alpha), int(160 * alpha), int(160 * alpha)))
