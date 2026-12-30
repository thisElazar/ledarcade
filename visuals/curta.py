"""
Curta Calculator
================
The legendary handheld mechanical calculator invented by Curt Herzstark.
One central stepped drum turns with the crank and meshes with a small gear
for each digit. Seen from above: the drum's block of teeth sweeps past the
gears, and each gear picks up as many teeth as the digit set on its slider.
The result register adds the set number once per turn.

Controls:
  Left/Right - Adjust crank speed (5 levels)
"""

import math
from . import Visual, Display, Colors, GRID_SIZE


# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
STEEL = (180, 180, 190)        # Main steel/chrome
STEEL_DARK = (110, 110, 120)   # Darker steel accents
IRON = (80, 80, 90)            # Dark iron/shadow
BRASS = (200, 170, 50)         # Brass highlights (crank, pins)
HOUSING = (50, 50, 55)         # Dark housing/body
HOUSING_LIGHT = (70, 70, 75)   # Housing highlight
DRUM_COLOR = (160, 160, 170)   # Stepped drum color
DRUM_DARK = (100, 100, 110)    # Drum shadow
TOOTH_COLOR = (220, 220, 230)  # Tooth tips (bright)
COUNTER_BG = (30, 30, 35)      # Counter wheel background
COUNTER_FG = (255, 255, 255)   # Counter digits
CRANK_COLOR = (200, 170, 50)   # Crank handle (brass)
HUD_COLOR = (160, 160, 170)    # HUD text

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------
CX, CY = 32, 36       # Shared axis of housing, drum and crank
HOUSING_R = 19
DRUM_R = 8            # Stepped drum body
GEAR_ORBIT = 14       # Digit gears sit round the drum at this distance
GEAR_R = 2

# Counter display at top
COUNTER_Y = 4
COUNTER_HEIGHT = 10
NUM_DIGITS = 8

# Crank reaches just past the housing
CRANK_R = 20

# The drum carries a block of nine teeth of stepped lengths
NUM_TEETH = 9
TOOTH_STEP = math.radians(12)

# Number set on the sliders
SETTING = 137

# Speed levels (cranks per minute)
SPEED_LEVELS = [15, 30, 60, 90, 120]


class Curta(Visual):
    name = "CURTA"
    description = "Mechanical calculator"
    category = "mechanics"
    GUIDE = {
        'desc': "Curt Herzstark's handheld mechanical calculator, designed while imprisoned in Buchenwald. One stepped drum turns inside a pepper-grinder housing, driving a small gear for each digit.",
        'credit': 'Curt Herzstark, 1948',
        'legend': {
            'counter number': 'The running total in the result register; each full crank turn adds the set number.',
            '+137': 'The number set on the sliders: multiplying is just adding it again and again.',
            '#OPM': 'Crank speed measured in operations per minute.',
        },
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.crank_angle = 0.0        # Crank rotation in radians
        self.speed_level = 2          # 1-5 (index into SPEED_LEVELS)
        self.cpm = SPEED_LEVELS[self.speed_level]  # Cranks per minute
        self.counter_value = 0        # The accumulator value
        self.last_revolution = 0      # Track completed revolutions

    def handle_input(self, input_state):
        consumed = False
        if input_state.right_pressed:
            self.speed_level = min(len(SPEED_LEVELS) - 1, self.speed_level + 1)
            self.cpm = SPEED_LEVELS[self.speed_level]
            consumed = True
        elif input_state.left_pressed:
            self.speed_level = max(0, self.speed_level - 1)
            self.cpm = SPEED_LEVELS[self.speed_level]
            consumed = True
        return consumed

    def update(self, dt):
        self.time += dt

        # Rotate crank
        omega = (self.cpm / 60.0) * 2.0 * math.pi
        self.crank_angle += omega * dt

        # Count revolutions for counter increment
        current_revolution = int(self.crank_angle / (2.0 * math.pi))
        if current_revolution > self.last_revolution:
            # Each full crank rotation adds the number on the sliders
            self.counter_value += SETTING * (current_revolution - self.last_revolution)
            # Wrap at 8 digits
            self.counter_value = self.counter_value % 100000000
            self.last_revolution = current_revolution

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)

        # Draw order: back to front

        # 1. Housing/body (cylindrical body of calculator)
        self._draw_housing(d)

        # 2. Counter display at top
        self._draw_counter(d)

        # 3. Stepped drum and digit gears (the heart of the mechanism)
        self._draw_gears(d)
        self._draw_drum(d)

        # 4. Crank mechanism
        self._draw_crank(d)

        # 5. HUD
        self._draw_hud(d)

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_housing(self, d):
        """Draw the round housing, cut across."""
        d.draw_circle(CX, CY, HOUSING_R, HOUSING, filled=True)
        d.draw_circle(CX, CY, HOUSING_R, HOUSING_LIGHT, filled=False)
        d.draw_circle(CX, CY, HOUSING_R - 2, IRON, filled=False)

    def _draw_counter(self, d):
        """Draw the result counter wheels at the top."""
        # Counter background
        counter_left = 8
        counter_width = 48
        d.draw_rect(counter_left, COUNTER_Y, counter_width, COUNTER_HEIGHT, COUNTER_BG)

        # Border
        d.draw_rect(counter_left, COUNTER_Y, counter_width, COUNTER_HEIGHT, STEEL_DARK, filled=False)

        # Format counter value as 8 digits
        value_str = f"{self.counter_value:08d}"

        # Draw each digit with a wheel appearance
        digit_width = 5
        digit_start_x = counter_left + 4

        for i, digit in enumerate(value_str):
            dx = digit_start_x + i * digit_width

            # Digit wheel separator line
            if i > 0:
                d.draw_line(dx - 1, COUNTER_Y + 1, dx - 1, COUNTER_Y + COUNTER_HEIGHT - 2, IRON)

            # Draw the digit
            d.draw_text_small(dx, COUNTER_Y + 3, digit, COUNTER_FG)

        # Wheel rotation indicator (subtle animation)
        # Show tick marks that rotate with crank
        tick_y = COUNTER_Y + COUNTER_HEIGHT - 2
        tick_offset = int((self.crank_angle * 2) % 5)
        for i in range(NUM_DIGITS):
            tx = digit_start_x + i * digit_width + tick_offset % 3
            if 0 <= tx < GRID_SIZE:
                d.set_pixel(tx, tick_y, STEEL_DARK)

    def _gear_steps(self, i):
        """Teeth gear i has picked up so far: its digit once per drum turn,
        gained while the tooth block sweeps past."""
        digit = SETTING // 10 ** i % 10
        turns = (self.crank_angle - self._gear_angle(i)) / (2.0 * math.pi)
        whole = math.floor(turns)
        swept = (turns - whole) * 2.0 * math.pi / TOOTH_STEP
        return whole * digit + min(digit, swept)

    @staticmethod
    def _gear_angle(i):
        return (i + 0.5) * 2.0 * math.pi / NUM_DIGITS

    def _draw_gears(self, d):
        """Draw the ring of digit gears round the drum."""
        for i in range(NUM_DIGITS):
            a = self._gear_angle(i)
            gx = int(round(CX + GEAR_ORBIT * math.sin(a)))
            gy = int(round(CY - GEAR_ORBIT * math.cos(a)))
            set_digit = SETTING // 10 ** i % 10 > 0
            d.draw_circle(gx, gy, GEAR_R, STEEL if set_digit else STEEL_DARK, filled=True)
            # A marked tooth shows the gear turning (ten teeth to a turn)
            m = self._gear_steps(i) * 2.0 * math.pi / 10
            d.set_pixel(gx, gy, BRASS)
            d.set_pixel(int(round(gx - GEAR_R * math.sin(m))),
                        int(round(gy - GEAR_R * math.cos(m))), COUNTER_BG)

    def _draw_drum(self, d):
        """Draw the central stepped drum with its block of nine teeth."""
        d.draw_circle(CX, CY, DRUM_R, DRUM_DARK, filled=True)
        d.draw_circle(CX, CY, DRUM_R, DRUM_COLOR, filled=False)
        for tooth in range(NUM_TEETH):
            a = self.crank_angle - tooth * TOOTH_STEP
            for r in range(DRUM_R, DRUM_R + 4):
                # Longer teeth brighter: the steps run along the drum's axis
                shade = 0.45 + 0.55 * tooth / (NUM_TEETH - 1)
                d.set_pixel(int(round(CX + r * math.sin(a))),
                            int(round(CY - r * math.cos(a))),
                            tuple(int(c * shade) for c in TOOTH_COLOR))

    def _draw_crank(self, d):
        """Draw the crank arm, on the same axis as the drum."""
        sin_a = math.sin(self.crank_angle)
        cos_a = math.cos(self.crank_angle)
        arm_x = int(round(CX + CRANK_R * sin_a))
        arm_y = int(round(CY - CRANK_R * cos_a))
        d.draw_line(CX, CY, arm_x, arm_y, STEEL)
        d.draw_circle(CX, CY, 1, BRASS, filled=True)
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
            px, py = arm_x + dx, arm_y + dy
            if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                d.set_pixel(px, py, CRANK_COLOR)

    def _draw_hud(self, d):
        """Draw speed indicator."""
        # OPM (operations per minute) at bottom
        d.draw_text_small(2, 59, f"{self.cpm}OPM", HUD_COLOR)
        d.draw_text_small(30, 59, f"+{SETTING}", BRASS)

        # Speed level indicator (dots)
        dot_start_x = 49
        dot_y = 60
        for i in range(len(SPEED_LEVELS)):
            if i <= self.speed_level:
                d.set_pixel(dot_start_x + i * 3, dot_y, BRASS)
            else:
                d.set_pixel(dot_start_x + i * 3, dot_y, IRON)
