"""Flavors - the flavor palette of each cuisine, measured from recipes.

Two pages for each of 20 cuisines:
  PALETTE  the five flavors that set it apart, and the three that most
           distinctively go together
  PROFILE  how often its recipes bring in something sweet, sour, hot, umami,
           herby or spiced

The numbers are shares of recipes in CulinaryDB. tools/build_flavor_palettes.py
works them out and says how.
"""

from . import Visual
from .flavor_data import CUISINES

REGIONS = ["EAST ASIA", "SE ASIA", "SOUTH ASIA", "AMERICAS", "EUROPE", "MIDEAST+AFRICA"]
REGION_COLORS = [
    (230, 80, 70),     # EAST ASIA = red
    (60, 200, 120),    # SE ASIA = green
    (240, 160, 40),    # SOUTH ASIA = saffron
    (80, 160, 230),    # AMERICAS = blue
    (190, 140, 220),   # EUROPE = lavender
    (220, 180, 70),    # MIDEAST+AFRICA = amber
]

PROFILE_ROWS = [
    ('SWEET', (255, 150, 170)),
    ('SOUR', (220, 220, 50)),
    ('HOT', (255, 70, 40)),
    ('UMAMI', (180, 110, 255)),
    ('HERB', (80, 210, 80)),
    ('SPICE', (240, 150, 50)),
]

HEADER_BG = (20, 20, 30)
SEP_COLOR = (50, 50, 70)
TEXT = (225, 225, 235)

_FIRST_IN_REGION = [next(i for i, c in enumerate(CUISINES) if c['region'] == r)
                    for r in range(len(REGIONS))]


def _dim(color, factor):
    return tuple(int(v * factor) for v in color)


class Flavors(Visual):
    name = "FLAVORS"
    description = "Flavor palettes of 20 cuisines"
    category = "cooking"
    GUIDE = {
        'desc': 'The flavor palette of 20 cuisines, measured from about 44,000 recipes. One page shows the five flavors that set a cuisine apart from the others and three that go together; the other shows how often its recipes are sweet, sour, hot, umami, herby or spiced. The recipes come mostly from English-language sites, so this is how each cuisine is written down there.',
        'credit': 'CulinaryDB, CoSyLab, IIIT-Delhi; method after Ahn et al. 2011',
        'controls': {
            'Left/Right': 'Change cuisine',
            'Up/Down': 'Jump between regions',
            'Button': 'Switch between palette and profile',
        },
        'legend': {
            'palette bars': 'Share of the cuisine\'s recipes that use that flavor. The most distinctive flavor is on top, even when another is more common.',
            'TOGETHER': 'Three flavors that mark out this cuisine when they appear in one recipe, and the share of recipes that have all three.',
            'SWEET to SPICE bars': 'Share of recipes with at least one sweet, sour, hot, umami, herb or spice ingredient.',
        },
    }

    PAGE_TIME = 8.0
    SCROLL_DELAY = 0.4
    SCROLL_RATE = 0.25
    BAR_W = 62

    def reset(self):
        self.time = 0.0
        self.idx = 0
        self.page = 0
        self.page_time = 0.0
        self.text_time = 0.0
        self._hold_dir = 0
        self._hold = 0.0

    def _go(self, idx):
        self.idx = idx % len(CUISINES)
        self.page_time = 0.0
        self.text_time = 0.0

    def handle_input(self, input_state) -> bool:
        if input_state.left_pressed or input_state.right_pressed:
            self._hold_dir = -1 if input_state.left_pressed else 1
            self._hold = 0.0
            self._go(self.idx + self._hold_dir)
            return True
        if not input_state.left and not input_state.right:
            self._hold_dir = 0
        if input_state.up_pressed or input_state.down_pressed:
            step = -1 if input_state.up_pressed else 1
            region = (CUISINES[self.idx]['region'] + step) % len(REGIONS)
            self._go(_FIRST_IN_REGION[region])
            return True
        if input_state.action_l or input_state.action_r:
            self.page = 1 - self.page
            self.page_time = 0.0
            self.text_time = 0.0
            return True
        return False

    def update(self, dt: float):
        self.time += dt
        self.page_time += dt
        self.text_time += dt
        if self.page_time >= self.PAGE_TIME:
            self.page = 1 - self.page
            self.page_time = 0.0
            self.text_time = 0.0
        if self._hold_dir:
            self._hold += dt
            while self._hold >= self.SCROLL_DELAY + self.SCROLL_RATE:
                self._hold -= self.SCROLL_RATE
                self._go(self.idx + self._hold_dir)

    def draw(self):
        d = self.display
        d.clear()
        c = CUISINES[self.idx]
        color = REGION_COLORS[c['region']]
        d.draw_rect(0, 0, 64, 7, HEADER_BG)
        self._centered(c['name'], 1, color)
        for x in range(64):
            d.set_pixel(x, 7, SEP_COLOR)
        if self.page == 0:
            self._draw_palette(c, color)
        else:
            self._draw_profile(c)

    def _draw_palette(self, c, color):
        for i, (name, pct) in enumerate(c['palette']):
            self._bar(9 + i * 7, name, pct, color)
        for x in range(64):
            self.display.set_pixel(x, 45, SEP_COLOR)
        self._centered(f"TOGETHER {c['trio_share']}%", 48, _dim(color, 0.7))
        self._scrolling(' + '.join(c['trio']), 56, TEXT)

    def _draw_profile(self, c):
        for i, ((name, color), pct) in enumerate(zip(PROFILE_ROWS, c['profile'])):
            self._bar(10 + i * 9, name, pct, color)

    def _bar(self, y, name, pct, color):
        d = self.display
        d.draw_rect(1, y, self.BAR_W, 6, _dim(color, 0.08))
        d.draw_rect(1, y, max(1, round(self.BAR_W * pct / 100)), 6, _dim(color, 0.42))
        d.draw_text_small(2, y, name, TEXT)
        num = str(pct)
        d.draw_text_small(63 - len(num) * 4, y, num, TEXT)

    def _centered(self, text, y, color):
        self.display.draw_text_small((65 - len(text) * 4) // 2, y, text, color)

    def _scrolling(self, text, y, color):
        width = len(text) * 4
        if width <= 62:
            self._centered(text, y, color)
            return
        # rest on the start, then move across once and come round again
        travel = max(0.0, self.text_time - 1.2) * 18
        gap = 16
        x = 2 - int(travel) % (width + gap)
        self.display.draw_text_clipped(x, y, text, color, 1, 63)
        self.display.draw_text_clipped(x + width + gap, y, text, color, 1, 63)


# The 3x5 glyphs are the cabinet's own font, shared by every renderer. This
# module used to carry a private copy; the copies drifted, losing characters and
# drawing '(', ')' and '/' differently from the rest of the cabinet.
from arcade import _FONT_3X5 as _FONT  # noqa: E402
