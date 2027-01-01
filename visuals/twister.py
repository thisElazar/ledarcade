"""
Twister - A solid column that twists
=====================================
A standing column turns on its axis while every row turns a little further than
the one below, so it winds up like a wrung cloth, unwinds and winds the other
way. The color bars are wrapped round it, and the far side is hidden.

Controls:
  Left/Right - Adjust rotation speed
  Up/Down    - Cycle color palette
  Button     - Next column: square, triangle or round
"""

import math
from typing import Tuple
from . import Visual, Display, Colors, GRID_SIZE


RADIUS = 22.0           # from the middle of the column to its corners, in pixels

# (name, flat sides or 0 for round, color bars all the way round)
SHAPES = (("SQUARE", 4, 8), ("TRIANGLE", 3, 6), ("ROUND", 0, 4))


def _light(facing):
    """Brightness of a surface. 0 points at us and the lamp is up to our left."""
    return 0.16 + 0.84 * max(0.0, math.cos(facing + 0.45)) ** 1.2


class Twister(Visual):
    name = "TWISTER"
    description = "Twisting column"
    category = "digital"
    GUIDE = {
        'desc': 'Color bars wrapped around a spinning column that winds itself up, unwinds and winds the other way. A demoscene staple: each row is just one slice of the column, turned a little further than the row next to it. The button changes the column from square to triangle to round.',
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.speed = 1.0
        self.palette_index = 0
        self.shape = 0

        # Available color palettes
        self.palettes = [
            self._palette_rainbow,
            self._palette_primary,
            self._palette_neon,
            self._palette_fire,
            self._palette_ice,
            self._palette_candy,
        ]
        self.palette_names = ["RAINBOW", "PRIMARY", "NEON", "FIRE", "ICE", "CANDY"]

    def _palette_rainbow(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Rainbow gradient across bars"""
        hue = bar_index / num_bars
        return self._hsv_to_rgb(hue, 1.0, 1.0)

    def _palette_primary(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Bold primary colors"""
        colors = [
            (255, 0, 0),    # Red
            (255, 255, 0),  # Yellow
            (0, 255, 0),    # Green
            (0, 255, 255),  # Cyan
            (0, 0, 255),    # Blue
            (255, 0, 255),  # Magenta
        ]
        return colors[bar_index % len(colors)]

    def _palette_neon(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Bright neon colors"""
        colors = [
            (255, 0, 128),   # Hot pink
            (0, 255, 128),   # Spring green
            (128, 0, 255),   # Purple
            (255, 128, 0),   # Orange
            (0, 128, 255),   # Sky blue
            (255, 255, 0),   # Yellow
        ]
        return colors[bar_index % len(colors)]

    def _palette_fire(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Fire/warm colors"""
        t = bar_index / num_bars
        if t < 0.33:
            return (255, int(200 * t / 0.33), 0)
        elif t < 0.66:
            return (255, 200 + int(55 * (t - 0.33) / 0.33), int(100 * (t - 0.33) / 0.33))
        else:
            return (255, 255, 100 + int(100 * (t - 0.66) / 0.34))

    def _palette_ice(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Cool ice/blue colors"""
        t = bar_index / num_bars
        r = int(100 + 155 * t)
        g = int(150 + 105 * t)
        b = 255
        return (r, g, b)

    def _palette_candy(self, bar_index: int, num_bars: int) -> Tuple[int, int, int]:
        """Candy/pastel stripes"""
        colors = [
            (255, 150, 200),  # Pink
            (255, 255, 255),  # White
            (150, 200, 255),  # Light blue
            (255, 255, 255),  # White
            (200, 255, 150),  # Light green
            (255, 255, 255),  # White
        ]
        return colors[bar_index % len(colors)]

    def _hsv_to_rgb(self, h: float, s: float, v: float) -> Tuple[int, int, int]:
        """Convert HSV to RGB. h, s, v in range [0, 1]"""
        if s == 0:
            val = int(v * 255)
            return (val, val, val)

        h = h * 6.0
        i = int(h)
        f = h - i
        p = v * (1 - s)
        q = v * (1 - s * f)
        t = v * (1 - s * (1 - f))

        i = i % 6
        if i == 0:
            r, g, b = v, t, p
        elif i == 1:
            r, g, b = q, v, p
        elif i == 2:
            r, g, b = p, v, t
        elif i == 3:
            r, g, b = p, q, v
        elif i == 4:
            r, g, b = t, p, v
        else:
            r, g, b = v, p, q

        return (int(r * 255), int(g * 255), int(b * 255))

    def handle_input(self, input_state) -> bool:
        consumed = False

        # Speed control
        if self.speed_input(input_state, 'speed', 0.1, 0.2, 2.0):
            consumed = True

        # Palette cycling
        if input_state.up_pressed:
            self.palette_index = (self.palette_index + 1) % len(self.palettes)
            consumed = True
        if input_state.down_pressed:
            self.palette_index = (self.palette_index - 1) % len(self.palettes)
            consumed = True

        if input_state.action_l or input_state.action_r:
            self.shape = (self.shape + 1) % len(SHAPES)
            self.show_label(SHAPES[self.shape][0])
            consumed = True

        return consumed

    def update(self, dt: float):
        self.time += dt * self.speed

    def _angle(self, y):
        """How far the column has turned at this row."""
        t = self.time
        up = (y - GRID_SIZE / 2) / GRID_SIZE
        wind = 3.4 * math.sin(t * 0.45)             # wound one way, then the other
        ripple = 0.5 * math.sin(t * 0.8 + up * 5)   # not all of it at once
        return t * 0.9 + up * wind + ripple

    def _slice(self, angle, sides, bars):
        """One row of the column: [(left, right, bar, brightness)] edges in
        pixels. Only the parts facing us."""
        out = []
        if sides:
            per_face = bars // sides
            step = 2 * math.pi / sides
            corners = [RADIUS * math.sin(angle + k * step) for k in range(sides + 1)]
            for k in range(sides):
                left, right = corners[k], corners[k + 1]
                if right <= left:
                    continue                        # facing away
                light = _light(angle + (k + 0.5) * step)
                width = (right - left) / per_face
                for b in range(per_face):
                    out.append((left + b * width, left + (b + 1) * width,
                                k * per_face + b, light))
        else:
            step = 2 * math.pi / bars
            for k in range(bars):
                # From edge to edge of the side we can see; None means the
                # brightness follows the curve (see draw)
                a = (angle + k * step + math.pi) % (2 * math.pi) - math.pi
                for start in (a, a - 2 * math.pi):
                    near = max(start, -math.pi / 2)
                    far = min(start + step, math.pi / 2)
                    if far > near:
                        out.append((RADIUS * math.sin(near), RADIUS * math.sin(far),
                                    k, None))
        return out

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)
        _, sides, bars = SHAPES[self.shape]
        palette = self.palettes[self.palette_index]
        colors = [palette(b, bars) for b in range(bars)]
        rounded = [_light(math.asin(max(-1.0, min(1.0, (x + 0.5 - GRID_SIZE / 2) / RADIUS))))
                   for x in range(GRID_SIZE)]
        for y in range(GRID_SIZE):
            row = {}
            for left, right, bar, light in self._slice(self._angle(y), sides, bars):
                left += GRID_SIZE / 2
                right += GRID_SIZE / 2
                r, g, b = colors[bar]
                for x in range(int(left), int(math.ceil(right))):
                    # Share a pixel between the two bars that meet in it
                    cover = (min(right, x + 1) - max(left, x)) * (
                        rounded[x] if light is None else light)
                    pr, pg, pb = row.get(x, (0.0, 0.0, 0.0))
                    row[x] = (pr + r * cover, pg + g * cover, pb + b * cover)
            for x, color in row.items():
                d.set_pixel(x, y, tuple(min(255, int(c)) for c in color))
        self.draw_label()
