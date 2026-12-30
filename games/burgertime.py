"""
BurgerTime - Classic Arcade Game (1982 Data East)
==================================================
Walk over burger ingredients to drop them down!
Avoid the enemies - use pepper to stun them.

Controls:
  Arrow Keys - Move (4-way on platforms/ladders)
  Space      - Throw pepper (limited supply)
"""

import random
from arcade import Game, GameState, InputState, Display, Colors, GRID_SIZE


# =============================================================================
# Layout constants
# =============================================================================

FLOOR_Y = [8, 16, 24, 32, 40, 48]     # 6 floors, 8px apart, shifted up for plate room
PLATE_Y = 62                           # Where completed burgers land (near bottom)

BURGER_X = [4, 20, 36, 52]            # Left edge of each 8px ingredient
INGREDIENT_WIDTH = 8

# Base burger platform zones (always present on every active floor)
# Each burger column gets a walkable zone around it
BURGER_ZONES = [
    (0, 12),    # Burger 0
    (19, 28),   # Burger 1
    (35, 44),   # Burger 2
    (51, 63),   # Burger 3
]


def compute_platform_segments(floor_code):
    """Convert a 3-char connectivity code into platform segments.

    floor_code is a 3-char string for the 3 gaps between 4 burger zones:
      'X' = walkway connects adjacent zones
      '.' = gap (no walkway)

    Returns list of (x1, x2) tuples for each contiguous platform segment.
    """
    # Start with 4 isolated zones
    zones = [list(z) for z in BURGER_ZONES]

    # Merge adjacent zones where connected
    # Process right-to-left so indices stay valid
    for i in range(2, -1, -1):
        if floor_code[i] == 'X':
            # Merge zone i and zone i+1
            zones[i][1] = zones[i + 1][1]
            zones.pop(i + 1)

    return [(z[0], z[1]) for z in zones]


# =============================================================================
# Level definitions
# =============================================================================
# Each level defines:
#   floors  - 6 connectivity codes (top to bottom)
#   ladders - list of (x, top_floor_idx, bottom_floor_idx)
#   ingredients - list of (burger_col, floor_idx, type)
#     burger_col 0-3, floor_idx 0-5

LEVELS = [
    # Level 1 — "Classic" — fully connected, dense ladders everywhere
    {
        'floors': ['XXX', 'XXX', 'XXX', 'XXX', 'XXX', 'XXX'],
        'ladders': [
            (2, 0, 1), (15, 0, 1), (26, 0, 1), (42, 0, 1), (54, 0, 1),
            (6, 1, 2), (22, 1, 2), (31, 1, 2), (47, 1, 2), (62, 1, 2),
            (2, 2, 3), (15, 2, 3), (38, 2, 3), (54, 2, 3),
            (10, 3, 4), (26, 3, 4), (31, 3, 4), (47, 3, 4), (58, 3, 4),
            (2, 4, 5), (22, 4, 5), (38, 4, 5), (54, 4, 5), (62, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 1, 'lettuce'), (0, 2, 'meat'), (0, 3, 'bun_bottom'),
            (1, 0, 'bun_top'), (1, 1, 'tomato'),  (1, 2, 'meat'), (1, 3, 'bun_bottom'),
            (2, 0, 'bun_top'), (2, 1, 'lettuce'), (2, 2, 'meat'), (2, 3, 'bun_bottom'),
            (3, 0, 'bun_top'), (3, 1, 'tomato'),  (3, 2, 'meat'), (3, 3, 'bun_bottom'),
        ],
    },
    # Level 2 — "Zigzag" — alternating connectivity forces ladder navigation
    {
        'floors': ['X.X', '.X.', 'X.X', '.X.', 'X.X', 'XXX'],
        'ladders': [
            (6, 0, 1), (22, 0, 1), (38, 0, 1), (58, 0, 1),
            (2, 1, 2), (26, 1, 2), (42, 1, 2), (54, 1, 2),
            (10, 2, 3), (22, 2, 3), (38, 2, 3), (62, 2, 3),
            (2, 3, 4), (26, 3, 4), (42, 3, 4), (54, 3, 4),
            (6, 4, 5), (22, 4, 5), (38, 4, 5), (54, 4, 5), (62, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 1, 'lettuce'), (0, 2, 'meat'), (0, 4, 'bun_bottom'),
            (1, 0, 'bun_top'), (1, 1, 'tomato'),  (1, 3, 'meat'), (1, 4, 'bun_bottom'),
            (2, 0, 'bun_top'), (2, 2, 'lettuce'), (2, 3, 'meat'), (2, 4, 'bun_bottom'),
            (3, 0, 'bun_top'), (3, 1, 'tomato'),  (3, 2, 'meat'), (3, 4, 'bun_bottom'),
        ],
    },
    # Level 3 — "Corridors" — sweeping left-right connections with ladder bridges
    {
        'floors': ['.XX', 'XX.', '.XX', 'XX.', '.XX', 'XXX'],
        'ladders': [
            (6, 0, 1), (22, 0, 1), (38, 0, 1), (54, 0, 1),
            (2, 1, 2), (10, 1, 2), (26, 1, 2), (42, 1, 2), (58, 1, 2),
            (6, 2, 3), (22, 2, 3), (38, 2, 3), (54, 2, 3),
            (2, 3, 4), (10, 3, 4), (26, 3, 4), (42, 3, 4), (58, 3, 4),
            (6, 4, 5), (22, 4, 5), (38, 4, 5), (62, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 2, 'lettuce'), (0, 3, 'meat'),    (0, 4, 'bun_bottom'),
            (1, 0, 'bun_top'), (1, 1, 'tomato'),  (1, 3, 'meat'),    (1, 4, 'bun_bottom'),
            (2, 1, 'bun_top'), (2, 2, 'lettuce'), (2, 3, 'meat'),    (2, 4, 'bun_bottom'),
            (3, 0, 'bun_top'), (3, 1, 'tomato'),  (3, 2, 'meat'),    (3, 4, 'bun_bottom'),
        ],
    },
    # Level 4 — "Islands" — heavy fragmentation, strategic ladder placement
    {
        'floors': ['X..', '..X', '.X.', 'X..', '..X', 'XXX'],
        'ladders': [
            (6, 0, 1), (22, 0, 1), (38, 0, 1), (54, 0, 1),
            (2, 1, 2), (10, 1, 2), (22, 1, 2), (42, 1, 2), (58, 1, 2),
            (6, 2, 3), (26, 2, 3), (38, 2, 3), (54, 2, 3),
            (2, 3, 4), (10, 3, 4), (22, 3, 4), (42, 3, 4), (58, 3, 4),
            (6, 4, 5), (26, 4, 5), (38, 4, 5), (54, 4, 5), (62, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 2, 'lettuce'), (0, 3, 'meat'),    (0, 4, 'bun_bottom'),
            (1, 0, 'bun_top'), (1, 1, 'tomato'),  (1, 3, 'meat'),    (1, 4, 'bun_bottom'),
            (2, 1, 'bun_top'), (2, 2, 'lettuce'), (2, 4, 'meat'),    (2, 5, 'bun_bottom'),
            (3, 0, 'bun_top'), (3, 1, 'tomato'),  (3, 2, 'meat'),    (3, 4, 'bun_bottom'),
        ],
    },
    # Level 5 — "Dense Islands" — isolated zones with rescue ladders
    {
        'floors': ['...', '.X.', '...', 'X.X', '...', 'XXX'],
        'ladders': [
            (6, 0, 1), (22, 0, 1), (38, 0, 1), (58, 0, 1),
            (2, 1, 2), (10, 1, 2), (26, 1, 2), (42, 1, 2), (54, 1, 2),
            (6, 2, 3), (22, 2, 3), (38, 2, 3), (54, 2, 3), (62, 2, 3),
            (2, 3, 4), (10, 3, 4), (26, 3, 4), (42, 3, 4), (58, 3, 4),
            (6, 4, 5), (22, 4, 5), (38, 4, 5), (54, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 2, 'lettuce'), (0, 3, 'meat'),    (0, 4, 'bun_bottom'),
            (1, 1, 'bun_top'), (1, 2, 'tomato'),  (1, 3, 'meat'),    (1, 5, 'bun_bottom'),
            (2, 1, 'bun_top'), (2, 2, 'lettuce'), (2, 3, 'tomato'),  (2, 5, 'bun_bottom'),
            (3, 0, 'bun_top'), (3, 2, 'meat'),    (3, 3, 'lettuce'), (3, 4, 'bun_bottom'),
        ],
    },
    # Level 6 — "Split" — left/right zigzag with crossing points
    {
        'floors': ['X..', '..X', 'X..', '..X', 'X..', 'XXX'],
        'ladders': [
            (6, 0, 1), (10, 0, 1), (22, 0, 1), (38, 0, 1), (54, 0, 1), (62, 0, 1),
            (2, 1, 2), (10, 1, 2), (26, 1, 2), (38, 1, 2), (54, 1, 2),
            (6, 2, 3), (22, 2, 3), (42, 2, 3), (58, 2, 3),
            (2, 3, 4), (10, 3, 4), (26, 3, 4), (38, 3, 4), (54, 3, 4), (62, 3, 4),
            (6, 4, 5), (22, 4, 5), (42, 4, 5), (58, 4, 5),
        ],
        'ingredients': [
            (0, 0, 'bun_top'), (0, 2, 'meat'),    (0, 3, 'lettuce'), (0, 4, 'bun_bottom'),
            (1, 0, 'bun_top'), (1, 1, 'tomato'),  (1, 3, 'meat'),    (1, 4, 'bun_bottom'),
            (2, 1, 'bun_top'), (2, 2, 'lettuce'), (2, 4, 'meat'),    (2, 5, 'bun_bottom'),
            (3, 1, 'bun_top'), (3, 2, 'tomato'),  (3, 3, 'lettuce'), (3, 5, 'bun_bottom'),
        ],
    },
]


class BurgerTime(Game):
    name = "BURGER TIME"
    description = "Stack the burgers!"
    category = "arcade"
    GUIDE = {
        'desc': 'Walk across burger ingredients to drop them down platforms — each enemy riding a piece adds an extra floor of travel (and survives the landing, briefly stunned). Dodge the hot dogs, pickles, and eggs. Peppers are earned only from bonus food, so grab it when it appears. Assemble all burgers to clear the level.',
        'how': 'You start with 3 lives and 5 peppers. Dropping an ingredient scores 50 points per floor it falls, crushing an enemy under it adds 300, and dropping it with enemies aboard adds 500 for one, doubling with each extra rider. Clearing every burger on a level scores extra points and moves you to the next level; losing all 3 lives ends the game.',
        'legend': {
            'top-left number': 'Your score.',
            'L#': 'Current level number.',
            'P#': 'Peppers left — throw one with the action button to stun an enemy.',
        },
    }

    # Colors
    CHEF_COLOR = Colors.WHITE
    CHEF_HAT = Colors.WHITE
    CHEF_BODY = (100, 100, 200)  # Blue clothes
    CHEF_SKIN = (255, 200, 150)

    PLATFORM_COLOR = (100, 80, 60)  # Brown
    PLATFORM_EDGE = (80, 60, 40)
    LADDER_COLOR = (150, 200, 255)  # Light blue

    # Ingredient colors
    BUN_TOP_COLOR = (210, 160, 80)     # Golden brown
    LETTUCE_COLOR = (80, 200, 80)      # Green
    MEAT_COLOR = (139, 69, 19)         # Brown
    TOMATO_COLOR = (200, 50, 50)       # Red
    BUN_BOTTOM_COLOR = (180, 140, 60)  # Darker golden

    # Enemy colors
    HOTDOG_COLOR = (200, 100, 80)
    EGG_COLOR = Colors.WHITE
    EGG_YOLK = Colors.YELLOW
    PICKLE_COLOR = (80, 160, 80)

    PEPPER_COLOR = Colors.YELLOW

    # Game constants
    MOVE_SPEED = 14.0
    CLIMB_SPEED = 12.0
    ENEMY_SPEED = 11.0
    ENEMY_CLIMB_SPEED = 7.0  # Scaled with ENEMY_SPEED (11/7 of the old 4.5)
    INGREDIENT_FALL_SPEED = 25.0
    CASCADE_DELAY = 0.12  # Stagger between cascade steps

    def __init__(self, display: Display):
        super().__init__(display)
        self.reset()

    def reset(self):
        self.state = GameState.PLAYING
        self.score = 0
        self.lives = 3
        self.level = 1
        self.peppers = 5

        # Chef position
        self.chef_x = 30.0
        self.chef_y = float(FLOOR_Y[5])
        self.on_ladder = False
        self.facing = 1  # 1=right, -1=left
        self.walk_frame = 0
        self.walk_timer = 0.0

        # Pepper attack
        self.pepper_active = False
        self.pepper_x = 0
        self.pepper_y = 0
        self.pepper_timer = 0.0

        # Bonus food economy: every ~8-10 drops a treat appears
        self.drop_count = 0
        self.next_bonus_at = random.randint(8, 10)
        self.bonus_food = None  # {'x', 'y', 'type', 'timer'}

        # Build level
        self.build_level()

        # Win check
        self.win_timer = 0.0

    def build_level(self):
        """Build platforms, ladders, ingredients, and enemies from level data."""
        self.platforms = []
        self.ladders = []
        self.ingredients = []
        self.enemies = []
        self.plates = []
        self.plate_slots = [0] * len(BURGER_X)  # Track stacking per column

        level_data = LEVELS[(self.level - 1) % len(LEVELS)]

        # Build platforms from floor connectivity codes
        for floor_idx, floor_code in enumerate(level_data['floors']):
            y = FLOOR_Y[floor_idx]
            segments = compute_platform_segments(floor_code)
            for x1, x2 in segments:
                self.platforms.append({
                    'x1': x1, 'x2': x2, 'y': y,
                    'floor_idx': floor_idx,
                })

        # Build ladders
        for lx, top_floor, bot_floor in level_data['ladders']:
            self.ladders.append({
                'x': lx,
                'y1': FLOOR_Y[top_floor],
                'y2': FLOOR_Y[bot_floor],
            })

        # Build ingredients
        for burger_col, floor_idx, ing_type in level_data['ingredients']:
            self.ingredients.append({
                'type': ing_type,
                'x': BURGER_X[burger_col],
                'y': FLOOR_Y[floor_idx] - 2,
                'width': INGREDIENT_WIDTH,
                'walked': [False] * INGREDIENT_WIDTH,
                'falling': False,
                'fall_speed': 0,
                'fall_delay': 0.0,
                'target_y': None,
                'carrying_enemies': [],
                'col_idx': burger_col,
                'floor_idx': floor_idx,
                'at_plate': False,
            })

        # Plates at bottom for each burger column
        for bx in BURGER_X:
            self.plates.append({'x': bx, 'y': PLATE_Y})

        # Spawn enemies — our own staged composition
        # (hotdogs, eggs, pickles) per level
        spawn_table = [
            (2, 1, 0),  # Level 1: 2 hotdogs, 1 egg
            (3, 1, 0),  # Level 2: 3 hotdogs, 1 egg
            (2, 1, 1),  # Level 3: 2 hotdogs, 1 egg, 1 pickle
            (2, 1, 2),  # Level 4: 2 hotdogs, 1 egg, 2 pickles
            (3, 1, 2),  # Level 5+: 3 hotdogs, 1 egg, 2 pickles
        ]
        idx = min(self.level - 1, len(spawn_table) - 1)
        n_hotdog, n_egg, n_pickle = spawn_table[idx]
        enemy_list = (['hotdog'] * n_hotdog +
                      ['egg'] * n_egg +
                      ['pickle'] * n_pickle)

        for enemy_type in enemy_list:
            # Spawn on upper floors (0-3), avoiding bottom floor
            floor_idx = random.randint(0, 3)
            ex = self._random_x_on_floor(floor_idx)
            self.enemies.append({
                'type': enemy_type,
                'x': float(ex),
                'y': float(FLOOR_Y[floor_idx]),
                'on_ladder': False,
                'stunned': 2.0,  # Brief grace period at level start
                'direction': random.choice([-1, 1]),
                'wander_timer': 0.0,
                'reverse_cooldown': 0.0,
                'ladder_target_y': None,
                'ladder_encounter_cd': 0.0,
                'dead': False,
                'riding': False,
                'respawn_timer': 0.0,
            })

    def _random_x_on_floor(self, floor_idx):
        """Return a random valid x position on the given floor."""
        level_data = LEVELS[(self.level - 1) % len(LEVELS)]
        floor_code = level_data['floors'][floor_idx]
        segments = compute_platform_segments(floor_code)
        seg = random.choice(segments)
        # Pick a position with some margin from edges
        margin = 3
        x1 = seg[0] + margin
        x2 = seg[1] - margin
        if x2 < x1:
            return (seg[0] + seg[1]) // 2
        return random.randint(x1, x2)

    def get_platform_at(self, x, y):
        """Check if there's a platform at this position."""
        for platform in self.platforms:
            if platform['x1'] <= x <= platform['x2']:
                if abs(y - platform['y']) < 3:
                    return platform
        return None

    def _on_platform_segment(self, x, y):
        """Check if position (x, y) is on a valid platform segment.

        Returns True if x is within some platform at floor y.
        """
        for platform in self.platforms:
            if abs(y - platform['y']) < 3:
                if platform['x1'] <= x <= platform['x2']:
                    return True
        return False

    def get_ladder_at(self, x, y, prefer_up=False, prefer_down=False):
        """Check if there's a ladder at this position.

        When at a boundary between two ladders, prefer_up/prefer_down
        helps select the right one for the direction we want to go.
        """
        candidates = []
        for ladder in self.ladders:
            if abs(x - ladder['x']) < 3:
                if ladder['y1'] - 2 <= y <= ladder['y2'] + 2:
                    candidates.append(ladder)

        if not candidates:
            return None

        if len(candidates) == 1:
            return candidates[0]

        # Multiple ladders at this position (boundary case)
        if prefer_up:
            for ladder in candidates:
                if ladder['y1'] < y:
                    return ladder
        elif prefer_down:
            for ladder in candidates:
                if ladder['y2'] > y:
                    return ladder

        return candidates[0]

    def update(self, input_state: InputState, dt: float):
        if self.state != GameState.PLAYING:
            return

        # Win animation
        if self.win_timer > 0:
            self.win_timer -= dt
            if self.win_timer <= 0:
                self.next_level()
            return

        # Update pepper
        if self.pepper_active:
            self.pepper_timer -= dt
            if self.pepper_timer <= 0:
                self.pepper_active = False

        # Bonus food: pickup gives +500 and +1 pepper
        if self.bonus_food:
            self.bonus_food['timer'] -= dt
            if self.bonus_food['timer'] <= 0:
                self.bonus_food = None
            elif (abs(self.chef_x - self.bonus_food['x']) < 3 and
                  abs(self.chef_y - self.bonus_food['y']) < 3):
                self.score += 500
                self.peppers = min(self.peppers + 1, 9)
                self.bonus_food = None

        # Chef movement
        self.update_chef(input_state, dt)

        # Check ingredient walking
        self.check_ingredient_walk()

        # Update falling ingredients
        self.update_ingredients(dt)

        # Update enemies
        self.update_enemies(dt)

        # Check enemy collision with chef
        self.check_enemy_collision()

        # Check win condition
        if self.check_win():
            self.win_timer = 1.5
            self.score += 100 * self.level

    def update_chef(self, input_state: InputState, dt: float):
        """Update chef movement with platform-edge bounds checking."""
        moved = False

        ladder = self.get_ladder_at(self.chef_x, self.chef_y,
                                     prefer_up=input_state.up,
                                     prefer_down=input_state.down)
        platform = self.get_platform_at(self.chef_x, self.chef_y)

        if self.on_ladder:
            # Safety: if we've climbed past the ladder bounds, exit ladder
            if not ladder:
                self.on_ladder = False
                nearest_floor = min(FLOOR_Y, key=lambda f: abs(f - self.chef_y))
                if abs(self.chef_y - nearest_floor) < 4:
                    self.chef_y = float(nearest_floor)
            # Climbing movement
            elif input_state.up:
                self.chef_y -= self.CLIMB_SPEED * dt
                moved = True
                if ladder and self.chef_y < ladder['y1']:
                    self.chef_y = ladder['y1']
                    self.on_ladder = False
            elif input_state.down:
                self.chef_y += self.CLIMB_SPEED * dt
                moved = True
                if ladder and self.chef_y > ladder['y2']:
                    self.chef_y = ladder['y2']
                    self.on_ladder = False

            # Step off ladder horizontally
            if input_state.left or input_state.right:
                if platform:
                    self.on_ladder = False
        else:
            # Snap y to nearest floor to prevent drift
            nearest_floor = min(FLOOR_Y, key=lambda f: abs(f - self.chef_y))
            if abs(self.chef_y - nearest_floor) < 3:
                self.chef_y = float(nearest_floor)

            # Platform movement with edge checking
            if input_state.left:
                new_x = self.chef_x - self.MOVE_SPEED * dt
                if self._on_platform_segment(new_x, self.chef_y):
                    self.chef_x = new_x
                    self.facing = -1
                    moved = True
                else:
                    self.facing = -1
            elif input_state.right:
                new_x = self.chef_x + self.MOVE_SPEED * dt
                if self._on_platform_segment(new_x, self.chef_y):
                    self.chef_x = new_x
                    self.facing = 1
                    moved = True
                else:
                    self.facing = 1

            # Grab ladder — only if there's room to climb in the desired direction
            if input_state.up and ladder and ladder['y1'] < self.chef_y - 1:
                self.on_ladder = True
                self.chef_x = float(ladder['x'])
            elif input_state.down and ladder and ladder['y2'] > self.chef_y + 1:
                self.on_ladder = True
                self.chef_x = float(ladder['x'])

        # Throw pepper (either action button)
        if (input_state.action_l or input_state.action_r) and self.peppers > 0 and not self.pepper_active:
            self.peppers -= 1
            self.pepper_active = True
            self.pepper_x = self.chef_x + (self.facing * 6)
            self.pepper_y = self.chef_y
            self.pepper_timer = 0.5

            # Stun nearby enemies
            for enemy in self.enemies:
                if enemy.get('dead') or enemy.get('riding'):
                    continue
                if abs(enemy['x'] - self.pepper_x) < 10 and abs(enemy['y'] - self.pepper_y) < 8:
                    enemy['stunned'] = 3.0

        # Walk animation
        if moved:
            self.walk_timer += dt
            if self.walk_timer > 0.12:
                self.walk_timer = 0
                self.walk_frame = (self.walk_frame + 1) % 2

    def check_ingredient_walk(self):
        """Check if chef is walking over any ingredients."""
        chef_left = int(self.chef_x) - 2
        chef_right = int(self.chef_x) + 2

        for ing in self.ingredients:
            if ing['falling']:
                continue

            # Check if chef is on this ingredient's level and overlapping
            if abs(self.chef_y - (ing['y'] + 2)) < 3:
                for i in range(ing['width']):
                    pixel_x = ing['x'] + i
                    if chef_left <= pixel_x <= chef_right:
                        ing['walked'][i] = True

                # Check if fully walked - drop it
                if all(ing['walked']):
                    # Don't drop if this column already has a cascade in progress
                    col_busy = any(
                        o['falling'] and o['col_idx'] == ing['col_idx']
                        for o in self.ingredients
                    )
                    if not col_busy:
                        self.drop_ingredient(ing)
                        self._count_drop()

    def _count_drop(self):
        """Every ~8-10 drop events, a bonus food appears mid-screen."""
        self.drop_count += 1
        if self.drop_count >= self.next_bonus_at and self.bonus_food is None:
            self.drop_count = 0
            self.next_bonus_at = random.randint(8, 10)
            self.bonus_food = {
                'x': random.choice([24, 38]),
                'y': float(FLOOR_Y[random.choice([2, 3])]),
                'type': random.choice(['icecream', 'coffee', 'fries']),
                'timer': 8.0,
            }

    def drop_ingredient(self, ingredient, delay=0.0, min_y=None):
        """Drop an ingredient, recursively cascading anything in its path.

        A piece falls exactly 1 + (number of riding enemies) floors; it goes
        to the plate only when that travel exhausts the floors below it.
        Pieces knocked down by a faller land below it (min_y), so a chain
        settles one floor apart. The cascade is set up deterministically with
        staggered delays so each piece visually pushes the next one down.
        """
        ingredient['walked'] = [False] * ingredient['width']

        # Check for enemies riding on this ingredient
        num_riding = 0
        for enemy in self.enemies:
            if enemy.get('dead') or enemy.get('riding') or enemy['stunned'] > 0:
                continue
            if (ingredient['x'] <= enemy['x'] <= ingredient['x'] + ingredient['width'] and
                    abs(enemy['y'] - ingredient['y'] - 2) < 5):
                ingredient['carrying_enemies'].append(enemy)
                enemy['riding'] = True  # Visible & frozen until landing
                num_riding += 1

        if num_riding > 0:
            self.score += 500 * (2 ** (num_riding - 1))

        col = ingredient['col_idx']
        current_y = ingredient['y']
        bx_center = BURGER_X[col] + INGREDIENT_WIDTH // 2

        # Floors below with a platform under this burger column
        floors_below = []
        for fy in FLOOR_Y:
            if fy <= current_y + 4:
                continue
            for plat in self.platforms:
                if abs(plat['y'] - fy) < 2 and plat['x1'] <= bx_center <= plat['x2']:
                    floors_below.append(fy)
                    break

        # A knocked-down piece must settle below whatever knocked it down
        reachable = (floors_below if min_y is None
                     else [fy for fy in floors_below if fy > min_y + 2])

        # Each rider adds one extra floor of travel
        levels = 1 + num_riding

        if len(reachable) >= levels:
            target_floor = reachable[levels - 1]
            target_y = target_floor - 2
            fell = sum(1 for fy in floors_below if fy <= target_floor)
        else:
            # Travel exhausts the floors — land at the plate
            fell = len(floors_below) + 1
            slot = self.plate_slots[col]
            target_y = PLATE_Y - 2 - (slot * 2)
            self.plate_slots[col] += 1
            ingredient['at_plate'] = True

        # +50 per floor fallen
        self.score += 50 * fell

        # Recursive cascade: knock down any resting ingredient in the fall
        # path, each settling one floor below the piece above it
        in_path = sorted(
            [o for o in self.ingredients
             if o is not ingredient and not o['falling']
             and not o.get('at_plate') and o['col_idx'] == col
             and current_y < o['y'] <= target_y + 2],
            key=lambda o: o['y']
        )
        d = delay + self.CASCADE_DELAY
        push_below = target_y
        for other in in_path:
            if other['falling']:  # Already dropped by a nested cascade
                continue
            self.drop_ingredient(other, delay=d, min_y=push_below)
            push_below = other['target_y']
            d += self.CASCADE_DELAY

        ingredient['target_y'] = target_y
        ingredient['falling'] = True
        ingredient['fall_delay'] = delay
        ingredient['fall_speed'] = self.INGREDIENT_FALL_SPEED

    def update_ingredients(self, dt: float):
        """Update falling ingredients (cascade is pre-computed in drop_ingredient)."""
        for ing in self.ingredients:
            if not ing['falling']:
                continue

            # Wait for cascade delay before starting to fall
            if ing['fall_delay'] > 0:
                ing['fall_delay'] -= dt
                continue

            ing['y'] += ing['fall_speed'] * dt

            # Move carried enemies (they ride the ingredient down)
            for enemy in ing['carrying_enemies']:
                enemy['y'] = ing['y']

            # Crush enemies in the path of the falling ingredient — kills them
            for enemy in self.enemies:
                if enemy in ing['carrying_enemies']:
                    continue
                if enemy.get('dead') or enemy.get('riding') or enemy['stunned'] > 0:
                    continue
                if (ing['x'] - 1 <= enemy['x'] <= ing['x'] + ing['width'] + 1 and
                        abs(enemy['y'] - ing['y'] - 2) < 4):
                    enemy['dead'] = True
                    enemy['respawn_timer'] = 4.0
                    self.score += 300

            # Check if reached target
            if ing['y'] >= ing['target_y']:
                ing['y'] = ing['target_y']
                ing['falling'] = False
                # Riders survive the landing — stunned on the resting floor
                for enemy in ing['carrying_enemies']:
                    enemy['riding'] = False
                    if ing.get('at_plate'):
                        # Carried all the way down — gone (respawns later)
                        enemy['dead'] = True
                        enemy['respawn_timer'] = 4.0
                    else:
                        enemy['stunned'] = 1.5
                        enemy['y'] = float(min(
                            FLOOR_Y, key=lambda f: abs(f - (ing['y'] + 2))))
                        enemy['on_ladder'] = False
                ing['carrying_enemies'] = []
                # Update floor_idx to match new y position
                if not ing.get('at_plate'):
                    for fi, fy in enumerate(FLOOR_Y):
                        if abs((ing['y'] + 2) - fy) < 3:
                            ing['floor_idx'] = fi
                            break

    def _find_target_ladder(self, ex, ey, want_up):
        """Find nearest reachable ladder that goes up or down from (ex, ey)."""
        # Find which platform segment the enemy is on
        on_seg = None
        for plat in self.platforms:
            if abs(plat['y'] - ey) < 3 and plat['x1'] <= ex <= plat['x2']:
                on_seg = plat
                break
        if not on_seg:
            return None

        best = None
        best_dist = float('inf')
        for ladder in self.ladders:
            # Ladder must be on our platform segment (walkable)
            if ladder['x'] < on_seg['x1'] or ladder['x'] > on_seg['x2']:
                continue
            # Ladder must span our floor
            if ladder['y1'] > ey + 3 or ladder['y2'] < ey - 3:
                continue
            # Must extend in the desired direction
            if want_up and ladder['y1'] >= ey - 2:
                continue
            if not want_up and ladder['y2'] <= ey + 2:
                continue

            dist = abs(ladder['x'] - ex)
            if dist < best_dist:
                best_dist = dist
                best = ladder

        return best

    def update_enemies(self, dt: float):
        """Update enemy AI — ladder-happy pathfinding with no-reverse constraint."""
        for enemy in self.enemies:
            # Riding enemies are frozen on a falling ingredient
            if enemy.get('riding'):
                continue

            # Dead enemies respawn after a delay, entering from a playfield
            # edge (the edge burger zones are always walkable)
            if enemy.get('dead'):
                enemy['respawn_timer'] -= dt
                if enemy['respawn_timer'] <= 0:
                    side = random.choice([-1, 1])
                    floor_idx = random.randint(0, 2)
                    enemy['x'] = 2.0 if side < 0 else 61.0
                    enemy['y'] = float(FLOOR_Y[floor_idx])
                    enemy['direction'] = -side  # Walk inward
                    enemy['dead'] = False
                    enemy['stunned'] = 1.5
                    enemy['on_ladder'] = False
                    enemy['wander_timer'] = 0.5
                    enemy['ladder_target_y'] = None
                    enemy['ladder_encounter_cd'] = 0.0
                continue

            if enemy['stunned'] > 0:
                enemy['stunned'] -= dt
                continue

            # Tick down cooldowns
            if enemy['reverse_cooldown'] > 0:
                enemy['reverse_cooldown'] -= dt
            if enemy['ladder_encounter_cd'] > 0:
                enemy['ladder_encounter_cd'] -= dt

            dx = self.chef_x - enemy['x']
            dy = self.chef_y - enemy['y']

            # Speed scales with level but caps below the chef's 14 so
            # enemies can always be outrun (climb stays proportional)
            mult = min(1 + self.level * 0.08, 12.5 / self.ENEMY_SPEED)
            h_speed = self.ENEMY_SPEED * mult
            v_speed = self.ENEMY_CLIMB_SPEED * mult

            if enemy['on_ladder']:
                ladder = self.get_ladder_at(enemy['x'], enemy['y'])
                # Use ladder_target_y if set (from ladder-happy encounter),
                # otherwise climb toward chef's floor
                target_y = enemy.get('ladder_target_y')
                if target_y is not None:
                    climb_dy = target_y - enemy['y']
                else:
                    climb_dy = dy

                if abs(climb_dy) > 2:
                    if climb_dy < 0:
                        enemy['y'] -= v_speed * dt
                        if ladder and enemy['y'] < ladder['y1']:
                            enemy['y'] = float(ladder['y1'])
                            enemy['on_ladder'] = False
                            enemy['ladder_target_y'] = None
                            enemy['wander_timer'] = 0.4
                    else:
                        enemy['y'] += v_speed * dt
                        if ladder and enemy['y'] > ladder['y2']:
                            enemy['y'] = float(ladder['y2'])
                            enemy['on_ladder'] = False
                            enemy['ladder_target_y'] = None
                            enemy['wander_timer'] = 0.4
                else:
                    # Reached target floor — snap and step off
                    enemy['on_ladder'] = False
                    enemy['ladder_target_y'] = None
                    nearest = min(FLOOR_Y, key=lambda f: abs(f - enemy['y']))
                    enemy['y'] = float(nearest)
                    enemy['wander_timer'] = 0.4
            else:
                # Snap y to nearest floor to prevent drift
                nearest = min(FLOOR_Y, key=lambda f: abs(f - enemy['y']))
                if abs(enemy['y'] - nearest) < 3:
                    enemy['y'] = float(nearest)

                # Wander mode: patrol back and forth, don't pathfind
                if enemy['wander_timer'] > 0:
                    enemy['wander_timer'] -= dt
                    self._enemy_wander(enemy, h_speed, dt)
                elif abs(dy) > 6:
                    # Different floor — find a ladder to get closer
                    want_up = dy < 0
                    target_ladder = self._find_target_ladder(
                        enemy['x'], enemy['y'], want_up)

                    if target_ladder:
                        ldx = target_ladder['x'] - enemy['x']
                        if abs(ldx) < 3:
                            # At the ladder — take it
                            enemy['on_ladder'] = True
                            enemy['x'] = float(target_ladder['x'])
                        else:
                            # Walk toward the ladder
                            direction = 1 if ldx > 0 else -1
                            # Respect reverse cooldown
                            if direction != enemy['direction'] and enemy['reverse_cooldown'] > 0:
                                direction = enemy['direction']
                            new_x = enemy['x'] + direction * h_speed * dt
                            if self._on_platform_segment(new_x, enemy['y']):
                                enemy['x'] = new_x
                                if direction != enemy['direction']:
                                    enemy['reverse_cooldown'] = 0.3
                                enemy['direction'] = direction
                            else:
                                # Can't reach ladder — wander to find another path
                                enemy['direction'] = -direction
                                enemy['reverse_cooldown'] = 0.3
                                enemy['wander_timer'] = 0.6
                    else:
                        # No useful ladder — wander until one becomes reachable
                        enemy['wander_timer'] = 0.8
                        self._enemy_wander(enemy, h_speed, dt)
                else:
                    # Same floor — chase player, but occasionally wander
                    if random.random() < 0.005:
                        enemy['wander_timer'] = random.uniform(0.4, 1.0)
                        enemy['direction'] = random.choice([-1, 1])
                    else:
                        self._enemy_chase_horizontal(enemy, dx, h_speed, dt)

                # Ladder-happy: check if we walked over a ladder (even on same floor).
                # Skip during wander (post-ladder cooldown) and encounter cooldown
                # (ensures one roll per ladder crossing, not per frame).
                if (not enemy['on_ladder'] and enemy['wander_timer'] <= 0
                        and enemy['ladder_encounter_cd'] <= 0):
                    self._check_ladder_encounter(enemy)

    def _enemy_wander(self, enemy, speed, dt):
        """Patrol in current direction, reversing at platform edges (with cooldown)."""
        new_x = enemy['x'] + enemy['direction'] * speed * dt
        if self._on_platform_segment(new_x, enemy['y']):
            enemy['x'] = new_x
        else:
            # Only reverse if cooldown has expired
            if enemy['reverse_cooldown'] <= 0:
                enemy['direction'] *= -1
                enemy['reverse_cooldown'] = 0.3

    def _enemy_chase_horizontal(self, enemy, dx, speed, dt):
        """Move enemy toward player horizontally, with no-reverse cooldown."""
        # Determine chase direction
        chase_dir = -1 if dx < 0 else 1

        # If chase wants a reversal but cooldown is active, keep current direction
        if chase_dir != enemy['direction'] and enemy['reverse_cooldown'] > 0:
            chase_dir = enemy['direction']

        new_x = enemy['x'] + chase_dir * speed * dt
        if self._on_platform_segment(new_x, enemy['y']):
            enemy['x'] = new_x
            if chase_dir != enemy['direction']:
                enemy['reverse_cooldown'] = 0.3
            enemy['direction'] = chase_dir
        else:
            # Hit edge — only reverse if cooldown allows
            if enemy['reverse_cooldown'] <= 0:
                enemy['direction'] = -chase_dir
                enemy['reverse_cooldown'] = 0.3

    def _check_ladder_encounter(self, enemy):
        """Ladder-happy: 30% chance to grab any ladder the enemy walks over.

        Sets ladder_target_y so the climbing code knows which floor to exit at,
        like the demo AI's ladder_exit_y pattern.
        """
        for ladder in self.ladders:
            if abs(enemy['x'] - ladder['x']) < 3:
                # Must span our current floor
                if ladder['y1'] > enemy['y'] + 3 or ladder['y2'] < enemy['y'] - 3:
                    continue
                # Find adjacent floors reachable via this ladder
                floors_up = [fy for fy in FLOOR_Y
                             if fy < enemy['y'] - 2 and fy >= ladder['y1'] - 2]
                floors_down = [fy for fy in FLOOR_Y
                               if fy > enemy['y'] + 2 and fy <= ladder['y2'] + 2]
                if not floors_up and not floors_down:
                    continue
                # One roll per ladder crossing — cooldown prevents re-checking
                enemy['ladder_encounter_cd'] = 1.0
                # 30% chance to take it
                if random.random() < 0.30:
                    # Pick climb direction: prefer toward player, 30% wrong way
                    dy = self.chef_y - enemy['y']
                    want_up = dy < 0
                    if floors_up and floors_down:
                        if random.random() < 0.30:
                            want_up = not want_up  # Go wrong way
                    elif floors_up:
                        want_up = True
                    else:
                        want_up = False

                    # Pick the nearest floor in the chosen direction
                    if want_up and floors_up:
                        target_y = max(floors_up)  # closest floor above
                    elif not want_up and floors_down:
                        target_y = min(floors_down)  # closest floor below
                    elif floors_up:
                        target_y = max(floors_up)
                    else:
                        target_y = min(floors_down)

                    enemy['on_ladder'] = True
                    enemy['x'] = float(ladder['x'])
                    enemy['ladder_target_y'] = float(target_y)
                    return
                break  # Decided to walk past — skip remaining ladders

    def check_enemy_collision(self):
        """Check if chef collides with any enemy."""
        for enemy in self.enemies:
            if enemy.get('dead') or enemy.get('riding') or enemy['stunned'] > 0:
                continue

            if (abs(enemy['x'] - self.chef_x) < 3 and
                    abs(enemy['y'] - self.chef_y) < 3):
                self.die()
                return

    def die(self):
        """Chef loses a life."""
        self.lives -= 1
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
        else:
            # Respawn chef on bottom floor
            self.chef_x = float(self._random_x_on_floor(5))
            self.chef_y = float(FLOOR_Y[5])
            self.on_ladder = False

            # Reset enemies to upper floors
            for enemy in self.enemies:
                floor_idx = random.randint(0, 3)
                enemy['x'] = float(self._random_x_on_floor(floor_idx))
                enemy['y'] = float(FLOOR_Y[floor_idx])
                enemy['stunned'] = 2.0
                enemy['on_ladder'] = False
                enemy['wander_timer'] = 0.0
                enemy['reverse_cooldown'] = 0.0
                enemy['ladder_target_y'] = None
                enemy['ladder_encounter_cd'] = 0.0
                enemy['dead'] = False
                enemy['riding'] = False
                enemy['respawn_timer'] = 0.0

            # Detach riders from falling ingredients — the enemies were just
            # reset above, so a piece landing later must not yank them back
            for ing in self.ingredients:
                ing['carrying_enemies'] = []

    def check_win(self):
        """Check if all ingredients have reached the plate."""
        for ing in self.ingredients:
            if ing['falling']:
                return False
            if not ing['at_plate']:
                return False
        return True

    def next_level(self):
        """Advance to next level. Peppers carry over — restock via bonus food."""
        self.level += 1
        self.chef_x = float(self._random_x_on_floor(5))
        self.chef_y = float(FLOOR_Y[5])
        self.on_ladder = False
        self.build_level()

    def draw(self):
        self.display.clear(Colors.BLACK)

        # Draw plates
        for plate in self.plates:
            self.display.draw_rect(plate['x'], plate['y'], INGREDIENT_WIDTH, 2, Colors.GRAY)

        # Draw platforms
        for platform in self.platforms:
            for x in range(platform['x1'], platform['x2'] + 1):
                self.display.set_pixel(x, platform['y'], self.PLATFORM_COLOR)
                self.display.set_pixel(x, platform['y'] + 1, self.PLATFORM_EDGE)

        # Draw ladders
        for ladder in self.ladders:
            for y in range(ladder['y1'], ladder['y2'] + 1):
                self.display.set_pixel(ladder['x'] - 1, y, self.LADDER_COLOR)
                self.display.set_pixel(ladder['x'] + 1, y, self.LADDER_COLOR)
                if y % 3 == 0:
                    self.display.set_pixel(ladder['x'], y, self.LADDER_COLOR)

        # Draw ingredients
        for ing in self.ingredients:
            self.draw_ingredient(ing)

        # Draw bonus food
        if self.bonus_food:
            self.draw_bonus_food()

        # Draw pepper effect
        if self.pepper_active:
            for i in range(3):
                px = int(self.pepper_x) + random.randint(-2, 2)
                py = int(self.pepper_y) + random.randint(-2, 2)
                self.display.set_pixel(px, py, self.PEPPER_COLOR)

        # Draw enemies
        for enemy in self.enemies:
            self.draw_enemy(enemy)

        # Draw chef
        self.draw_chef()

        # Draw HUD
        self.draw_hud()

    def draw_ingredient(self, ing):
        """Draw a burger ingredient with per-column sag for walked portions."""
        x, y = int(ing['x']), int(ing['y'])

        for i in range(8):
            px = x + i
            dy = 1 if ing['walked'][i] else 0

            if ing['type'] == 'bun_top':
                # Row 0: columns 1-6, sesame seeds at 2 and 5
                if 1 <= i <= 6:
                    c = Colors.WHITE if i in (2, 5) else self.BUN_TOP_COLOR
                    self.display.set_pixel(px, y + dy, c)
                # Row 1: all 8 columns
                self.display.set_pixel(px, y + 1 + dy, self.BUN_TOP_COLOR)

            elif ing['type'] == 'lettuce':
                if i % 2 == 0:
                    self.display.set_pixel(px, y + dy, (60, 180, 60))
                    self.display.set_pixel(px, y + 1 + dy, self.LETTUCE_COLOR)
                else:
                    self.display.set_pixel(px, y + dy, self.LETTUCE_COLOR)
                    self.display.set_pixel(px, y + 1 + dy, (60, 180, 60))

            elif ing['type'] == 'meat':
                r0 = (100, 50, 10) if i in (2, 5) else self.MEAT_COLOR
                self.display.set_pixel(px, y + dy, r0)
                self.display.set_pixel(px, y + 1 + dy, self.MEAT_COLOR)

            elif ing['type'] == 'tomato':
                self.display.set_pixel(px, y + dy, self.TOMATO_COLOR)
                r1 = (255, 200, 200) if i in (2, 5) else self.TOMATO_COLOR
                self.display.set_pixel(px, y + 1 + dy, r1)

            elif ing['type'] == 'bun_bottom':
                self.display.set_pixel(px, y + dy, self.BUN_BOTTOM_COLOR)
                self.display.set_pixel(px, y + 1 + dy, self.BUN_BOTTOM_COLOR)

    def draw_bonus_food(self):
        """Draw the 3px bonus item standing on its floor."""
        x = int(self.bonus_food['x'])
        y = int(self.bonus_food['y'])
        colors = {
            'icecream': ((255, 220, 230), (255, 120, 170), (210, 160, 80)),
            'coffee': ((240, 240, 240), (120, 70, 30), (150, 90, 40)),
            'fries': ((255, 60, 60), (255, 220, 80), (255, 220, 80)),
        }[self.bonus_food['type']]
        # Blink during the last 2 seconds
        if self.bonus_food['timer'] < 2.0 and int(self.bonus_food['timer'] * 6) % 2 == 0:
            return
        self.display.set_pixel(x, y - 2, colors[0])
        self.display.set_pixel(x, y - 1, colors[1])
        self.display.set_pixel(x, y, colors[2])

    def draw_enemy(self, enemy):
        """Draw an enemy."""
        if enemy.get('dead'):
            return

        x, y = int(enemy['x']), int(enemy['y'])

        # Riding enemies draw solid (no blink) — frozen on ingredient
        # Stunned enemies blink
        if not enemy.get('riding') and enemy['stunned'] > 0:
            if int(enemy['stunned'] * 8) % 2 == 0:
                return

        if enemy['type'] == 'hotdog':
            self.display.set_pixel(x, y - 2, self.HOTDOG_COLOR)
            self.display.set_pixel(x, y - 1, self.HOTDOG_COLOR)
            self.display.set_pixel(x, y, self.HOTDOG_COLOR)
            self.display.set_pixel(x - 1, y - 1, (200, 150, 100))
            self.display.set_pixel(x + 1, y - 1, (200, 150, 100))
            self.display.set_pixel(x - 1, y - 2, Colors.WHITE)
            self.display.set_pixel(x + 1, y - 2, Colors.WHITE)
        elif enemy['type'] == 'egg':
            self.display.set_pixel(x, y - 2, self.EGG_COLOR)
            self.display.set_pixel(x - 1, y - 1, self.EGG_COLOR)
            self.display.set_pixel(x, y - 1, self.EGG_YOLK)
            self.display.set_pixel(x + 1, y - 1, self.EGG_COLOR)
            self.display.set_pixel(x, y, self.EGG_COLOR)
            self.display.set_pixel(x - 1, y - 2, Colors.BLACK)
            self.display.set_pixel(x + 1, y - 2, Colors.BLACK)
        elif enemy['type'] == 'pickle':
            self.display.set_pixel(x, y - 3, self.PICKLE_COLOR)
            self.display.set_pixel(x, y - 2, self.PICKLE_COLOR)
            self.display.set_pixel(x, y - 1, self.PICKLE_COLOR)
            self.display.set_pixel(x, y, self.PICKLE_COLOR)
            self.display.set_pixel(x - 1, y - 2, (60, 140, 60))
            self.display.set_pixel(x + 1, y - 1, (60, 140, 60))
            self.display.set_pixel(x - 1, y - 3, Colors.WHITE)
            self.display.set_pixel(x + 1, y - 3, Colors.WHITE)

    def draw_chef(self):
        """Draw Peter Pepper the chef."""
        x, y = int(self.chef_x), int(self.chef_y)

        # Hat
        self.display.set_pixel(x - 1, y - 4, self.CHEF_HAT)
        self.display.set_pixel(x, y - 4, self.CHEF_HAT)
        self.display.set_pixel(x + 1, y - 4, self.CHEF_HAT)
        self.display.set_pixel(x, y - 5, self.CHEF_HAT)

        # Head
        self.display.set_pixel(x, y - 3, self.CHEF_SKIN)

        # Body
        self.display.set_pixel(x - 1, y - 2, self.CHEF_BODY)
        self.display.set_pixel(x, y - 2, self.CHEF_BODY)
        self.display.set_pixel(x + 1, y - 2, self.CHEF_BODY)
        self.display.set_pixel(x, y - 1, self.CHEF_BODY)

        # Legs - animated
        if self.walk_frame == 0:
            self.display.set_pixel(x - 1, y, self.CHEF_BODY)
            self.display.set_pixel(x + 1, y, self.CHEF_BODY)
        else:
            self.display.set_pixel(x, y, self.CHEF_BODY)

    def draw_hud(self):
        """Draw HUD — single compact line above floor 0."""
        # Score (left)
        self.display.draw_text_small(2, 1, f"{self.score}", Colors.WHITE)
        # Level + pepper (center-right)
        self.display.draw_text_small(26, 1, f"L{self.level}", Colors.CYAN)
        self.display.draw_text_small(40, 1, f"P{self.peppers}", self.PEPPER_COLOR)
        # Lives (chef icons, far right)
        for i in range(self.lives - 1):
            lx = 55 + i * 5
            self.display.set_pixel(lx, 2, self.CHEF_HAT)
            self.display.set_pixel(lx, 3, self.CHEF_BODY)

    def game_over_stat(self):
        return f"LEVEL:{self.level}"

    def draw_game_over(self, selection: int = 0):
        """Draw game over screen."""
        self.display.clear(Colors.BLACK)
        self.display.draw_text_small(4, 16, "GAME OVER", Colors.RED)
        self.display.draw_text_small(8, 28, f"SCORE:{self.score}", Colors.WHITE)
        self.display.draw_text_small(12, 38, f"LEVEL:{self.level}", Colors.CYAN)

        if selection == 0:
            self.display.draw_text_small(2, 50, ">RETRY", Colors.YELLOW)
            self.display.draw_text_small(34, 50, " MENU", Colors.GRAY)
        else:
            self.display.draw_text_small(2, 50, " RETRY", Colors.GRAY)
            self.display.draw_text_small(34, 50, ">MENU", Colors.YELLOW)
