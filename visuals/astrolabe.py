"""
Astrolabe - Medieval Astronomical Instrument
=============================================
A brass astrolabe viewed from the front - the "medieval smartphone" that could
tell time, find latitude, predict sunrise/sunset, and locate stars.

Components:
- Mater: Outer ring with degree markings
- Tympan: Plate for one latitude: horizon, altitude circles, azimuth lines (fixed)
- Rete: Star map overlay with pointed star markers (rotates once a sidereal day)
- Rule: Rotating bar across the face (the sighting alidade is on the back)

Everything on the plate and rete is placed by stereographic projection from
the south celestial pole, as on the real instrument: south is up, east is left.

Controls:
  Left/Right - Adjust rotation speed
"""

import math
from . import Visual, Display, Colors, GRID_SIZE


# Brass color palette
BRASS_POLISHED = (200, 170, 50)
BRASS_AGED = (160, 130, 40)
BRASS_DARK = (100, 80, 25)
BRASS_LIGHT = (220, 190, 70)
BRASS_HIGHLIGHT = (240, 210, 100)

# Background and markings
BACKGROUND = (8, 8, 12)
MARKING_DARK = (60, 50, 20)
TYMPAN_LINE = (150, 118, 40)
TYMPAN_AZIMUTH = (75, 58, 14)
HORIZON_LINE = (70, 130, 150)
STAR_COLOR = (255, 240, 180)
STAR_DIM = (180, 160, 100)

# Center coordinates
CX, CY = 32, 32

# Radii for different components
OUTER_RADIUS = 30      # Outer edge of mater
MATER_INNER = 27       # Inner edge of mater ring
TYMPAN_RADIUS = 26     # Tympan plate
RETE_RADIUS = 25       # Rete overlay
RULE_LENGTH = 28       # Rule reaches the mater scale

# Speed levels (radians per second for rete)
SPEED_LEVELS = [0.02, 0.05, 0.1, 0.2, 0.4, 0.8]

# The plate is cut for one latitude
LATITUDE = math.radians(40)
OBLIQUITY = math.radians(23.44)
# The rim is the Tropic of Capricorn, which fixes the radius of the equator
EQUATOR_RADIUS = RETE_RADIUS / math.tan(math.pi / 4 + OBLIQUITY / 2)

# Bright stars: right ascension and declination in degrees (J2000, Hipparcos)
RETE_STARS = [
    {"name": "Vega", "ra": 279.23, "dec": 38.78, "bright": True},
    {"name": "Altair", "ra": 297.70, "dec": 8.87, "bright": True},
    {"name": "Deneb", "ra": 310.36, "dec": 45.28, "bright": False},
    {"name": "Capella", "ra": 79.17, "dec": 46.00, "bright": True},
    {"name": "Aldebaran", "ra": 68.98, "dec": 16.51, "bright": True},
    {"name": "Rigel", "ra": 78.63, "dec": -8.20, "bright": False},
    {"name": "Sirius", "ra": 101.29, "dec": -16.72, "bright": True},
    {"name": "Procyon", "ra": 114.83, "dec": 5.22, "bright": False},
    {"name": "Regulus", "ra": 152.09, "dec": 11.97, "bright": False},
    {"name": "Arcturus", "ra": 213.92, "dec": 19.18, "bright": True},
    {"name": "Spica", "ra": 201.30, "dec": -11.16, "bright": False},
]


def project(hour_angle, dec):
    """Stereographic projection from the south celestial pole (radians).

    Returns (x, y) offsets from the plate centre in pixels. The meridian is
    straight up; a positive hour angle (west) goes right, i.e. clockwise.
    """
    r = EQUATOR_RADIUS * math.tan(math.pi / 4 - dec / 2)
    return r * math.sin(hour_angle), -r * math.cos(hour_angle)


def horizon_to_equator(altitude, azimuth):
    """(hour angle, declination) of a sky direction at LATITUDE; azimuth from
    north through east."""
    sin_dec = (math.sin(altitude) * math.sin(LATITUDE)
               + math.cos(altitude) * math.cos(LATITUDE) * math.cos(azimuth))
    dec = math.asin(max(-1.0, min(1.0, sin_dec)))
    ha = math.atan2(-math.sin(azimuth) * math.cos(altitude),
                    math.sin(altitude) * math.cos(LATITUDE)
                    - math.cos(altitude) * math.sin(LATITUDE) * math.cos(azimuth))
    return ha, dec


def _plate_points(altitudes, azimuths):
    """Set of plate pixels for the given altitude/azimuth pairs (degrees)."""
    points = set()
    for alt in altitudes:
        for az in azimuths:
            x, y = project(*horizon_to_equator(math.radians(alt), math.radians(az)))
            if x * x + y * y <= TYMPAN_RADIUS * TYMPAN_RADIUS:
                points.add((int(round(CX + x)), int(round(CY + y))))
    return points


HORIZON = _plate_points([0], range(360))
ALTITUDE_CIRCLES = _plate_points([20, 40, 60], range(0, 360, 2))
AZIMUTH_LINES = _plate_points(range(2, 90, 3), range(0, 360, 45))


class Astrolabe(Visual):
    name = "ASTROLABE"
    description = "Medieval astronomical instrument"
    category = "mechanics"
    GUIDE = {
        'desc': 'A brass instrument for telling time, finding latitude, predicting sunrise/sunset, and locating stars. The star map is a true projection and turns once a day over a plate cut for 40 degrees north.',
        'credit': 'Greek roots; Islamic/European, 900–1600s',
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.speed_level = 2  # Medium speed
        self.rete_speed = SPEED_LEVELS[self.speed_level]

        # Rotation angles
        self.rete_angle = 0.0       # Star map rotation
        self.rule_angle = 0.3       # Rule rotation (slightly offset)

    def handle_input(self, input_state) -> bool:
        consumed = False
        if input_state.right_pressed:
            self.speed_level = min(len(SPEED_LEVELS) - 1, self.speed_level + 1)
            self.rete_speed = SPEED_LEVELS[self.speed_level]
            consumed = True
        elif input_state.left_pressed:
            self.speed_level = max(0, self.speed_level - 1)
            self.rete_speed = SPEED_LEVELS[self.speed_level]
            consumed = True
        return consumed

    def update(self, dt):
        self.time += dt

        # Rotate rete (star map) slowly
        self.rete_angle += self.rete_speed * dt

        # Rule rotates slower, in opposite direction
        self.rule_angle -= self.rete_speed * 0.3 * dt

    def draw(self):
        d = self.display
        d.clear(BACKGROUND)

        # Draw from back to front
        self._draw_mater(d)           # Outer ring with markings
        self._draw_tympan(d)          # Climate plate (fixed)
        self._draw_rete(d)            # Star map (rotates)
        self._draw_rule(d)            # Rule (rotates)
        self._draw_center_pin(d)      # Central pivot

    def _draw_mater(self, d):
        """Draw the outer mater ring with degree tick marks."""
        TWO_PI = 2.0 * math.pi

        # Draw outer ring body
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                dx = x - CX
                dy = y - CY
                dist_sq = dx * dx + dy * dy
                dist = math.sqrt(dist_sq)

                # Main brass ring
                if MATER_INNER <= dist <= OUTER_RADIUS:
                    # Slight shading for 3D effect
                    shade = 0.8 + 0.2 * (dx + dy) / (OUTER_RADIUS * 1.4)
                    shade = max(0.6, min(1.0, shade))
                    color = (
                        int(BRASS_POLISHED[0] * shade),
                        int(BRASS_POLISHED[1] * shade),
                        int(BRASS_POLISHED[2] * shade)
                    )
                    d.set_pixel(x, y, color)

        # Draw degree tick marks on outer edge
        num_major = 12   # Major ticks (every 30 degrees)
        num_minor = 36   # Minor ticks (every 10 degrees)

        # Minor ticks
        for i in range(num_minor):
            angle = i * TWO_PI / num_minor
            # Tick on outer edge
            r_start = OUTER_RADIUS - 1
            r_end = OUTER_RADIUS
            for r in range(int(r_start), int(r_end) + 1):
                px = int(round(CX + r * math.cos(angle)))
                py = int(round(CY + r * math.sin(angle)))
                if 0 <= px < 64 and 0 <= py < 64:
                    d.set_pixel(px, py, MARKING_DARK)

        # Major ticks (longer)
        for i in range(num_major):
            angle = i * TWO_PI / num_major
            r_start = MATER_INNER + 1
            r_end = OUTER_RADIUS
            for r in range(int(r_start), int(r_end) + 1):
                px = int(round(CX + r * math.cos(angle)))
                py = int(round(CY + r * math.sin(angle)))
                if 0 <= px < 64 and 0 <= py < 64:
                    d.set_pixel(px, py, BRASS_DARK)

    def _draw_tympan(self, d):
        """Draw the tympan (climate plate) with altitude/azimuth curves."""
        # Fill tympan area with dark brass
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                dx = x - CX
                dy = y - CY
                dist = math.sqrt(dx * dx + dy * dy)

                if dist <= TYMPAN_RADIUS and dist > 3:
                    d.set_pixel(x, y, BRASS_DARK)

        # Altitude circles (almucantars), azimuth lines, and the horizon
        for x, y in AZIMUTH_LINES:
            d.set_pixel(x, y, TYMPAN_AZIMUTH)
        for x, y in ALTITUDE_CIRCLES:
            d.set_pixel(x, y, TYMPAN_LINE)
        for x, y in HORIZON:
            d.set_pixel(x, y, HORIZON_LINE)

    def _draw_rete(self, d):
        """Draw the rete (star map overlay) - rotates with time."""
        TWO_PI = 2.0 * math.pi

        # Ecliptic: the Sun's yearly path, projected degree by degree
        for i in range(0, 360, 6):
            lon = math.radians(i)
            ra = math.atan2(math.sin(lon) * math.cos(OBLIQUITY), math.cos(lon))
            dec = math.asin(math.sin(lon) * math.sin(OBLIQUITY))
            x, y = project(self.rete_angle - ra, dec)
            px, py = int(round(CX + x)), int(round(CY + y))
            d.set_pixel(px, py, BRASS_HIGHLIGHT if i % 30 == 0 else BRASS_POLISHED)

        # Draw rete frame (Gothic/Arabic decorative cutouts represented as arcs)
        # Draw partial arcs representing the open metalwork (ornament only)
        for arc_idx in range(4):
            arc_angle = self.rete_angle + arc_idx * math.pi / 2
            arc_r = 20
            arc_span = 0.6
            for i in range(12):
                angle = arc_angle - arc_span/2 + i * arc_span / 11
                px = int(round(CX + arc_r * math.cos(angle)))
                py = int(round(CY + arc_r * math.sin(angle)))
                if 0 <= px < 64 and 0 <= py < 64:
                    dist = math.sqrt((px - CX)**2 + (py - CY)**2)
                    if dist <= RETE_RADIUS:
                        d.set_pixel(px, py, BRASS_LIGHT)

        # Draw star pointers
        for star in RETE_STARS:
            # Hour angle = sidereal time (the rete's rotation) - right ascension
            ox, oy = project(self.rete_angle - math.radians(star["ra"]),
                             math.radians(star["dec"]))
            star_angle = math.atan2(oy, ox)
            star_r = math.hypot(ox, oy)

            sx = int(round(CX + ox))
            sy = int(round(CY + oy))

            if 0 <= sx < 64 and 0 <= sy < 64:
                # Check if within rete bounds
                dist = math.sqrt((sx - CX)**2 + (sy - CY)**2)
                if dist <= RETE_RADIUS:
                    # Draw pointer arm (thin line from nearby arc to star)
                    pointer_start_r = star_r - 3
                    for pr in range(max(3, int(pointer_start_r)), int(star_r)):
                        ppx = int(round(CX + pr * math.cos(star_angle)))
                        ppy = int(round(CY + pr * math.sin(star_angle)))
                        if 0 <= ppx < 64 and 0 <= ppy < 64:
                            d.set_pixel(ppx, ppy, BRASS_AGED)

                    # Draw star point
                    if star["bright"]:
                        d.set_pixel(sx, sy, STAR_COLOR)
                        # Add small glow for bright stars
                        pulse = 0.7 + 0.3 * math.sin(self.time * 2 + star["ra"])
                        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                            nx, ny = sx + dx, sy + dy
                            if 0 <= nx < 64 and 0 <= ny < 64:
                                dist_n = math.sqrt((nx - CX)**2 + (ny - CY)**2)
                                if dist_n <= RETE_RADIUS:
                                    glow = (
                                        int(STAR_DIM[0] * pulse * 0.5),
                                        int(STAR_DIM[1] * pulse * 0.5),
                                        int(STAR_DIM[2] * pulse * 0.5)
                                    )
                                    d.set_pixel(nx, ny, glow)
                    else:
                        d.set_pixel(sx, sy, STAR_DIM)

    def _draw_rule(self, d):
        """Draw the rule: a straight bar through the centre, read off the scale."""
        for i in range(-RULE_LENGTH, RULE_LENGTH + 1):
            px = int(round(CX + i * math.cos(self.rule_angle)))
            py = int(round(CY + i * math.sin(self.rule_angle)))

            dist = math.sqrt((px - CX)**2 + (py - CY)**2)
            if 2 <= abs(i) and dist <= RULE_LENGTH - 2:
                d.set_pixel(px, py, BRASS_HIGHLIGHT)

    def _draw_center_pin(self, d):
        """Draw the central pivot pin."""
        # Central pivot is a small brass circle
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                dist_sq = dx * dx + dy * dy
                if dist_sq <= 4:
                    px, py = CX + dx, CY + dy
                    if dist_sq <= 1:
                        # Center highlight
                        d.set_pixel(px, py, BRASS_HIGHLIGHT)
                    else:
                        d.set_pixel(px, py, BRASS_POLISHED)
