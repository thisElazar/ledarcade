"""
Pottery
=======
World ceramic traditions from the Metropolitan Museum of Art Open Access
collection (CC0 public domain).  Displays 64×64 photographs of real
pieces (vessels, figures, heads, a tile) with metadata overlay (title, culture, date, medium/technique).

Images are pre-built by tools/build_pottery.py from the Met's API.

Controls:
  Left/Right - Cycle pieces
  Up/Down    - Toggle info overlay
  Action     - Toggle auto-cycle (slideshow) on/off
"""

import json
import os
import random
import unicodedata
from . import Visual, Display, Colors, GRID_SIZE

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Pre-loaded pixel data for emulator mode (injected before this module loads)
_POTTERY_ATLAS = globals().get('_POTTERY_PIXELS', {})

try:
    _ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:
    _ROOT = ""

# ── Layout constants ──────────────────────────────────────────────

_CHAR_W = 4
_VISIBLE_W = GRID_SIZE - 4       # usable text width (2px margin each side)
_SCROLL_SPEED = 14                # pixels per second
_SCROLL_PAUSE = 0.6              # seconds before scroll starts

_DISPLAY_DURATION = 8.0          # seconds before auto-advance
_CROSSFADE_TIME = 0.6            # seconds for crossfade between vessels
_IDLE_OVERLAY_HOLD = 4.0         # seconds overlay stays visible during idle
_IDLE_OVERLAY_FADE_IN = 0.4      # seconds to fade in during idle
_IDLE_OVERLAY_FADE_OUT = 0.8     # seconds to fade out during idle

# Overlay text layout (from bottom)
_LINE_Y_1 = 2                    # title
_LINE_Y_2 = 9                    # culture + date
_LINE_Y_3 = 52                   # medium line 1
_LINE_Y_4 = 58                   # medium line 2 / counter


def _strip_accents(s):
    nfkd = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in nfkd if not unicodedata.combining(c))


# ── Visual class ──────────────────────────────────────────────────

class Pottery(Visual):
    name = "POTTERY"
    description = "World ceramic traditions"
    category = "culture"
    GUIDE = {
        'desc': "World ceramic traditions photographed from the Metropolitan Museum of Art's Open Access collection. Bowls, jars, and bottles, plus figures, memorial heads, a tile, and a drum, each with its culture, date, and technique.",
        'credit': 'Met Museum Open Access (CC0)',
        'legend': {
            '#/#': 'Which piece you are looking at, out of the whole collection.',
        },
    }

    def reset(self):
        self.time = 0.0
        self._vessels = []
        self._idx = 0
        self._pixels = None        # current vessel: list of list of (r,g,b)
        self._prev_pixels = None   # previous vessel for crossfade
        self._fade = 1.0           # 0→1 crossfade progress
        self._timer = 0.0          # auto-advance timer

        # Overlay: button toggles persistent on/off,
        # idle auto-advance shows a timed fade independently
        self._show_overlay = False
        self._overlay_alpha = 0.0
        self._overlay_time = 0.0
        self._idle_overlay_timer = 0.0  # countdown for idle fade

        # Auto-cycle state (Action button toggles)
        self._auto_cycle = True
        self._auto_feedback_timer = 0.0
        self._auto_feedback_text = ""

        # Edge detection
        self._prev_left = False
        self._prev_right = False
        self._prev_up = False
        self._prev_down = False

        self._load_manifest()
        if self._vessels:
            self._idx = random.randint(0, len(self._vessels) - 1)
            self._load_vessel()

    def _load_manifest(self):
        """Load vessel list from JSON manifest."""
        if _ROOT:
            path = os.path.join(_ROOT, "tools", "pottery_manifest.json")
            if os.path.exists(path):
                with open(path) as f:
                    self._vessels = json.load(f)
                return
        # Emulator mode: build from atlas keys
        if _POTTERY_ATLAS:
            self._vessels = [{"id": k, "title": k.replace("_", " ").title()}
                             for k in _POTTERY_ATLAS]

    def _load_vessel(self):
        """Load current vessel's pixel data."""
        self._prev_pixels = self._pixels
        self._pixels = None
        self._fade = 0.0
        if not self._vessels:
            return

        vid = self._vessels[self._idx]["id"]

        # Emulator mode: pre-loaded atlas
        atlas_entry = _POTTERY_ATLAS.get(vid)
        if atlas_entry and isinstance(atlas_entry, dict):
            import base64
            d = base64.b64decode(atlas_entry["data"])
            self._pixels = [
                [(d[(y * GRID_SIZE + x) * 3],
                  d[(y * GRID_SIZE + x) * 3 + 1],
                  d[(y * GRID_SIZE + x) * 3 + 2])
                 for x in range(GRID_SIZE)]
                for y in range(GRID_SIZE)
            ]
            return

        # Hardware mode: load PNG via PIL
        if not HAS_PIL or not _ROOT:
            return
        path = os.path.join(_ROOT, "assets", "pottery", f"{vid}.png")
        if not os.path.exists(path):
            return
        img = Image.open(path).convert("RGB")
        w, h = img.size
        if w != GRID_SIZE or h != GRID_SIZE:
            img = img.resize((GRID_SIZE, GRID_SIZE), Image.NEAREST)
        self._pixels = [
            [img.getpixel((x, y)) for x in range(GRID_SIZE)]
            for y in range(GRID_SIZE)
        ]

    def handle_input(self, input_state):
        left_edge = input_state.left and not self._prev_left
        right_edge = input_state.right and not self._prev_right
        up_edge = input_state.up and not self._prev_up
        down_edge = input_state.down and not self._prev_down
        self._prev_left = input_state.left
        self._prev_right = input_state.right
        self._prev_up = input_state.up
        self._prev_down = input_state.down

        # Left/Right: cycle vessels
        if left_edge or right_edge:
            if self._vessels:
                if right_edge:
                    self._idx = (self._idx + 1) % len(self._vessels)
                else:
                    self._idx = (self._idx - 1) % len(self._vessels)
                self._load_vessel()
                self._timer = 0.0
                self._idle_overlay_timer = 0.0  # kill idle fade on manual scroll
                if self._show_overlay:
                    self._overlay_time = 0.0  # restart scroll text
            return True
        if input_state.left or input_state.right:
            return True

        # Up/Down: toggle info overlay
        if up_edge or down_edge:
            self._show_overlay = not self._show_overlay
            if self._show_overlay:
                self._overlay_time = 0.0
            return True
        if input_state.up or input_state.down:
            return True

        # Action: toggle auto-cycle
        if input_state.action_l or input_state.action_r:
            self._auto_cycle = not self._auto_cycle
            self._auto_feedback_text = "AUTO ON" if self._auto_cycle else "AUTO OFF"
            self._auto_feedback_timer = 1.5
            if self._auto_cycle:
                self._timer = 0.0  # restart slideshow countdown fresh
            return True

        return False

    def update(self, dt):
        self.time += dt

        # Crossfade
        if self._fade < 1.0:
            self._fade = min(1.0, self._fade + dt / _CROSSFADE_TIME)

        # AUTO ON/OFF feedback countdown
        if self._auto_feedback_timer > 0:
            self._auto_feedback_timer = max(0.0, self._auto_feedback_timer - dt)

        # Auto-advance (idle slideshow)
        if self._auto_cycle and self._vessels and len(self._vessels) > 1:
            self._timer += dt
            if self._timer >= _DISPLAY_DURATION:
                self._idx = (self._idx + 1) % len(self._vessels)
                self._load_vessel()
                self._timer = 0.0
                self._overlay_time = 0.0
                # Start idle overlay fade (only when not manually toggled on)
                if not self._show_overlay:
                    self._idle_overlay_timer = (_IDLE_OVERLAY_FADE_IN
                                                + _IDLE_OVERLAY_HOLD
                                                + _IDLE_OVERLAY_FADE_OUT)

        # Idle overlay countdown
        if self._idle_overlay_timer > 0:
            self._idle_overlay_timer = max(0, self._idle_overlay_timer - dt)

        # Compute effective overlay alpha
        # Toggle: persistent on/off with smooth transition
        toggle_target = 1.0 if self._show_overlay else 0.0
        toggle_alpha = self._overlay_alpha
        if toggle_alpha < toggle_target:
            toggle_alpha = min(toggle_target, toggle_alpha + dt / 0.3)
        elif toggle_alpha > toggle_target:
            toggle_alpha = max(toggle_target, toggle_alpha - dt / 0.3)

        # Idle fade: brief show during auto-advance
        idle_alpha = 0.0
        remaining = self._idle_overlay_timer
        total = _IDLE_OVERLAY_FADE_IN + _IDLE_OVERLAY_HOLD + _IDLE_OVERLAY_FADE_OUT
        if remaining > 0:
            elapsed = total - remaining
            if elapsed < _IDLE_OVERLAY_FADE_IN:
                idle_alpha = elapsed / _IDLE_OVERLAY_FADE_IN
            elif remaining > _IDLE_OVERLAY_FADE_OUT:
                idle_alpha = 1.0
            else:
                idle_alpha = remaining / _IDLE_OVERLAY_FADE_OUT

        self._overlay_alpha = max(toggle_alpha, idle_alpha)
        if self._overlay_alpha > 0.01:
            self._overlay_time += dt

    def _scroll_text(self, y, text, color):
        """Draw text with continuous marquee scroll for long strings."""
        text_w = len(text) * _CHAR_W
        if text_w <= _VISIBLE_W:
            self.display.draw_text_small(2, y, text, color)
            return
        gap = 24
        total = text_w + gap
        offset = int(self._overlay_time * _SCROLL_SPEED) % total
        self.display.draw_text_small(2 - offset, y, text, color)
        self.display.draw_text_small(2 - offset + total, y, text, color)

    def _split_medium(self, medium):
        """Split medium string into two lines that fit the display."""
        max_chars = _VISIBLE_W // _CHAR_W
        if len(medium) <= max_chars:
            return medium, ""
        # Try to split at a natural break near the midpoint
        mid = max_chars
        for sep in ("; ", ", ", " (", " "):
            pos = medium.rfind(sep, 0, mid + 2)
            if pos > max_chars // 3:
                return medium[:pos + len(sep)].rstrip(), medium[pos + len(sep):]
        return medium[:mid], medium[mid:]

    def draw(self):
        d = self.display
        d.clear()

        if not self._pixels:
            d.draw_text_small(2, 28, "NO IMAGES", Colors.RED)
            d.draw_text_small(2, 36, "RUN BUILD", Colors.RED)
            return

        # Draw vessel image with crossfade
        f = self._fade
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                r, g, b = self._pixels[y][x]
                if f < 1.0 and self._prev_pixels:
                    pr, pg, pb = self._prev_pixels[y][x]
                    r = int(pr + (r - pr) * f)
                    g = int(pg + (g - pg) * f)
                    b = int(pb + (b - pb) * f)
                d.set_pixel(x, y, (r, g, b))

        # AUTO ON/OFF feedback (drawn over image, independent of info overlay)
        if self._auto_feedback_timer > 0 and self._auto_feedback_text:
            fa = min(1.0, self._auto_feedback_timer / 0.5)
            c = int(220 * fa)
            tw = len(self._auto_feedback_text) * _CHAR_W
            tx = max(0, (GRID_SIZE - tw) // 2)
            d.draw_text_small(tx, 28, self._auto_feedback_text, (c, c, c))

        # Info overlay
        alpha = self._overlay_alpha
        if alpha < 0.01 or not self._vessels:
            return

        vessel = self._vessels[self._idx]

        # Dim strips at top and bottom for text readability
        for y in range(0, 16):
            fade = alpha * min(1.0, (16 - y) / 8.0)
            if fade < 0.01:
                continue
            for x in range(GRID_SIZE):
                r, g, b = self._pixels[y][x]
                f2 = 0.65 * fade
                d.set_pixel(x, y, (int(r * (1 - f2)),
                                   int(g * (1 - f2)),
                                   int(b * (1 - f2))))
        for y in range(48, GRID_SIZE):
            fade = alpha * min(1.0, (y - 48) / 8.0)
            if fade < 0.01:
                continue
            for x in range(GRID_SIZE):
                r, g, b = self._pixels[y][x]
                f2 = 0.65 * fade
                d.set_pixel(x, y, (int(r * (1 - f2)),
                                   int(g * (1 - f2)),
                                   int(b * (1 - f2))))

        # Title
        title = _strip_accents(vessel.get("title", vessel["id"]))
        tc = (int(255 * alpha), int(255 * alpha), int(255 * alpha))
        self._scroll_text(_LINE_Y_1, title.upper(), tc)

        # Culture + date
        culture = vessel.get("culture", "")
        date = vessel.get("date", "")
        sub = f"{culture}  {date}" if culture and date else culture or date
        sc = (int(180 * alpha), int(170 * alpha), int(120 * alpha))
        self._scroll_text(_LINE_Y_2, sub.upper(), sc)

        # Medium (technique/glaze info) at bottom
        medium = _strip_accents(vessel.get("medium", ""))
        if medium:
            mc = (int(160 * alpha), int(160 * alpha), int(160 * alpha))
            line1, line2 = self._split_medium(medium.upper())
            self._scroll_text(_LINE_Y_3, line1, mc)
            if line2:
                self._scroll_text(_LINE_Y_4, line2, mc)
            elif len(self._vessels) > 1:
                counter = f"{self._idx + 1}/{len(self._vessels)}"
                cc = (int(100 * alpha), int(100 * alpha), int(100 * alpha))
                d.draw_text_small(2, _LINE_Y_4, counter, cc)
        elif len(self._vessels) > 1:
            counter = f"{self._idx + 1}/{len(self._vessels)}"
            cc = (int(100 * alpha), int(100 * alpha), int(100 * alpha))
            d.draw_text_small(2, _LINE_Y_3, counter, cc)
