"""Earth: the whole planet, from space down to its roads.

One sphere at every zoom. Far out it is a globe; drawn larger than the panel,
the middle of it is a map, and close in the roads and railroads appear. Left
alone it spins, and now and then flies down to a city.

Controls:
    Joystick            Look around
    Action L            Next view: satellite, terrain, live, night, elevation
    Action R + ↑/↓      Zoom in / out
    Action R + ←/→      Spin speed
    Action R            Spin on / off
    Both buttons        Jump to the far side of the world
"""

import datetime
import math

import numpy as np

from . import GRID_SIZE, Visual
from .atlas import _ELEV_LUT, _WC_LUT_DAY, SMALLER, _sample_at, load_world

MODES = ['satellite', 'terrain', 'live', 'night', 'elevation']

GLOBE_RADIUS = 27.0         # pixels: the whole Earth on the panel
MIN_RADIUS = 12.0
SPIN_RADIUS = 60.0          # closer than this it holds still
# The panel spans this many degrees at radius 1, so span = SPAN / radius
SPAN = GRID_SIZE * 180 / math.pi
MAX_RADIUS = SPAN / 0.5     # half a degree across
ROADS_SPAN = 7.0            # roads fade in below this many degrees
ROADS_FULL = 4.0

# The map stops at 60 S and 85 N
SOUTH, NORTH = -60.0, 85.0

CITY_LIGHT = np.array([255, 200, 90], dtype=np.float32)

# Where it flies when left alone: name, latitude, longitude
TOUR = [
    ('STOCKTON', 37.96, -121.29),
    ('TOKYO', 35.69, 139.69),
    ('CAIRO', 30.06, 31.25),
    ('LONDON', 51.51, -0.13),
    ('RIO', -22.91, -43.18),
    ('ISTANBUL', 41.01, 28.95),
    ('MUMBAI', 19.07, 72.88),
    ('CHICAGO', 41.85, -87.65),
]
TOUR_SPAN = 3.5             # degrees across, at the bottom of the dive
FIRST_DIVE = 12.0           # seconds of spinning before a dive
DIVE_EVERY = 30.0
DIVE_TIME = 11.0
DIVE_HOLD = 7.0


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _sphere(lat0, lon0, radius, size=GRID_SIZE):
    """Latitude and longitude under every pixel, with (lat0, lon0) in the
    middle. Also each pixel's height toward the viewer, and its x and y."""
    at = (np.arange(size) + 0.5) * (GRID_SIZE / size) - GRID_SIZE / 2
    xx, yy = np.meshgrid(at / radius, -at / radius)
    zz_sq = 1.0 - xx ** 2 - yy ** 2
    zz = np.sqrt(np.maximum(zz_sq, 0))
    tilt = math.radians(lat0)
    # Tilt toward the viewer first, then turn about the poles, so the middle
    # of the disc is (lat0, lon0) and a spin never changes its latitude.
    up = yy * math.cos(tilt) + zz * math.sin(tilt)
    out = zz * math.cos(tilt) - yy * math.sin(tilt)
    lat = np.degrees(np.arcsin(np.clip(up, -1, 1)))
    lon = np.degrees(np.arctan2(xx, out)) + lon0
    return lat, lon, zz_sq, zz, xx, yy


def _sample_smooth(grid, bounds, lat, lon):
    """Like _sample_at, but blends the four nearest cells: close in, one cell
    covers several pixels and would show as blocks."""
    min_lat, max_lat, min_lon, max_lon = bounds
    gh, gw = grid.shape[:2]
    res = (max_lat - min_lat) / gh
    row = np.clip((max_lat - lat) / res - 0.5, 0, gh - 1.001)
    col = (lon - min_lon) / res - 0.5
    r0, c0 = np.floor(row).astype(np.int32), np.floor(col).astype(np.int32)
    fr, fc = row - r0, col - c0
    if grid.ndim == 3:
        fr, fc = fr[..., None], fc[..., None]
    left, right = c0 % gw, (c0 + 1) % gw
    top = grid[r0, left] * (1 - fc) + grid[r0, right] * fc
    bottom = grid[r0 + 1, left] * (1 - fc) + grid[r0 + 1, right] * fc
    return (top * (1 - fr) + bottom * fr).astype(np.float32)


def _finely(grids, bounds, lat0, lon0, radius, most=4):
    """Look several times inside each pixel, where the grids (all one shape)
    are finer than the panel: arrays of rows, looks, columns, looks."""
    cells = SPAN / radius / GRID_SIZE / ((bounds[1] - bounds[0]) / grids[0].shape[0])
    n = min(most, max(1, math.ceil(cells)))
    lat, lon = _sphere(lat0, lon0, radius, GRID_SIZE * n)[:2]
    return [np.asarray(_sample_at(grid, bounds, lat, lon)).reshape(GRID_SIZE, n, GRID_SIZE, n)
            for grid in grids]


def _daylight(lat, lon):
    """1 in daylight, 0 in the dark, from the clock."""
    now = datetime.datetime.now(datetime.UTC)
    day = now.timetuple().tm_yday
    tilt = np.radians(23.45 * np.sin(np.radians((284 + day) / 365 * 360)))
    hour = np.radians((now.hour + now.minute / 60.0 - 12) * 15 + lon)
    lat = np.radians(lat)
    sun = np.degrees(np.arcsin(np.clip(
        np.sin(lat) * np.sin(tilt) + np.cos(lat) * np.cos(tilt) * np.cos(hour), -1, 1)))
    return np.clip((sun + 6) / 12.0, 0, 1)


def _render_globe(atlas, rot_lat, rot_lon, mode, radius=GLOBE_RADIUS):
    """The Earth as a 64x64x3 picture, black around the disc."""
    bounds = tuple(float(b) for b in atlas['bounds'])
    span = SPAN / radius
    lat, lon, zz_sq, zz, xx, yy = _sphere(rot_lat, rot_lon, radius)
    on_sphere = zz_sq > 0

    def layer(name):
        cell = (bounds[1] - bounds[0]) / atlas[name].shape[0]
        across = span / GRID_SIZE / cell
        # The averaged copy whose cells are nearest the size of a pixel
        grid, per_pixel = atlas[name], across
        for n in SMALLER:
            if n <= across * 1.5 and f'{name}_{n}' in atlas:
                grid, per_pixel = atlas[f'{name}_{n}'], across / n
        if per_pixel < 2:
            return _sample_smooth(grid, bounds, lat, lon)
        return _sample_at(grid, bounds, lat, lon).astype(np.float32)

    def satellite():
        if 'blue_marble' in atlas:
            return layer('blue_marble')
        return np.full(lat.shape + (3,), 40, dtype=np.float32)

    def with_lights(picture, darkness):
        if 'nightlights' not in atlas:
            return picture
        glow = (np.clip((layer('nightlights') - 10) / 120.0, 0, 1) * darkness)[..., None]
        return picture * (1 - glow) + CITY_LIGHT * glow

    relief = False
    if mode == 'satellite':
        picture = 255.0 * (satellite() / 255.0) ** 0.65
    elif mode == 'terrain':
        cover, = _finely([atlas['worldcover']], bounds, rot_lat, rot_lon, radius, 2)
        cover = _WC_LUT_DAY[cover].mean(axis=(1, 3))
        picture = cover * 0.4 + satellite() * 0.6
        relief = True
    elif mode == 'live':
        day = _daylight(lat, lon)
        picture = satellite() * (0.06 + 0.94 * day[..., None])
        picture = with_lights(picture, np.where(day < 0.8, 1 - day, 0))
    elif mode == 'night':
        picture = with_lights(satellite() * 0.08, 1.0)
    else:
        name = 'bathymetry' if 'bathymetry' in atlas else 'elevation'
        height = np.clip(layer(name) + 5000, 0, 12000).astype(np.int32)
        picture = _ELEV_LUT[height].astype(np.float32)
        relief = True

    # A ball is lit from the front; a map has no edge to darken
    shade = np.clip(xx * 0.1 + yy * 0.2 + zz * 0.85 + 0.25, 0.3, 1.3)
    near = _smooth((radius - 60) / 200)
    shade = shade * (1 - near) + near
    hills = _smooth((14 - span) / 10)
    if relief and hills > 0 and 'elevation' in atlas:
        high = layer('elevation')
        slope = np.zeros_like(high)
        slope[:, 1:-1] += (high[:, 2:] - high[:, :-2]) * -0.002
        slope[1:-1, :] += (high[2:, :] - high[:-2, :]) * -0.003
        # Heights differ more the farther apart the pixels are: allow for that,
        # or every ridge flickers between black and white on the way down
        slope /= max(1.0, span / 3)
        shade = shade * (1 + hills * (np.clip(1 + slope, 0.7, 1.25) - 1))
    picture = picture * shade[..., None]

    if span < ROADS_SPAN and 'roads' in atlas and 'rails' in atlas:
        ink = 0.85 * _smooth((ROADS_SPAN - span) / (ROADS_SPAN - ROADS_FULL))
        dark = mode in ('night', 'live')
        colors = ((220, 190, 140), (190, 120, 100)) if dark else ((235, 215, 165), (190, 70, 55))
        found = _finely([atlas['roads'], atlas['rails']], bounds, rot_lat, rot_lon, radius)
        for lines, color in zip(found, colors):
            # Lines are one cell wide: looking once per pixel would leave dots
            hit = (lines > 0).any(axis=(1, 3))
            picture[hit] = picture[hit] * (1 - ink) + np.array(color) * ink

    fb = np.clip(picture, 0, 255).astype(np.uint8)
    fb[~on_sphere] = 0

    # Subtle atmosphere rim glow (only when sphere is smaller than frame)
    if radius < 40:
        edge = on_sphere & (zz_sq < 0.05)
        fb[edge] = np.clip(fb[edge].astype(np.int16) + (10, 20, 45), 0, 255).astype(np.uint8)
    return fb


class Earth(Visual):
    name = "EARTH"
    description = "From space to the roads"
    category = "science_macro"
    GUIDE = {
        'desc': 'The whole Earth, from space down to its roads and railroads, without a break. Spin the globe, then hold the right button and push up to dive in. Close up, roads are pale and railroads are red. Views show terrain, night lights, elevation, or LIVE, which shows where it is day and night right now. Left alone, it flies down to a city now and then. Map data is resampled to fit the cabinet.',
        'credit': 'NASA Blue Marble and Black Marble; NOAA ETOPO 2022; ESA WorldCover 2021; Natural Earth',
    }

    AUTO_SPEED = 8.0      # degrees/sec auto-rotation
    IDLE_TIMEOUT = 0.5    # seconds before auto-rotation resumes after input

    def reset(self):
        self.time = 0.0
        self._fb = None
        self._needs_render = True

        self._rot_lon = 20.0     # start facing Europe/Africa
        self._rot_lat = 30.0    # tilt to show populated latitudes
        self._radius = GLOBE_RADIUS
        self._mode_idx = 0

        self._auto_rotate = True
        self._idle_timer = 0.0
        self._speed = self.AUTO_SPEED

        self._tour_idx = 0
        self._next_dive = FIRST_DIVE
        self._dive = None        # seconds into a dive, or None
        self._dive_from = None

        self._pan_dx = 0
        self._pan_dy = 0
        self._zoom_dir = 0

        self._overlay_timer = 0.0
        self._overlay_text = ""
        self._live_timer = 0.0

        self._right_used = False     # the held right button did something
        self._right_was_held = False
        self._both_were_held = False

        # Stars background (fixed random positions, very subtle)
        rng = np.random.RandomState(42)
        self._star_x = rng.randint(0, GRID_SIZE, 40)
        self._star_y = rng.randint(0, GRID_SIZE, 40)
        self._star_bright = rng.randint(12, 35, 40)

        def progress(fraction, label):
            self._draw_loading(fraction, label)
            self.display.render()

        self._atlas = load_world(progress)

    @property
    def _span(self):
        """Degrees of the Earth across the panel."""
        return SPAN / self._radius

    def _say(self, text, seconds=2.0):
        self._overlay_text = text
        self._overlay_timer = seconds

    def handle_input(self, inp):
        if self._atlas is None:
            return False

        touched = bool(inp.any_direction or inp.action_l or inp.action_r
                       or inp.action_l_held or inp.action_r_held)
        if touched:
            # Hand over wherever the dive has got to
            self._dive = None
            self._next_dive = DIVE_EVERY
            self._idle_timer = 0.0

        both = inp.action_l_held and inp.action_r_held
        if both:
            if not self._both_were_held:
                self._rot_lat = -self._rot_lat
                self._rot_lon += 180
                self._needs_render = True
                self._say("FAR SIDE")
            self._both_were_held = True
            self._right_used = self._right_was_held = True
            self._pan_dx = self._pan_dy = self._zoom_dir = 0
            return True
        self._both_were_held = False

        if inp.action_l:
            self._mode_idx = (self._mode_idx + 1) % len(MODES)
            self._say(MODES[self._mode_idx].upper())
            self._needs_render = True
            return True

        self._pan_dx = self._pan_dy = self._zoom_dir = 0
        if inp.action_r_held:
            self._zoom_dir = -inp.dy
            if inp.dx:
                self._speed = min(90.0, max(0.5, self._speed * 1.03 ** inp.dx))
                self._say(f"SPIN {self._speed / self.AUTO_SPEED:.1f}X")
            if inp.any_direction:
                self._right_used = True
        else:
            if self._right_was_held and not self._right_used:
                self._auto_rotate = not self._auto_rotate
                self._say("SPIN ON" if self._auto_rotate else "SPIN OFF")
            self._right_used = False
            self._pan_dx = inp.dx
            self._pan_dy = inp.dy
        self._right_was_held = inp.action_r_held
        return touched

    def update(self, dt):
        super().update(dt)
        if self._overlay_timer > 0:
            self._overlay_timer = max(0.0, self._overlay_timer - dt)
        if self._atlas is None:
            return

        self._idle_timer += dt
        if self._dive is not None:
            self._fly(dt)
        else:
            self._look(dt)

        self._rot_lon = (self._rot_lon + 180) % 360 - 180
        low, high = self._latitudes()
        self._rot_lat = max(low, min(high, self._rot_lat))

        if MODES[self._mode_idx] == 'live':
            self._live_timer += dt
            if self._live_timer > 10:
                self._live_timer = 0.0
                self._needs_render = True

    def _look(self, dt):
        """The stick, the zoom, and the spin."""
        if self._pan_dx or self._pan_dy:
            step = min(60.0, self._span * 0.9) * dt
            widen = max(0.2, math.cos(math.radians(self._rot_lat)))
            self._rot_lon += self._pan_dx * step / widen
            self._rot_lat -= self._pan_dy * step
            self._needs_render = True

        if self._zoom_dir:
            self._radius = max(MIN_RADIUS, min(
                MAX_RADIUS, self._radius * 3.0 ** (self._zoom_dir * dt)))
            self._needs_render = True

        if (self._auto_rotate and self._idle_timer > self.IDLE_TIMEOUT
                and self._radius < SPIN_RADIUS):
            self._rot_lon -= self._speed * dt
            self._needs_render = True
            self._next_dive -= dt
            if self._next_dive <= 0:
                self._dive = 0.0
                self._dive_from = (self._rot_lat, self._rot_lon, self._radius)

    def _fly(self, dt):
        """Down to a city, a look round, and back out."""
        self._dive += dt
        name, lat, lon = TOUR[self._tour_idx]
        lat0, lon0, radius0 = self._dive_from
        t = self._dive
        down = t / DIVE_TIME
        if t > DIVE_TIME + DIVE_HOLD:
            down = 1 - (t - DIVE_TIME - DIVE_HOLD) / DIVE_TIME
        if down <= 0:
            self._dive = None
            self._next_dive = DIVE_EVERY
            self._tour_idx = (self._tour_idx + 1) % len(TOUR)
            down = 0
        # Turn to face it first, then drop; on the way out the city stays put
        turn = _smooth(down / 0.5) if t < DIVE_TIME else 1.0
        around = (lon - lon0 + 180) % 360 - 180
        self._rot_lat = lat0 + (lat - lat0) * turn
        self._rot_lon = lon0 + around * turn
        drop = _smooth((down - 0.25) / 0.75)
        self._radius = radius0 * (SPAN / TOUR_SPAN / radius0) ** drop
        if t < DIVE_TIME + DIVE_HOLD and down > 0.9:
            self._say(name, 0.6)
        self._needs_render = down < 1 or self._needs_render

    def _latitudes(self):
        """How far north and south it can look. Close in, stay on the map."""
        edge = min(self._span, 60.0) / 4
        far = _smooth((self._span - 60) / 50)
        low, high = SOUTH + edge, NORTH - edge
        return low + (-90 - low) * far, high + (90 - high) * far

    def draw(self):
        if self._atlas is None:
            self.display.clear()
            self.display.draw_text_small(2, 24, "EARTH", (200, 160, 40))
            self.display.draw_text_small(2, 32, "NO DATA", (200, 50, 50))
            return

        if self._needs_render:
            self._fb = _render_globe(self._atlas, self._rot_lat, self._rot_lon,
                                     MODES[self._mode_idx], self._radius)
            if self._radius < GRID_SIZE:
                # Subtle stars on black background (behind the sphere)
                sky = self._radius ** 2
                for x, y, b in zip(self._star_x, self._star_y, self._star_bright):
                    if (x - 31.5) ** 2 + (y - 31.5) ** 2 > sky:
                        self._fb[y, x] = b
            self._needs_render = False

        # Blit
        fb = self._fb
        if hasattr(self.display, '_fb'):
            self.display._fb[:] = fb.tobytes()
        else:
            for y, row in enumerate(fb.tolist()):
                self.display.buffer[y][:] = [tuple(px) for px in row]

        if self._overlay_timer > 0:
            c = int(220 * min(1.0, self._overlay_timer / 0.5))
            self.display.draw_rect(0, 0, 3 + 4 * len(self._overlay_text), 9, (0, 0, 0))
            self.display.draw_text_small(2, 2, self._overlay_text, (c, c, c))
