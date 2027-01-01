"""
My Visual - Drifting rings of color
===================================
A small complete visual to start from. Copy it to visuals/local/, rename the
file and the class, and change anything. Guide: docs/MAKE_YOUR_OWN.md.

Controls:
  Left/Right - Speed
  Up/Down    - Palette
  Button     - Change the number of centers
"""

import math

from visuals import Visual, Colors, GRID_SIZE

PALETTES = [
    ("SEA", (0, 40, 90), (60, 230, 200)),
    ("EMBER", (60, 0, 30), (255, 150, 30)),
    ("VIOLET", (20, 0, 70), (230, 110, 255)),
]


class MyVisual(Visual):
    name = "MY VISUAL"                  # menu name
    description = "Drifting rings of color"
    category = "digital"                # art, automata, digital, math, nature, music ...

    def reset(self):
        """Set the starting state. The base class calls this when it opens."""
        self.time = 0.0
        self.speed = 1.0
        self.palette = 0
        self.centers = 2

    def handle_input(self, input_state):
        """Optional. Return True if you used the input."""
        # These helpers step once per press, repeat while held, and show a label.
        if self.speed_input(input_state, 'speed', 0.25, 0.25, 3.0):
            return True
        down, up = self.pressed(input_state, 'down'), self.pressed(input_state, 'up')
        if down or up:
            self.palette = (self.palette + (1 if down else -1)) % len(PALETTES)
            self.show_label(PALETTES[self.palette][0])
            return True
        if input_state.action_l or input_state.action_r:
            self.centers = self.centers % 3 + 1
            return True
        return False

    def update(self, dt):
        """Move time on. dt is the seconds since last time, about 1/30."""
        self.time += dt * self.speed

    def draw(self):
        """Draw the whole screen, every frame."""
        t = self.time
        _, dark, light = PALETTES[self.palette]
        points = [(32 + 20 * math.cos(t * 0.3 + i * 2.1), 32 + 20 * math.sin(t * 0.4 + i * 2.1))
                  for i in range(self.centers)]
        # 2x2 blocks: a quarter of the sums, and the Pi is far slower than a laptop.
        for y in range(0, GRID_SIZE, 2):
            for x in range(0, GRID_SIZE, 2):
                wave = sum(math.sin(math.hypot(x - px, y - py) * 0.35 - t * 2) for px, py in points)
                mix = 0.5 + 0.5 * wave / self.centers
                color = tuple(int(a + (b - a) * mix) for a, b in zip(dark, light))
                self.display.draw_rect(x, y, 2, 2, color)
        self.draw_label()               # last, so it sits on top
