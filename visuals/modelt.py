"""
Four-Stroke Engine
==================
Side-view cutaway of one cylinder of a four-stroke engine.
Crankshaft rotates continuously, connecting rod drives piston up and down
inside the cylinder. Above the head two cams, turning at half the crank's speed,
push the intake and exhaust valves open: once each for every two turns, which is
why there is one spark for every two turns.

Controls:
  Left/Right - Adjust RPM (6 speed levels)
"""

import math
from . import Visual, Display, Colors, GRID_SIZE


# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
STEEL = (180, 180, 190)
STEEL_DARK = (110, 110, 120)
IRON = (80, 80, 90)
BRASS = (200, 170, 50)
PISTON_COLOR = (200, 200, 210)
PISTON_HIGHLIGHT = (230, 230, 240)
CYLINDER_WALL = (100, 100, 110)
CYLINDER_HEAD = (120, 120, 130)
CRANK_PIN = (255, 220, 80)
HUB_COLOR = (220, 220, 230)
HOUSING_COLOR = (50, 50, 55)
FLASH_COLOR = (255, 255, 200)
HUD_COLOR = (160, 160, 170)

# Phase colors
INTAKE_COLOR = (80, 180, 255)
COMPRESS_COLOR = (255, 200, 80)
POWER_COLOR = (255, 80, 40)
EXHAUST_COLOR = (160, 160, 170)

PHASE_NAMES = ["INTK", "COMP", "POWR", "EXHT"]
PHASE_COLORS = [INTAKE_COLOR, COMPRESS_COLOR, POWER_COLOR, EXHAUST_COLOR]

VALVE_CLOSED = (95, 95, 105)
CAM_COLOR = (150, 150, 160)
CAM_EDGE = (105, 105, 115)

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------
FLY_CX = 32          # Flywheel center x
FLY_CY = 51          # Flywheel center y
FLY_R = 10           # Flywheel outer radius
CRANK_R = 6          # Crank radius (distance from shaft center to crank pin)
CON_ROD_L = 16       # Connecting rod length
CYL_CX = 32          # Cylinder centerline x
CYL_HALF_W = 9       # Half-width of cylinder bore
CYL_TOP = 21         # Top of cylinder (head)
CYL_BOT = 40         # Bottom of cylinder bore
PISTON_W = 17        # Piston width
PISTON_H = 5         # Piston height
NUM_SPOKES = 5       # Flywheel spokes

# Overhead cams. Angles are the cam's own: half the crank's.
CAM_CY = 12
CAM_BASE = 3
CAM_LIFT = 3                        # pixels the lobe pushes its valve down
CAM_HALF_LOBE = 0.3 * math.pi
INTAKE = (26, 0.25 * math.pi)       # valve x, cam angle at full lift (mid-stroke)
EXHAUST = (38, 1.75 * math.pi)

# Speed levels: RPM, slow enough to follow the valves
SPEED_RPMS = [15, 30, 60, 90, 120, 150]


def cam_lift(angle):
    """How far the lobe pushes, 0 to 1, this far from its peak."""
    a = abs((angle + math.pi) % (2 * math.pi) - math.pi)
    return 0.5 * (1 + math.cos(math.pi * a / CAM_HALF_LOBE)) if a < CAM_HALF_LOBE else 0.0


class ModelT(Visual):
    name = "4-STROKE"
    description = "4-stroke engine cutaway"
    category = "mechanics"
    GUIDE = {
        'desc': 'Cutaway of one cylinder of a four-stroke engine: intake, compression, power, exhaust. Two cams above it turn at half the speed of the crank and push the valves open, once each for every two turns. That is why there are two turns of the crank for every spark.',
        'credit': 'Nicolaus Otto, 1876',
        'legend': {
            'INTK': 'The intake stroke phase of the 4-stroke engine cycle.',
            'COMP': 'The compression stroke phase of the 4-stroke engine cycle.',
            'POWR': 'The power stroke phase of the 4-stroke engine cycle.',
            'EXHT': 'The exhaust stroke phase of the 4-stroke engine cycle.',
            'I': 'The intake cam and the valve it pushes open.',
            'E': 'The exhaust cam and the valve it pushes open.',
        },
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.theta = 0.0           # Crank angle in radians
        self.speed_level = 3       # 1-6
        self.rpm = SPEED_RPMS[self.speed_level - 1]
        self.stroke_phase = 0      # 0=intake 1=compress 2=power 3=exhaust
        self.flash_timer = 0.0     # Combustion flash decay timer

    def handle_input(self, input_state):
        consumed = False
        if input_state.right_pressed:
            self.speed_level = min(6, self.speed_level + 1)
            self.rpm = SPEED_RPMS[self.speed_level - 1]
            consumed = True
        elif input_state.left_pressed:
            self.speed_level = max(1, self.speed_level - 1)
            self.rpm = SPEED_RPMS[self.speed_level - 1]
            consumed = True
        return consumed

    def update(self, dt):
        self.time += dt
        omega = (self.rpm / 60.0) * 2.0 * math.pi
        self.theta += omega * dt

        # 4-stroke state machine: advance phase every half revolution
        phase = int(self.theta / math.pi) % 4
        if phase == 2 and self.stroke_phase != 2:
            self.flash_timer = 0.12     # spark at the top of the power stroke
        self.stroke_phase = phase

        # Decay flash timer
        if self.flash_timer > 0.0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)

        # --- Compute crank-slider positions ---
        sin_t = math.sin(self.theta)
        cos_t = math.cos(self.theta)

        # Crank pin position (flywheel rotates, pin offset from center)
        cpx = FLY_CX + CRANK_R * sin_t
        cpy = FLY_CY - CRANK_R * cos_t

        # Wrist pin position (constrained to cylinder centerline)
        dx = cpx - CYL_CX
        disc = CON_ROD_L * CON_ROD_L - dx * dx
        wrist_y = cpy - math.sqrt(max(0.0, disc))

        # Piston top-left corner
        piston_x = int(round(CYL_CX - PISTON_W / 2))
        piston_y = int(round(wrist_y - PISTON_H / 2))

        # Integer positions for drawing
        cpx_i = int(round(cpx))
        cpy_i = int(round(cpy))
        wrist_x_i = CYL_CX
        wrist_y_i = int(round(wrist_y))

        # --- Draw order: back to front ---

        # 1. Engine block / housing around cylinder
        self._draw_housing(d)

        # 2. Cylinder walls
        self._draw_cylinder(d)

        # 3. Combustion flash (behind piston, in combustion chamber)
        if self.flash_timer > 0.0:
            self._draw_flash(d, piston_y)

        # 4. Flywheel
        self._draw_flywheel(d)

        # 5. Connecting rod
        d.draw_line(cpx_i, cpy_i, wrist_x_i, wrist_y_i, BRASS)

        # 6. Crank pin (bright dot)
        d.set_pixel(cpx_i, cpy_i, CRANK_PIN)

        # 7. Piston
        self._draw_piston(d, piston_x, piston_y)

        # 8. Wrist pin
        d.set_pixel(wrist_x_i, wrist_y_i, CRANK_PIN)

        # 9. Cylinder head and valves
        self._draw_cylinder_head(d)
        self._draw_valve(d, INTAKE, "I", INTAKE_COLOR)
        self._draw_valve(d, EXHAUST, "E", EXHAUST_COLOR)

        # 10. HUD: RPM and phase
        self._draw_hud(d)

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_housing(self, d):
        """Draw engine block housing around the cylinder for context."""
        # Left housing block
        d.draw_rect(CYL_CX - CYL_HALF_W - 4, CYL_TOP - 2,
                     4, CYL_BOT - CYL_TOP + 4, HOUSING_COLOR)
        # Right housing block
        d.draw_rect(CYL_CX + CYL_HALF_W + 1, CYL_TOP - 2,
                     4, CYL_BOT - CYL_TOP + 4, HOUSING_COLOR)
        # Bottom housing connecting to crankcase
        d.draw_rect(CYL_CX - CYL_HALF_W - 4, CYL_BOT,
                     CYL_HALF_W * 2 + 9, 4, HOUSING_COLOR)

    def _draw_cylinder(self, d):
        """Draw the cylinder bore walls."""
        left_wall_x = CYL_CX - CYL_HALF_W
        right_wall_x = CYL_CX + CYL_HALF_W
        # Left wall
        d.draw_line(left_wall_x, CYL_TOP, left_wall_x, CYL_BOT, CYLINDER_WALL)
        d.draw_line(left_wall_x - 1, CYL_TOP, left_wall_x - 1, CYL_BOT, IRON)
        # Right wall
        d.draw_line(right_wall_x, CYL_TOP, right_wall_x, CYL_BOT, CYLINDER_WALL)
        d.draw_line(right_wall_x + 1, CYL_TOP, right_wall_x + 1, CYL_BOT, IRON)

    def _draw_flash(self, d, piston_top_y):
        """Draw combustion flash in the combustion chamber above piston."""
        intensity = self.flash_timer / 0.12  # 1.0 -> 0.0
        r = int(255 * intensity)
        g = int(255 * intensity)
        b = int(200 * intensity)
        flash = (r, g, b)
        # Fill combustion chamber area
        left = CYL_CX - CYL_HALF_W + 1
        right = CYL_CX + CYL_HALF_W - 1
        top = CYL_TOP + 1
        bot = min(piston_top_y - 1, CYL_TOP + 8)
        if bot > top:
            w = right - left + 1
            h = bot - top + 1
            d.draw_rect(left, top, w, h, flash)

    def _draw_flywheel(self, d):
        """Draw spoked flywheel with rim."""
        # Outer rim circle
        d.draw_circle(FLY_CX, FLY_CY, FLY_R, STEEL, filled=False)
        # Inner darker rim (one pixel inside)
        d.draw_circle(FLY_CX, FLY_CY, FLY_R - 1, STEEL_DARK, filled=False)

        # Spokes
        for i in range(NUM_SPOKES):
            spoke_angle = self.theta + i * 2.0 * math.pi / NUM_SPOKES
            sx = int(round(FLY_CX + (FLY_R - 2) * math.sin(spoke_angle)))
            sy = int(round(FLY_CY - (FLY_R - 2) * math.cos(spoke_angle)))
            d.draw_line(FLY_CX, FLY_CY, sx, sy, IRON)   # brighter spokes strobe

        # Hub (center dot cluster)
        d.set_pixel(FLY_CX, FLY_CY, HUB_COLOR)
        d.set_pixel(FLY_CX - 1, FLY_CY, STEEL)
        d.set_pixel(FLY_CX + 1, FLY_CY, STEEL)
        d.set_pixel(FLY_CX, FLY_CY - 1, STEEL)
        d.set_pixel(FLY_CX, FLY_CY + 1, STEEL)

    def _draw_piston(self, d, px, py):
        """Draw the piston body with highlighted top edge."""
        d.draw_rect(px, py, PISTON_W, PISTON_H, PISTON_COLOR)
        # Highlighted top edge
        d.draw_line(px, py, px + PISTON_W - 1, py, PISTON_HIGHLIGHT)
        # Ring grooves (two thin dark lines near top)
        d.draw_line(px + 1, py + 1, px + PISTON_W - 2, py + 1, STEEL_DARK)

    def _draw_cylinder_head(self, d):
        """Draw the cylinder head cap at the top of the bore."""
        left = CYL_CX - CYL_HALF_W - 1
        right = CYL_CX + CYL_HALF_W + 1
        # Head plate (2 pixels thick)
        d.draw_line(left, CYL_TOP, right, CYL_TOP, CYLINDER_HEAD)
        d.draw_line(left, CYL_TOP - 1, right, CYL_TOP - 1, IRON)

    def _draw_valve(self, d, valve, label, color):
        """A cam, and the valve hanging below it that it pushes into the bore."""
        x, peak = valve
        turned = self.theta / 2 - peak
        # The cam, whose lobe points straight down at full lift
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                away = math.atan2(dx, -dy) - math.pi - turned
                edge = CAM_BASE + CAM_LIFT * cam_lift(away) + 0.3
                dist = math.hypot(dx, dy)
                if dist <= edge:
                    d.set_pixel(x + dx, CAM_CY + dy,
                                CAM_EDGE if dist > edge - 1.2 else CAM_COLOR)
        d.set_pixel(x, CAM_CY, CRANK_PIN)

        # The valve rides on it: tappet, stem, head
        push = int(round(CAM_LIFT * cam_lift(turned)))
        tone = color if push else VALVE_CLOSED
        top = CAM_CY + CAM_BASE + 1 + push
        seat = CYL_TOP + push
        d.draw_line(x - 1, top, x + 1, top, BRASS)
        d.draw_line(x, top + 1, x, seat, tone)
        d.draw_line(x - 2, seat, x + 2, seat, tone)

        d.draw_text_small(x - 10 if label == "I" else x + 8, CAM_CY - 2, label, color)

    def _draw_hud(self, d):
        """Draw RPM display and phase indicator."""
        # RPM at top-left
        d.draw_text_small(2, 1, f"{self.rpm}RPM", HUD_COLOR)

        # Phase indicator at top-right area
        phase_name = PHASE_NAMES[self.stroke_phase]
        phase_color = PHASE_COLORS[self.stroke_phase]
        d.draw_text_small(44, 1, phase_name, phase_color)

        # Phase dots at lower right: 4 dots showing which stroke is active
        x, top, spacing = 58, 46, 4
        for i in range(4):
            y = top + i * spacing
            if i == self.stroke_phase:
                # Active phase: bright filled dot
                d.draw_rect(x, y, 2, 2, PHASE_COLORS[i])
            else:
                # Inactive: dim single pixel
                dim = (60, 60, 65)
                d.set_pixel(x, y, dim)
