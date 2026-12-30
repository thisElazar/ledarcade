"""Flavors - Regional cuisine flavor profiles on 64x64 LED matrix.

Each cuisine shows typical ingredients, then sorts them by the five tastes:
which ones bring sweet, sour, salty, spicy or umami. Nothing is measured.
"""

from . import Visual

# ── Regions ─────────────────────────────────────────────────────────
REGIONS = ["EAST ASIA", "SE ASIA", "SOUTH ASIA", "AMERICAS", "EUROPE", "MIDEAST"]
REGION_COLORS = [
    (220, 60, 60),     # EAST ASIA = red
    (60, 200, 120),    # SE ASIA = green
    (240, 160, 40),    # SOUTH ASIA = saffron
    (80, 160, 220),    # AMERICAS = blue
    (180, 140, 200),   # EUROPE = lavender
    (200, 160, 60),    # MIDEAST = amber
]

HEADER_BG = (20, 20, 30)
TEXT_DIM = (100, 100, 120)
SEP_COLOR = (50, 50, 70)

# Taste row labels and colors
TASTE_LABELS = ['SWT', 'SOR', 'SLT', 'SPC', 'UMA']
TASTE_COLORS = [
    (255, 160, 40),    # SWEET = warm orange
    (100, 220, 60),    # SOUR = bright green
    (220, 220, 240),   # SALTY = white
    (255, 60, 40),     # SPICY = red
    (160, 80, 255),    # UMAMI = purple
]

# What each ingredient plainly brings. Aromatics, fats and mild spices that are
# none of the five are left out, so a taste nothing brings shows as '-'.
INGREDIENT_TASTES = {
    'SOY': ('SLT', 'UMA'),
    'MISO': ('SLT', 'UMA'),
    'MIRIN': ('SWT',),
    'DASHI': ('UMA',),
    'WASABI': ('SPC',),
    'GINGER': ('SPC',),
    'HOISIN': ('SWT', 'SLT'),
    'CHILI OIL': ('SPC',),
    'GOCHUJANG': ('SWT', 'SLT', 'SPC', 'UMA'),
    'GOCHUGARU': ('SPC',),
    'KIMCHI': ('SOR', 'SLT', 'SPC'),
    'FISH SAUCE': ('SLT', 'UMA'),
    'LIME': ('SOR',),
    'COCONUT': ('SWT',),
    'CHILI': ('SPC',),
    'YOGURT': ('SOR',),
    'SCOTCH BONNET': ('SPC',),
    'WINE': ('SOR',),
    'MUSHROOMS': ('UMA',),
    'TOMATOES': ('SOR', 'UMA'),
    'PARMESAN': ('SLT', 'UMA'),
    'LEMON': ('SOR',),
    'SHERRY VINEGAR': ('SOR',),
    'SUMAC': ('SOR',),
    'POMEGRANATE': ('SWT', 'SOR'),
    'HARISSA': ('SPC',),
    'PRESERVED LEMON': ('SOR', 'SLT'),
    'HONEY': ('SWT',),
}

# Names too long for a taste row (12 characters)
SHORT_NAMES = {
    'SCOTCH BONNET': 'BONNET CHILI',
    'SHERRY VINEGAR': 'SHERRY VIN.',
    'PRESERVED LEMON': 'PRES. LEMON',
}

# ── Cuisine data ────────────────────────────────────────────────────
CUISINES = [
    # EAST ASIA (region 0)
    {'name': 'JAPANESE', 'region': 0, 'num': 1,
     'ingredients': 'SOY + MISO + MIRIN + DASHI + SESAME + GINGER + WASABI'},
    {'name': 'CHINESE', 'region': 0, 'num': 2,
     'ingredients': 'SOY + SESAME OIL + GINGER + GARLIC + FIVE-SPICE + HOISIN + CHILI OIL'},
    {'name': 'KOREAN', 'region': 0, 'num': 3,
     'ingredients': 'GOCHUJANG + GOCHUGARU + SESAME + SOY + GARLIC + GINGER + KIMCHI'},

    # SE ASIA (region 1)
    {'name': 'THAI', 'region': 1, 'num': 4,
     'ingredients': 'LEMONGRASS + FISH SAUCE + LIME + COCONUT + CHILI + BASIL'},
    {'name': 'VIETNAMESE', 'region': 1, 'num': 5,
     'ingredients': 'FISH SAUCE + LIME + HERBS + CHILI + RICE NOODLES + LEMONGRASS'},

    # SOUTH ASIA (region 2)
    {'name': 'INDIAN', 'region': 2, 'num': 6,
     'ingredients': 'TURMERIC + CUMIN + CORIANDER + GARAM MASALA + GINGER + GARLIC + YOGURT'},

    # AMERICAS (region 3)
    {'name': 'MEXICAN', 'region': 3, 'num': 7,
     'ingredients': 'CUMIN + CHILI + LIME + CILANTRO + GARLIC + OREGANO + AVOCADO'},
    {'name': 'CARIBBEAN', 'region': 3, 'num': 8,
     'ingredients': 'ALLSPICE + SCOTCH BONNET + NUTMEG + CINNAMON + RUM + COCONUT + LIME'},

    # EUROPE (region 4)
    {'name': 'FRENCH', 'region': 4, 'num': 9,
     'ingredients': 'BUTTER + SHALLOTS + THYME + TARRAGON + CREAM + WINE + MUSHROOMS'},
    {'name': 'ITALIAN', 'region': 4, 'num': 10,
     'ingredients': 'GARLIC + BASIL + OREGANO + EVOO + TOMATOES + PARMESAN + LEMON'},
    {'name': 'SPANISH', 'region': 4, 'num': 11,
     'ingredients': 'EVOO + SAFFRON + SMOKED PAPRIKA + GARLIC + SHERRY VINEGAR + ALMONDS'},

    # MIDEAST (region 5)
    {'name': 'MIDDLE EASTERN', 'region': 5, 'num': 12,
     'ingredients': 'SUMAC + ZAATAR + CUMIN + TAHINI + POMEGRANATE + YOGURT + MINT'},
    {'name': 'MOROCCAN', 'region': 5, 'num': 13,
     'ingredients': 'RAS EL HANOUT + HARISSA + PRESERVED LEMON + SAFFRON + HONEY + ALMONDS'},
]

# Build per-region index
_REGION_CUISINES = [[] for _ in range(len(REGIONS))]
for _i, _c in enumerate(CUISINES):
    _REGION_CUISINES[_c['region']].append(_i)


def ingredients_by_taste(cuisine):
    """Sort a cuisine's own ingredients under the five taste labels."""
    names = cuisine['ingredients'].split(' + ')
    return [[n for n in names if label in INGREDIENT_TASTES.get(n, ())]
            for label in TASTE_LABELS]


def _dim(color, factor=0.4):
    return (int(color[0] * factor), int(color[1] * factor), int(color[2] * factor))


class Flavors(Visual):
    name = "FLAVORS"
    description = "Which ingredients bring which taste"
    category = "cooking"
    GUIDE = {
        'desc': 'Typical ingredients of 13 cuisines in 6 regions, sorted by the taste they bring: sweet, sour, salty, spicy or umami. A short, informal list for each cuisine, not a measurement; a dash means none of the ingredients listed.',
        'controls': {
            'Left/Right': 'Cycle through entries',
            'Up/Down': 'Jump between regions',
            'Button': 'Reset scrolling to start',
        },
        'legend': {
            'SWT': 'Listed ingredients that bring sweetness.',
            'SOR': 'Listed ingredients that bring sourness.',
            'SLT': 'Listed ingredients that bring saltiness.',
            'SPC': 'Listed ingredients that bring heat.',
            'UMA': 'Listed ingredients that bring umami.',
            '#/#': 'Right: position within region. Left: overall position (1-13).',
            'cuisine # in header': 'Cuisine\'s number in the overall 1-13 list.',
        },
    }

    SCROLL_DELAY = 0.4
    SCROLL_RATE = 0.12
    SCROLL_LEAD_IN = 30

    # Layout Y positions
    NAME_Y = 1
    SEP1_Y = 7
    INGR_Y = 9
    SEP2_Y = 15
    ROW_START_Y = 17   # first taste row
    ROW_SPACING = 6    # 5px text row + 1px gap
    SEP3_Y = 47
    REGION_Y = 49
    FOOT_SEP_Y = 57
    FOOT_Y = 59
    ROW_CYCLE = 1.8    # seconds per ingredient in a taste row

    def reset(self):
        self.time = 0.0
        self.idx = 0
        self._name_scroll_x = 0.0
        self._ingr_scroll_x = 0.0
        self.row_time = 0.0
        self._scroll_dir = 0
        self._scroll_hold = 0.0
        self._scroll_accum = 0.0

    def _current(self):
        return CUISINES[self.idx % len(CUISINES)]

    def _step(self, direction):
        self.idx = (self.idx + direction) % len(CUISINES)
        self._name_scroll_x = 0.0
        self._ingr_scroll_x = 0.0
        self.row_time = 0.0

    def _jump_region(self, direction):
        cur = self._current()['region']
        target = (cur + direction) % len(REGIONS)
        if _REGION_CUISINES[target]:
            self.idx = _REGION_CUISINES[target][0]
        self._name_scroll_x = 0.0
        self._ingr_scroll_x = 0.0
        self.row_time = 0.0

    def handle_input(self, input_state) -> bool:
        consumed = False

        if input_state.left_pressed:
            self._step(-1)
            self._scroll_dir = -1
            self._scroll_hold = 0.0
            self._scroll_accum = 0.0
            consumed = True
        elif input_state.right_pressed:
            self._step(1)
            self._scroll_dir = 1
            self._scroll_hold = 0.0
            self._scroll_accum = 0.0
            consumed = True

        if not input_state.left and not input_state.right:
            self._scroll_dir = 0

        if input_state.up_pressed:
            self._jump_region(-1)
            consumed = True
        elif input_state.down_pressed:
            self._jump_region(1)
            consumed = True

        if input_state.action_l or input_state.action_r:
            self._name_scroll_x = 0.0
            self._ingr_scroll_x = 0.0
            self.row_time = 0.0
            consumed = True

        return consumed

    def update(self, dt: float):
        self.time += dt
        self.row_time += dt

        if self._scroll_dir != 0:
            self._scroll_hold += dt
            if self._scroll_hold >= self.SCROLL_DELAY:
                self._scroll_accum += dt
                while self._scroll_accum >= self.SCROLL_RATE:
                    self._scroll_accum -= self.SCROLL_RATE
                    self._step(self._scroll_dir)


        c = self._current()
        self._name_scroll_x = self._advance_scroll(
            self._name_scroll_x, c['name'], 48, dt, 18)
        self._ingr_scroll_x = self._advance_scroll(
            self._ingr_scroll_x, c['ingredients'], 60, dt, 16)

    def _advance_scroll(self, scroll_x, text, avail_px, dt, speed):
        text_px = len(text) * 4
        if text_px > avail_px:
            scroll_x += dt * speed
            total = self.SCROLL_LEAD_IN + text_px + 20
            if scroll_x >= total:
                scroll_x -= total
        return scroll_x

    def draw(self):
        d = self.display
        d.clear()

        c = self._current()
        region = c['region']
        region_color = REGION_COLORS[region]

        # ── Header: cuisine name ──
        d.draw_rect(0, 0, 64, self.SEP1_Y, HEADER_BG)
        num_str = str(c['num'])
        d.draw_text_small(1, self.NAME_Y, num_str, _dim(region_color, 0.6))

        name_start_x = len(num_str) * 4 + 2
        self._draw_scrolling_text(d, name_start_x, self.NAME_Y,
                                  c['name'], region_color,
                                  self._name_scroll_x, 63 - name_start_x)

        # ── Sep 1 ──
        self._draw_sep(d, self.SEP1_Y)

        # ── Ingredients (scrolling) ──
        self._draw_scrolling_text(d, 2, self.INGR_Y,
                                  c['ingredients'], (180, 180, 200),
                                  self._ingr_scroll_x, 60)

        # ── Sep 2 ──
        self._draw_sep(d, self.SEP2_Y)

        # ── Taste rows ──
        turn = int(self.row_time / self.ROW_CYCLE)
        for i, names in enumerate(ingredients_by_taste(c)):
            y = self.ROW_START_Y + i * self.ROW_SPACING
            color = TASTE_COLORS[i]
            d.draw_text_small(1, y, TASTE_LABELS[i], _dim(color, 0.6))
            if names:
                name = names[turn % len(names)]
                d.draw_text_small(15, y, SHORT_NAMES.get(name, name), color)
            else:
                d.draw_text_small(15, y, '-', _dim(color, 0.4))

        # ── Sep 3 ──
        self._draw_sep(d, self.SEP3_Y)

        # ── Region name, taking turns with what the rows are (centered, dimmed) ──
        region_name = REGIONS[region] if turn % 4 < 2 else 'BY INGREDIENT'
        region_name_px = len(region_name) * 4
        region_x = (64 - region_name_px) // 2
        d.draw_text_small(region_x, self.REGION_Y, region_name, _dim(region_color, 0.35))

        # ── Footer ──
        self._draw_sep(d, self.FOOT_SEP_Y)
        d.draw_rect(0, self.FOOT_SEP_Y + 1, 64, 6, HEADER_BG)

        pos_str = f'{self.idx + 1}/{len(CUISINES)}'
        d.draw_text_small(1, self.FOOT_Y, pos_str, TEXT_DIM)

        # Region position right-aligned
        reg_list = _REGION_CUISINES[region]
        reg_pos = reg_list.index(self.idx) + 1 if self.idx in reg_list else 1
        reg_str = f'{reg_pos}/{len(reg_list)}'
        reg_str_px = len(reg_str) * 4
        d.draw_text_small(63 - reg_str_px, self.FOOT_Y, reg_str, region_color)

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
