"""
Lattices - 3D Crystal Lattice Structures
=========================================
Rotating 3D tiled unit cells of crystalline structures.
Shows a few repeating cells, fading at the edges to suggest the crystal goes on.

Controls:
  Left/Right   - Rotate (pauses auto-cycle)
  Up/Down      - Tilt; with a button held, zoom
  Left button  - Previous crystal
  Right button - Next crystal
  Both         - Next category
"""

import math
import random
from . import Visual, Display, Colors, GRID_SIZE
from .molecule import CPK_COLORS, CPK_RADIUS
from .lattice_data import CRYSTALS


# Extend CPK colors with additional elements for crystals
# Shiny/precious metals are boosted bright for LED visibility
LATTICE_COLORS = dict(CPK_COLORS)
LATTICE_COLORS.update({
    'C':  (210, 210, 210),     # Carbon - bright (diamond, graphite)
    'Fe': (224, 130, 75),      # Iron - warm metallic
    'Cu': (255, 200, 120),     # Copper - bright shiny copper
    'Ca': (61, 255, 0),        # Calcium - lime green
    'Ti': (240, 243, 248),     # Titanium - gleaming silver
    'Au': (255, 245, 130),     # Gold - blazing gold
    'Ag': (245, 245, 255),     # Silver - gleaming silver
    'Zn': (160, 165, 210),     # Zinc - bright blue-gray
    'Al': (225, 215, 225),     # Aluminum - bright silver
    'Cr': (220, 230, 250),     # Chromium - gleaming chrome
    'Mg': (138, 255, 0),       # Magnesium - bright green
    'F': (144, 224, 80),       # Fluorine - yellow-green
    'Be': (194, 255, 0),       # Beryllium - lime
    'B': (255, 181, 181),      # Boron - salmon
    'Zr': (148, 224, 224),     # Zirconium - cyan
    'Ni': (230, 238, 230),     # Nickel - bright silvery
    'Sn': (210, 218, 218),     # Tin - bright silver-gray
    'K': (143, 64, 212),       # Potassium - purple
    'W': (210, 218, 235),      # Tungsten - bright steel
    'Pb': (120, 122, 130),     # Lead - dull gray
    'Sb': (158, 99, 181),      # Antimony - purple-gray
    'Hg': (240, 240, 252),     # Mercury - bright liquid silver
    'Co': (240, 160, 175),     # Cobalt - bright pink
})

LATTICE_RADIUS = dict(CPK_RADIUS)
LATTICE_RADIUS.update({
    'Cu': 3,
    'Ca': 3,
    'Ti': 3,
    'Au': 3,
    'Ag': 3,
    'Zn': 3,
    'Al': 3,
    'Cr': 3,
    'Mg': 3,
    'F': 2,
    'Be': 2,
    'B': 2,
    'Zr': 3,
    'Ni': 3,
    'Sn': 3,
    'K': 3,
    'W': 3,
    'Pb': 3,
    'Sb': 3,
    'Hg': 3,
    'Co': 3,
})

BOND_COLOR = (60, 60, 60)  # Dim gray for lattice bonds

# Full names for crystal system acronyms
SYSTEM_NAMES = {
    'FCC': 'Face-Centered Cubic',
    'BCC': 'Body-Centered Cubic',
    'HCP': 'Hexagonal Close-Packed',
    'BCT': 'Body-Centered Tetragonal',
}


# Categories: (key, display_name, color)
CATEGORIES = [
    ('all', 'ALL', (255, 255, 255)),
    ('elements', 'ELEMENTS', (255, 215, 0)),
    ('alloys', 'ALLOYS', (180, 140, 100)),
    ('gems', 'GEMS', (255, 50, 200)),
    ('minerals', 'MINERALS', (100, 200, 255)),
    ('carbon', 'CARBON', (160, 160, 160)),
    ('ceramics', 'CERAMICS', (255, 150, 100)),
    ('glass', 'GLASS', (150, 220, 255)),
    ('ancient', 'ANCIENT', (210, 180, 140)),
    ('workshop', 'WORKSHOP', (255, 100, 100)),
]


def _build_category_indices():
    """Build mapping from category key to list of crystal indices."""
    indices = {'all': list(range(len(CRYSTALS)))}
    for key, _, _ in CATEGORIES:
        if key != 'all':
            indices[key] = []
    for i, crystal in enumerate(CRYSTALS):
        for cat in crystal.get('categories', []):
            if cat in indices:
                indices[cat].append(i)
    return indices


def _cell_vectors(crystal):
    """Cell edges as cartesian vectors, honouring the cell's angles."""
    a = crystal['a']
    b = crystal.get('b', a)
    c = crystal.get('c', a)
    alpha, beta, gamma = (math.radians(d) for d in
                          crystal.get('angles', (90, 90, 90)))
    cx = c * math.cos(beta)
    cy = c * (math.cos(alpha) - math.cos(beta) * math.cos(gamma)) / math.sin(gamma)
    cz = math.sqrt(c * c - cx * cx - cy * cy)
    return ((a, 0.0, 0.0),
            (b * math.cos(gamma), b * math.sin(gamma), 0.0),
            (cx, cy, cz))


class Lattice(Visual):
    name = "LATTICES"
    description = "Crystal lattice structures"
    category = "science_micro"
    GUIDE = {
        'desc': 'Rotating models of crystals built from published cell sizes and atom positions: diamond, salt, ice, metals, gems. A few cells are shown, fading at the edges where the crystal would go on. Alloys mix their atoms at random, glass is a computed random network, FULLERENE is one single molecule, and a label says so.',
        'legend': {
            'chemical formula': 'The crystal\'s formula, each element\'s letters coloured to match its atoms.',
            'second label': 'The crystal system (cubic, hexagonal and so on), or a note when the model is not one single crystal.',
        },
    }

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.category_indices = _build_category_indices()
        self.category_idx = 0
        self.crystal_pos = random.randint(0, len(CRYSTALS) - 1)
        self.rotation_y = 0.0  # Manual: left/right
        self.tilt_x = 0.0      # Manual: up/down
        self.rotation_z = 0.0  # Continuous auto-rotate around Z
        self.auto_rotate_speed = 0.3
        self.auto_cycle = True
        self.cycle_timer = 0.0
        self.cycle_duration = 10.0
        self.label_timer = 0.0
        self.scroll_offset = 0.0
        self.overlay_timer = 0.0
        self._both_held_prev = False
        self._l_was_held = False
        self._r_was_held = False
        self._zoom_used = False
        self._prepare_crystal()

    def _current_crystal_list(self):
        """Get list of crystal indices for current category."""
        key = CATEGORIES[self.category_idx][0]
        return self.category_indices.get(key, [])

    def _current_crystal_index(self):
        """Get the global CRYSTALS index for the current selection."""
        crystal_list = self._current_crystal_list()
        if not crystal_list:
            return 0
        return crystal_list[self.crystal_pos % len(crystal_list)]

    def _prepare_crystal(self):
        """Pre-compute tiled atoms, bonds, and scaling for current crystal."""
        crystal = CRYSTALS[self._current_crystal_index()]
        basis = crystal['basis']
        va, vb, vc = _cell_vectors(crystal)

        self.tiled_atoms = []
        tiles = crystal.get('tiles', (2, 2, 2))
        center = [(n - 1) / 2.0 for n in tiles]
        max_dist = math.sqrt(sum(m * m for m in center))

        # A solid solution deals its elements out at random over the sites
        dealt = [e for e, n in crystal.get('mix', ()) for _ in range(n)]
        random.Random(crystal['name']).shuffle(dealt)

        for ti in range(tiles[0]):
            for tj in range(tiles[1]):
                for tk in range(tiles[2]):
                    dist = math.sqrt(
                        (ti - center[0]) ** 2 +
                        (tj - center[1]) ** 2 +
                        (tk - center[2]) ** 2
                    )
                    fade = 1.0 - (dist / max_dist) * 0.6 if max_dist > 0 else 1.0

                    for elem, fx, fy, fz in basis:
                        if dealt:
                            elem = dealt[len(self.tiled_atoms)]
                        u, v, w = fx + ti, fy + tj, fz + tk
                        x = u * va[0] + v * vb[0] + w * vc[0]
                        y = v * vb[1] + w * vc[1]
                        z = w * vc[2]
                        self.tiled_atoms.append((elem, x, y, z, fade))

        if self.tiled_atoms:
            cx = sum(atom[1] for atom in self.tiled_atoms) / len(self.tiled_atoms)
            cy = sum(atom[2] for atom in self.tiled_atoms) / len(self.tiled_atoms)
            cz = sum(atom[3] for atom in self.tiled_atoms) / len(self.tiled_atoms)
            self.offset = (cx, cy, cz)
        else:
            self.offset = (0, 0, 0)

        max_r = 0.0
        for elem, x, y, z, fade in self.tiled_atoms:
            dx, dy, dz = x - self.offset[0], y - self.offset[1], z - self.offset[2]
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            max_r = max(max_r, r)

        target_radius = 22.0
        self.scale = target_radius / max_r if max_r > 0 else 10.0
        self._base_scale = self.scale

        self._generate_bonds(crystal)
        self.label_timer = 0.0
        self.scroll_offset = 0.0

    def _generate_bonds(self, crystal):
        """Bond each element pair closer than its listed length in angstroms."""
        self.bonds = []
        limits = crystal['bonds']
        any_pair = limits.get('any', 0)

        n = len(self.tiled_atoms)
        for i in range(n):
            e1, x1, y1, z1, f1 = self.tiled_atoms[i]
            for j in range(i + 1, n):
                e2, x2, y2, z2, f2 = self.tiled_atoms[j]
                pair = f'{e1}-{e2}' if e1 < e2 else f'{e2}-{e1}'
                cutoff = limits.get(pair, any_pair)
                if not cutoff:
                    continue
                dist = math.sqrt(
                    (x2 - x1) ** 2 +
                    (y2 - y1) ** 2 +
                    (z2 - z1) ** 2
                )
                if dist < cutoff and dist > 0.01:
                    bond_fade = min(f1, f2)
                    self.bonds.append((i, j, bond_fade))

    def handle_input(self, input_state) -> bool:
        consumed = False
        rotation_speed = 2.0
        tilt_speed = 1.5
        zoom_speed = self._base_scale * 1.0

        any_held = input_state.action_l_held or input_state.action_r_held

        if input_state.left:
            self.rotation_y -= rotation_speed * 0.016
            self.auto_cycle = False
            consumed = True
        if input_state.right:
            self.rotation_y += rotation_speed * 0.016
            self.auto_cycle = False
            consumed = True

        if any_held and (input_state.up or input_state.down):
            if input_state.up:
                self.scale = min(self._base_scale * 2.5, self.scale + zoom_speed * 0.016)
            if input_state.down:
                self.scale = max(self._base_scale * 0.3, self.scale - zoom_speed * 0.016)
            self._zoom_used = True
            self.auto_cycle = False
            consumed = True
        else:
            if input_state.up:
                self.tilt_x -= tilt_speed * 0.016
                self.auto_cycle = False
                consumed = True
            if input_state.down:
                self.tilt_x += tilt_speed * 0.016
                self.auto_cycle = False
                consumed = True

        both_held = input_state.action_l_held and input_state.action_r_held
        both_released = self._both_held_prev and not both_held

        if both_released and not self._zoom_used:
            self.category_idx = (self.category_idx + 1) % len(CATEGORIES)
            self.crystal_pos = 0
            self.cycle_timer = 0.0
            self.auto_cycle = True
            self.overlay_timer = 2.5
            self._prepare_crystal()
            consumed = True
        elif not both_held and not self._zoom_used:
            l_released = self._l_was_held and not input_state.action_l_held
            r_released = self._r_was_held and not input_state.action_r_held
            if l_released and not self._r_was_held:
                crystal_list = self._current_crystal_list()
                if crystal_list:
                    self.crystal_pos = (self.crystal_pos - 1) % len(crystal_list)
                self.cycle_timer = 0.0
                self.auto_cycle = True
                self._prepare_crystal()
                consumed = True
            elif r_released and not self._l_was_held:
                crystal_list = self._current_crystal_list()
                if crystal_list:
                    self.crystal_pos = (self.crystal_pos + 1) % len(crystal_list)
                self.cycle_timer = 0.0
                self.auto_cycle = True
                self._prepare_crystal()
                consumed = True

        if not any_held:
            self._zoom_used = False

        self._both_held_prev = both_held
        self._l_was_held = input_state.action_l_held
        self._r_was_held = input_state.action_r_held

        return consumed

    def update(self, dt: float):
        self.time += dt
        self.label_timer += dt
        self.scroll_offset += dt * 20
        self.rotation_z += self.auto_rotate_speed * dt

        if self.overlay_timer > 0:
            self.overlay_timer = max(0.0, self.overlay_timer - dt)

        if self.auto_cycle:
            self.cycle_timer += dt
            if self.cycle_timer >= self.cycle_duration:
                self.cycle_timer = 0.0
                crystal_list = self._current_crystal_list()
                if crystal_list:
                    self.crystal_pos = (self.crystal_pos + 1) % len(crystal_list)
                self._prepare_crystal()

    def _transform_point(self, x, y, z):
        """Apply rotation and project to screen coords."""
        x -= self.offset[0]
        y -= self.offset[1]
        z -= self.offset[2]
        x *= self.scale
        y *= self.scale
        z *= self.scale

        # Auto-rotation around Z axis (constant tumble)
        cos_z, sin_z = math.cos(self.rotation_z), math.sin(self.rotation_z)
        x1 = x * cos_z - y * sin_z
        y1 = x * sin_z + y * cos_z

        # Manual tilt (rotation around X axis) - controlled by up/down
        cos_t, sin_t = math.cos(self.tilt_x), math.sin(self.tilt_x)
        y2 = y1 * cos_t - z * sin_t
        z2 = y1 * sin_t + z * cos_t

        # Manual rotation around Y axis - controlled by left/right
        cos_r, sin_r = math.cos(self.rotation_y), math.sin(self.rotation_y)
        x2 = x1 * cos_r + z2 * sin_r
        z3 = -x1 * sin_r + z2 * cos_r

        screen_x = GRID_SIZE // 2 + x2
        screen_y = 28 - y2
        return screen_x, screen_y, z3

    def draw(self):
        self.display.clear(Colors.BLACK)

        crystal = CRYSTALS[self._current_crystal_index()]

        transformed = []
        for elem, ax, ay, az, fade in self.tiled_atoms:
            if fade < 0.15:
                continue
            sx, sy, sz = self._transform_point(ax, ay, az)
            transformed.append((elem, sx, sy, sz, fade))

        draw_list = []

        for i, j, bond_fade in self.bonds:
            if bond_fade < 0.15:
                continue
            e1, x1, y1, z1, f1 = self.tiled_atoms[i]
            e2, x2, y2, z2, f2 = self.tiled_atoms[j]
            sx1, sy1, sz1 = self._transform_point(x1, y1, z1)
            sx2, sy2, sz2 = self._transform_point(x2, y2, z2)
            avg_z = (sz1 + sz2) / 2
            draw_list.append(('bond', avg_z, sx1, sy1, sx2, sy2, bond_fade))

        # Crowded cells get smaller balls so the bonds stay visible
        shrink = 1 if len(self.tiled_atoms) > 50 else 0

        for elem, sx, sy, sz, fade in transformed:
            r = max(1, LATTICE_RADIUS.get(elem, 3) - shrink)
            color = LATTICE_COLORS.get(elem, (200, 200, 200))
            draw_list.append(('atom', sz, sx, sy, r, color, fade))

        draw_list.sort(key=lambda item: item[1])

        for item in draw_list:
            if item[0] == 'bond':
                _, _, x1, y1, x2, y2, fade = item
                self._draw_bond(x1, y1, x2, y2, fade)
            else:
                _, _, sx, sy, r, color, fade = item
                self._draw_atom(sx, sy, r, color, fade)

        # Bottom label: cycle between name, system, color-coded formula
        label_phase = int(self.label_timer / 4) % 3
        if label_phase == 2:
            # Color-coded formula
            formula = crystal['formula']
            # Reset scroll when label changes
            if not hasattr(self, '_last_phase') or self._last_phase != label_phase:
                self._last_phase = label_phase
                self.scroll_offset = 0
            max_chars = 14
            if len(formula) > max_chars:
                # Scroll long formulas by drawing twice with offset
                char_width = 4
                total_width = (len(formula) + 4) * char_width
                offset = int(self.scroll_offset) % total_width
                self._draw_formula(formula + "    " + formula, 2 - offset, 58)
            else:
                self._draw_formula(formula, 2, 58)
        else:
            if label_phase == 0:
                label = crystal['name']
            else:
                label = crystal.get('note') or SYSTEM_NAMES.get(
                    crystal['system'], crystal['system'])

            # Reset scroll when label changes
            if not hasattr(self, '_last_phase') or self._last_phase != label_phase:
                self._last_phase = label_phase
                self.scroll_offset = 0

            max_chars = 14
            if len(label) > max_chars:
                padded = label + "    " + label
                char_width = 4
                total_width = len(label + "    ") * char_width
                offset = int(self.scroll_offset) % total_width
                self.display.draw_text_small(2 - offset, 58, padded, Colors.WHITE)
            else:
                self.display.draw_text_small(2, 58, label, Colors.WHITE)

        # Category overlay at top
        if self.overlay_timer > 0:
            _, cat_name, cat_color = CATEGORIES[self.category_idx]
            alpha = min(1.0, self.overlay_timer / 0.5)
            oc = (int(cat_color[0] * alpha),
                  int(cat_color[1] * alpha),
                  int(cat_color[2] * alpha))
            self.display.draw_text_small(2, 2, cat_name, oc)

    def _draw_formula(self, formula, x, y):
        """Draw chemical formula with each element colored to match its atom."""
        tokens = []
        i = 0
        while i < len(formula):
            if formula[i].isupper():
                elem = formula[i]
                i += 1
                if i < len(formula) and formula[i].islower():
                    elem += formula[i]
                    i += 1
                num = ''
                while i < len(formula) and formula[i].isdigit():
                    num += formula[i]
                    i += 1
                tokens.append((elem + num, elem))
            else:
                tokens.append((formula[i], None))
                i += 1
        cursor = x
        for text, elem in tokens:
            color = LATTICE_COLORS.get(elem, (200, 200, 200)) if elem else Colors.WHITE
            self.display.draw_text_small(cursor, y, text, color)
            cursor += len(text) * 4

    def _draw_atom(self, cx, cy, r, color, fade):
        """Draw a filled circle with simple shading and fade."""
        icx = int(round(cx))
        icy = int(round(cy))

        color = (
            int(color[0] * fade),
            int(color[1] * fade),
            int(color[2] * fade),
        )

        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r:
                    dist = math.sqrt(dx * dx + dy * dy)
                    if dist < r * 0.4:
                        t = dist / (r * 0.4)
                        shade = 1.0 + (1.0 - t) * 0.4
                    else:
                        shade = 1.0 - (dist / r) * 0.3
                    c = (
                        min(255, int(color[0] * shade)),
                        min(255, int(color[1] * shade)),
                        min(255, int(color[2] * shade)),
                    )
                    self.display.set_pixel(icx + dx, icy + dy, c)

    def _draw_bond(self, x1, y1, x2, y2, fade):
        """Draw a bond line with fade applied."""
        ix1, iy1 = int(round(x1)), int(round(y1))
        ix2, iy2 = int(round(x2)), int(round(y2))
        color = (
            int(BOND_COLOR[0] * fade),
            int(BOND_COLOR[1] * fade),
            int(BOND_COLOR[2] * fade),
        )
        self.display.draw_line(ix1, iy1, ix2, iy2, color)
