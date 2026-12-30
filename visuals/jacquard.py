"""
Jacquard Loom Punch Card
========================
The Jacquard loom (1804) used punch cards to control the weaving of complex patterns.
One whole card sets one row of the cloth (a pick): it decides which warp threads are
raised. Cards were chained together in a continuous loop. Babbage later borrowed the
punched cards to control his Analytical Engine.

This visual focuses on the card-reading mechanism:
- Chain of punch cards feeding through the reader
- Visible holes in the cards (pattern of punched/unpunched positions)
- Needle array that passes through holes or is blocked
- Hook mechanism that raises/lowers based on needle position
- Cards advance one whole card per pick; the chain here weaves a diamond twill

Controls:
  Left/Right - Adjust speed (6 levels)
"""

import math
from . import Visual, Display, Colors, GRID_SIZE


# --- Color Palette (industrial) ---

# Punch card (aged paper/cardboard)
CARD_COLOR = (240, 230, 200)
CARD_SHADOW = (200, 190, 160)
CARD_EDGE = (180, 170, 140)

# Punched holes (reveal darkness behind)
HOLE_COLOR = (30, 25, 20)

# Dark iron (mechanism frame)
DARK_IRON = (70, 70, 80)
DARK_IRON_LIGHT = (90, 90, 100)
DARK_IRON_DARK = (50, 50, 60)

# Brass (needles, accents)
BRASS = (180, 150, 50)
BRASS_DIM = (140, 115, 35)
BRASS_BRIGHT = (210, 175, 70)

# Steel (hooks, springs)
STEEL = (160, 160, 170)
STEEL_LIGHT = (180, 180, 190)
STEEL_DARK = (120, 120, 130)

# Copper (wire, connecting rods)
COPPER = (180, 110, 50)
COPPER_DIM = (140, 85, 40)

# HUD
HUD_COLOR = (160, 160, 170)

# Binary indicator colors
BIT_ON = (100, 200, 100)   # Hole = 1 = through
BIT_OFF = (200, 100, 100)  # Solid = 0 = blocked


# --- Layout Constants ---

# Card dimensions
CARD_WIDTH = 40           # Width of visible card area
CARD_HEIGHT = 8           # Height of one card
CARD_PITCH = CARD_HEIGHT + 2
CARD_LEFT = 12            # X position of card left edge
CARD_RIGHT = CARD_LEFT + CARD_WIDTH

# Holes on a card: one per warp thread
HOLES_PER_CARD = 8
HOLE_SPACING = 4          # Pixels between hole centers
HOLE_SIZE = 2             # Hole width/height
FIRST_HOLE_X = CARD_LEFT + 6  # X of first hole center

# Reader mechanism
READER_Y = 32             # Y position of the reading head
READER_HEIGHT = 8         # Height of reader slot

# Needle array
NEEDLE_Y_TOP = READER_Y - 4
NEEDLE_Y_BOT = READER_Y + READER_HEIGHT + 4
NEEDLE_LENGTH = 16

# Hook array (right side)
HOOK_LEFT = CARD_RIGHT + 4
HOOK_WIDTH = 8
HOOK_Y = READER_Y

# Card chain for a diamond twill: one card per pick, hole = warp thread raised.
# The chain is a loop, so the pattern repeats up the cloth.
CARDS = [[hole == '1' for hole in card] for card in (
    '10000010',
    '11000110',
    '01101100',
    '00111000',
    '00010000',
    '00111000',
    '01101100',
    '11000110',
)]

# Share of each pick spent pressing the card; the rest moves the chain along
PRESS_FRAC = 0.6

# Speed levels (rows of cloth per second, one card each)
SPEED_RPS = [0.5, 1.0, 2.0, 3.0, 5.0, 8.0]


class Jacquard(Visual):
    name = "JACQUARD"
    description = "Punch card loom"
    category = "mechanics"
    GUIDE = {
        'desc': 'Punch cards controlling a weaving loom. One whole card sets one row of cloth: a hole lets a warp thread rise, solid card keeps it down. Babbage later borrowed the cards to control his Analytical Engine.',
        'credit': 'Joseph-Marie Jacquard, 1804',
        'legend': {
            'top right number': 'Cards read so far, which is also rows woven.',
            '#ROW/MIN': 'Rows of cloth woven per minute, one card each.',
            '1 / 0': 'The card being read: 1 is a hole (thread raised), 0 is solid.',
        },
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.speed_level = 3  # 1-6

        self.card_idx = 0      # Card at the reader
        self.phase = 0.0       # 0-1 through the current pick
        self.cards_read = 0

    def _press(self):
        """How far the needles are pressed into the card (0-1)."""
        if self.phase >= PRESS_FRAC:
            return 0.0
        return math.sin(self.phase / PRESS_FRAC * math.pi)

    def handle_input(self, input_state):
        consumed = False
        if input_state.right_pressed:
            self.speed_level = min(6, self.speed_level + 1)
            consumed = True
        elif input_state.left_pressed:
            self.speed_level = max(1, self.speed_level - 1)
            consumed = True
        return consumed

    def update(self, dt):
        self.time += dt

        self.phase += dt * SPEED_RPS[self.speed_level - 1]
        while self.phase >= 1.0:
            self.phase -= 1.0
            self.cards_read += 1
            self.card_idx = (self.card_idx + 1) % len(CARDS)

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)

        # Draw order: back to front
        self._draw_frame(d)
        self._draw_cards(d)
        self._draw_reader_mechanism(d)
        self._draw_needles(d)
        self._draw_hooks(d)
        self._draw_binary_display(d)
        self._draw_hud(d)

    def _draw_frame(self, d):
        """Draw the mechanism frame."""
        # Main frame outline
        d.draw_rect(CARD_LEFT - 4, 8, CARD_WIDTH + 8, 48, DARK_IRON)

        # Frame border highlights
        d.draw_line(CARD_LEFT - 4, 8, CARD_RIGHT + 3, 8, DARK_IRON_LIGHT)
        d.draw_line(CARD_LEFT - 4, 8, CARD_LEFT - 4, 55, DARK_IRON_LIGHT)
        d.draw_line(CARD_RIGHT + 3, 8, CARD_RIGHT + 3, 55, DARK_IRON_DARK)
        d.draw_line(CARD_LEFT - 4, 55, CARD_RIGHT + 3, 55, DARK_IRON_DARK)

        # Reader slot frame (darker area where cards pass through)
        d.draw_rect(CARD_LEFT - 2, READER_Y - 1, CARD_WIDTH + 4, READER_HEIGHT + 2, DARK_IRON_DARK)

        # Brass rivets on frame
        for y in [12, 28, 44]:
            d.set_pixel(CARD_LEFT - 3, y, BRASS)
            d.set_pixel(CARD_RIGHT + 2, y, BRASS)

    def _draw_cards(self, d):
        """Draw the chain of punch cards scrolling through."""
        # The chain holds still while a card is pressed, then moves up one card
        advance = max(0.0, (self.phase - PRESS_FRAC) / (1.0 - PRESS_FRAC))
        reader_y = READER_Y - int(advance * CARD_PITCH)
        for k in range(-3, 4):
            self._draw_single_card(d, reader_y + k * CARD_PITCH,
                                   CARDS[(self.card_idx + k) % len(CARDS)])

    def _draw_single_card(self, d, y, card_data):
        """Draw a single punch card."""
        # Card body (clipped to visible area)
        for cy in range(CARD_HEIGHT):
            draw_y = y + cy
            if 10 <= draw_y < 54:  # Clip to frame
                for cx in range(CARD_WIDTH):
                    # Card base color with slight texture
                    if (cx + cy) % 8 == 0:
                        color = CARD_SHADOW
                    else:
                        color = CARD_COLOR
                    d.set_pixel(CARD_LEFT + cx, draw_y, color)

        # Card edge (left)
        for cy in range(CARD_HEIGHT):
            draw_y = y + cy
            if 10 <= draw_y < 54:
                d.set_pixel(CARD_LEFT, draw_y, CARD_EDGE)

        # Card edge (top and bottom)
        if 10 <= y < 54:
            d.draw_line(CARD_LEFT, y, CARD_RIGHT - 1, y, CARD_EDGE)
        if 10 <= y + CARD_HEIGHT - 1 < 54:
            d.draw_line(CARD_LEFT, y + CARD_HEIGHT - 1, CARD_RIGHT - 1, y + CARD_HEIGHT - 1, CARD_EDGE)

        # Punch holes
        hole_y = y + CARD_HEIGHT // 2 - 1
        for hole_idx, is_punched in enumerate(card_data):
            hole_x = FIRST_HOLE_X + hole_idx * HOLE_SPACING
            if is_punched:
                for dy in range(HOLE_SIZE):
                    for dx in range(HOLE_SIZE):
                        if 10 <= hole_y + dy < 54:
                            d.set_pixel(hole_x + dx, hole_y + dy, HOLE_COLOR)

    def _draw_reader_mechanism(self, d):
        """Draw the card reader mechanism."""
        # Reader guides (brass rails)
        d.draw_line(CARD_LEFT - 1, READER_Y - 2, CARD_RIGHT, READER_Y - 2, BRASS)
        d.draw_line(CARD_LEFT - 1, READER_Y + READER_HEIGHT + 1, CARD_RIGHT, READER_Y + READER_HEIGHT + 1, BRASS)

        # Spring mechanism on left (card tensioner)
        spring_x = CARD_LEFT - 6
        for i in range(5):
            y = READER_Y + i * 2
            d.set_pixel(spring_x, y, STEEL)
            d.set_pixel(spring_x + 1, y + 1, STEEL_DARK)

    def _draw_needles(self, d):
        """Draw the needle array that probes the card."""
        # Needles extend from top, probe through card holes
        needle_probe_depth = int(4 * self._press())

        for i, is_through in enumerate(CARDS[self.card_idx]):
            nx = FIRST_HOLE_X + i * HOLE_SPACING

            # Needle body (vertical line)
            needle_top = READER_Y - 6
            needle_bot = READER_Y + needle_probe_depth

            # Draw needle
            for y in range(needle_top, needle_bot + 1):
                if is_through and y > READER_Y:
                    # Needle passes through hole
                    d.set_pixel(nx, y, BRASS_BRIGHT)
                else:
                    d.set_pixel(nx, y, BRASS)

            # Needle tip (brighter)
            d.set_pixel(nx, needle_bot, BRASS_BRIGHT)

            # Needle blocked indicator (when hitting solid card)
            if not is_through and needle_probe_depth > 1:
                # Show small "blocked" mark
                d.set_pixel(nx, READER_Y + 1, STEEL_LIGHT)

    def _draw_hooks(self, d):
        """Draw the hook mechanism that responds to needle positions."""
        # Hooks are lifted when needles pass through (hole = 1)
        hook_lift_amount = int(3 * self._press())

        for i, is_lifted in enumerate(CARDS[self.card_idx]):
            hx = HOOK_LEFT + 1
            hy_base = READER_Y - 2 + i * 2

            if i >= 4:
                # Second column of hooks
                hx = HOOK_LEFT + 5
                hy_base = READER_Y - 2 + (i - 4) * 2

            # Hook position
            if is_lifted:
                hy = hy_base - hook_lift_amount
                hook_color = COPPER
            else:
                hy = hy_base
                hook_color = COPPER_DIM

            # Draw hook (small L shape)
            d.set_pixel(hx, hy, hook_color)
            d.set_pixel(hx, hy + 1, hook_color)
            d.set_pixel(hx + 1, hy + 1, hook_color)

        # Hook frame
        d.draw_rect(HOOK_LEFT, READER_Y - 4, HOOK_WIDTH, 12, DARK_IRON, filled=False)
        d.draw_line(HOOK_LEFT + 4, READER_Y - 4, HOOK_LEFT + 4, READER_Y + 7, DARK_IRON_DARK)

    def _draw_binary_display(self, d):
        """Draw binary indicator showing the current card as 0s and 1s."""
        # Show the binary nature - hole = 1, solid = 0
        binary_y = 58

        for i, is_hole in enumerate(CARDS[self.card_idx]):
            bx = 8 + i * 6
            color = BIT_ON if is_hole else BIT_OFF

            # Draw 0 or 1
            if is_hole:
                # Draw "1"
                d.set_pixel(bx + 1, binary_y, color)
                d.set_pixel(bx, binary_y + 1, color)
                d.set_pixel(bx + 1, binary_y + 1, color)
                d.set_pixel(bx + 1, binary_y + 2, color)
                d.set_pixel(bx + 1, binary_y + 3, color)
                d.set_pixel(bx, binary_y + 4, color)
                d.set_pixel(bx + 1, binary_y + 4, color)
                d.set_pixel(bx + 2, binary_y + 4, color)
            else:
                # Draw "0"
                d.set_pixel(bx + 1, binary_y, color)
                d.set_pixel(bx, binary_y + 1, color)
                d.set_pixel(bx + 2, binary_y + 1, color)
                d.set_pixel(bx, binary_y + 2, color)
                d.set_pixel(bx + 2, binary_y + 2, color)
                d.set_pixel(bx, binary_y + 3, color)
                d.set_pixel(bx + 2, binary_y + 3, color)
                d.set_pixel(bx + 1, binary_y + 4, color)

    def _draw_hud(self, d):
        """Draw speed and card counter."""
        per_min = int(SPEED_RPS[self.speed_level - 1] * 60)
        d.draw_text_small(2, 2, f"{per_min}ROW/MIN", HUD_COLOR)

        # Card counter (right side)
        count = f"{self.cards_read % 10000}"
        d.draw_text_small(64 - 4 * len(count), 2, count, HUD_COLOR)
