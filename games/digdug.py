"""
Dig Dug - Underground Arcade Classic
====================================
Dig tunnels and pump enemies until they pop!

Controls:
  Arrow Keys - Move/Dig
  Space      - Pump (hold to inflate enemies)
"""

import random
from arcade import Game, GameState, InputState, Display, Colors, GRID_SIZE


class DigDug(Game):
    name = "DIG DIG"
    description = "Pump 'em up!"
    category = "arcade"
    GUIDE = {
        'desc': 'Dig tunnels underground and inflate enemies with your pump until they pop — each pump lands one stage, and they slowly deflate, so keep at it. Deeper kills score more; the green fire-breathers pay double, quadruple if pumped side-on. Walk under a rock to prime it, then lure enemies below: two under one rock pays 2500, and dropping two rocks reveals a bonus vegetable. The last enemy flees to the surface.',
        'how': 'You start with 3 lives, and the run ends once they are gone. Clearing all enemies on a level sends you deeper, where the green fire-breathers attack more often and their flames reach farther, and each new level packs in more enemies and more rocks to work with.',
    }

    # Colors
    DIRT_COLOR = (139, 90, 43)
    DIRT_DARK = (100, 65, 30)
    TUNNEL_COLOR = (50, 30, 15)
    PLAYER_COLOR = Colors.WHITE
    POOKA_COLOR = (255, 100, 100)  # Red round enemy
    FYGAR_COLOR = (100, 255, 100)  # Green dragon enemy
    ROCK_COLOR = (120, 120, 120)

    def __init__(self, display: Display):
        super().__init__(display)
        self.reset()

    def reset(self):
        self.state = GameState.PLAYING
        self.score = 0
        self.lives = 3
        self.level = 1

        # Player state
        self.player_x = 32
        self.player_y = 8
        self.player_dir = (0, 1)  # Facing direction
        self.pump_active = False
        self.pump_length = 0
        self.pump_timer = 0
        self.pump_phase = 'extend'  # 'extend' or 'retract'
        self.pump_extend_timer = 0  # Time spent in extend phase
        self.pump_hit_this_cycle = False  # One inflate per extend/retract cycle

        # Tunnel map (True = dug out)
        self.tunnels = [[False] * GRID_SIZE for _ in range(GRID_SIZE)]

        # Create starting tunnel at surface
        for x in range(GRID_SIZE):
            for y in range(8):
                self.tunnels[y][x] = True

        # Create initial player tunnel (3px wide to match player)
        for y in range(8, 16):
            for tx in range(-1, 2):
                px = self.player_x + tx
                if 0 <= px < GRID_SIZE:
                    self.tunnels[y][px] = True

        # Enemies
        self.enemies = []
        self.spawn_enemies()

        # Rocks
        self.rocks = []
        self.spawn_rocks()
        self.rocks_dropped = 0

        # Bonus vegetable (appears after the 2nd rock drops)
        self.vegetable = None

        # Invincibility
        self.invincible = 0

        self.move_timer = 0
        self.move_delay = 0.15

    def spawn_enemies(self):
        """Spawn enemies for current level."""
        self.enemies = []
        num_enemies = 3 + self.level

        for i in range(num_enemies):
            # Place in lower portion of screen
            while True:
                ex = random.randint(5, 58)
                ey = random.randint(25, 55)
                # Don't spawn in tunnels or too close to player
                if not self.tunnels[ey][ex]:
                    dist = abs(ex - self.player_x) + abs(ey - self.player_y)
                    if dist > 20:
                        break

            enemy_type = 'pooka' if random.random() < 0.7 else 'fygar'
            # Stagger ghost mode trigger per enemy using spawn index
            ghost_interval = max(3.0, 6.0 - self.level * 0.3)
            ghost_offset = i * (ghost_interval / max(1, num_enemies))
            self.enemies.append({
                'x': ex,
                'y': ey,
                'type': enemy_type,
                'dir': random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)]),
                'inflate': 0,  # 0-4, pops at 4
                'deflate_timer': 0,  # Deflates one stage per ~0.8s
                'move_timer': 0,
                'ghost_mode': False,
                'ghost_timer': ghost_offset,  # Stagger by spawn index
                'ghost_interval': ghost_interval,  # Fixed interval for this enemy
                'fire_timer': 0,  # Fygar fire breath cooldown
                'fire_active': False,  # Is fire currently being breathed
                'fire_duration': 0,  # How long fire has been active
            })

            # Create small chamber around enemy
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    nx, ny = ex + dx, ey + dy
                    if 0 <= nx < GRID_SIZE and 8 <= ny < GRID_SIZE:
                        self.tunnels[ny][nx] = True

    def spawn_rocks(self):
        """Spawn rocks in the level."""
        self.rocks = []
        num_rocks = 2 + self.level // 2

        for _ in range(num_rocks):
            while True:
                rx = random.randint(10, 53)
                ry = random.randint(15, 45)
                if not self.tunnels[ry][rx]:
                    break

            self.rocks.append({
                'x': rx,
                'y': ry,
                'falling': False,
                'fall_timer': 0,
                'primed': False,  # Player must pass beneath before it can fall
                'crushed': 0,     # Enemies crushed by this rock
            })

    def update(self, input_state: InputState, dt: float):
        if self.state != GameState.PLAYING:
            return

        self.move_timer += dt
        if self.invincible > 0:
            self.invincible -= dt

        # Player movement
        dx, dy = 0, 0
        if input_state.left:
            dx = -1
        elif input_state.right:
            dx = 1
        elif input_state.up:
            dy = -1
        elif input_state.down:
            dy = 1

        if (dx != 0 or dy != 0) and self.move_timer >= self.move_delay:
            self.move_timer = 0
            self.player_dir = (dx, dy)

            new_x = self.player_x + dx
            new_y = self.player_y + dy

            if 0 <= new_x < GRID_SIZE and 8 <= new_y < GRID_SIZE:
                # Dig tunnel matching player size (3x3 cross)
                for tx, ty in [(0,0),(-1,0),(1,0),(0,-1),(0,1)]:
                    px, py = new_x + tx, new_y + ty
                    if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                        self.tunnels[py][px] = True
                self.player_x = new_x
                self.player_y = new_y

        # Pump action with extend/retract cycle
        if (input_state.action_l_held or input_state.action_r_held):
            if not self.pump_active:
                self.pump_active = True
                self.pump_length = 0
                self.pump_timer = 0
                self.pump_phase = 'extend'
                self.pump_extend_timer = 0
                self.pump_hit_this_cycle = False

            self.pump_timer += dt
            self.pump_extend_timer += dt

            if self.pump_phase == 'extend':
                if self.pump_timer >= 0.05:
                    self.pump_timer = 0
                    self.pump_length = min(self.pump_length + 1, 8)

                # Auto-retract after max length or 0.8s
                if self.pump_length >= 8 or self.pump_extend_timer >= 0.8:
                    self.pump_phase = 'retract'
                    self.pump_timer = 0

            elif self.pump_phase == 'retract':
                if self.pump_timer >= 0.04:
                    self.pump_timer = 0
                    self.pump_length -= 1
                    if self.pump_length <= 0:
                        self.pump_length = 0
                        # Reset for next pump cycle
                        self.pump_phase = 'extend'
                        self.pump_extend_timer = 0
                        self.pump_hit_this_cycle = False

            # One inflate per cycle: the tip must connect during extend,
            # then the hose fully retracts before the next increment
            if self.pump_phase == 'extend' and self.pump_length > 0 \
                    and not self.pump_hit_this_cycle:
                pump_x = self.player_x + self.player_dir[0] * self.pump_length
                pump_y = self.player_y + self.player_dir[1] * self.pump_length

                for enemy in self.enemies:
                    if abs(enemy['x'] - pump_x) <= 2 and abs(enemy['y'] - pump_y) <= 2:
                        enemy['inflate'] += 1
                        enemy['deflate_timer'] = 0
                        self.pump_hit_this_cycle = True
                        # Hose lets go and reels back in
                        self.pump_phase = 'retract'
                        self.pump_timer = 0
                        if enemy['inflate'] >= 4:
                            self.enemies.remove(enemy)
                            self.score += self.pop_score(enemy)
                        break
        else:
            self.pump_active = False
            self.pump_length = 0
            self.pump_phase = 'extend'
            self.pump_extend_timer = 0
            self.pump_hit_this_cycle = False

        # Update enemies
        self.update_enemies(dt)

        # Update rocks
        self.update_rocks(dt)

        # Update bonus vegetable (walk over it to collect)
        if self.vegetable:
            self.vegetable['timer'] -= dt
            if self.vegetable['timer'] <= 0:
                self.vegetable = None
            elif abs(self.player_x - self.vegetable['x']) <= 2 and \
                    abs(self.player_y - self.vegetable['y']) <= 2:
                self.score += self.vegetable['value']
                self.vegetable = None

        # Check player-enemy collision
        if self.invincible <= 0:
            for enemy in self.enemies:
                if abs(enemy['x'] - self.player_x) <= 2 and abs(enemy['y'] - self.player_y) <= 2:
                    if enemy['inflate'] == 0:  # Can't hurt player while inflated
                        self.player_hit()
                        break

        # Check level complete
        if len(self.enemies) == 0:
            self.next_level()

    def pop_score(self, enemy: dict) -> int:
        """Depth-scaled pop score, like the original.

        Layer = depth quartile (matches the dirt stripe bands). Pooka pays
        200/300/400/500 by depth; Fygar double; doubled again when pumped
        horizontally (dragon side-on is the dangerous approach).
        """
        layer = min(3, max(0, (enemy['y'] - 8) // 12))
        pts = 200 + layer * 100
        if enemy['type'] == 'fygar':
            pts *= 2
            if self.player_dir[1] == 0:  # Pumped horizontally
                pts *= 2
        return pts

    def get_enemy_speed(self, ghost_mode: bool) -> float:
        """Calculate enemy speed based on level. Lower value = faster movement."""
        # Base speeds - enemies get faster each level
        # Level 1: 0.15 normal, 0.20 ghost
        # Each level reduces delay by ~8%, making enemies faster
        speed_multiplier = max(0.4, 1.0 - (self.level - 1) * 0.08)

        if ghost_mode:
            # Ghosts are faster, and scale with level too
            return 0.28 * speed_multiplier
        else:
            return 0.22 * speed_multiplier

    def update_enemies(self, dt: float):
        """Update enemy movement and behavior."""
        # Last enemy flees: it ghosts toward the top-left surface and leaves
        if len(self.enemies) == 1 and not self.enemies[0].get('fleeing'):
            self.enemies[0]['fleeing'] = True
            self.enemies[0]['ghost_mode'] = True

        for enemy in self.enemies[:]:
            if enemy['inflate'] > 0:
                # Deflate one stage per ~1.0s when not being pumped — slower
                # than a full max-range pump cycle, so pumping always gains
                enemy['deflate_timer'] += dt
                if enemy['deflate_timer'] >= 1.0:
                    enemy['deflate_timer'] = 0
                    enemy['inflate'] -= 1
                continue  # Inflated enemies don't move

            enemy['move_timer'] += dt

            # Ghost mode - fixed timer per enemy (staggered by spawn index)
            enemy['ghost_timer'] += dt
            ghost_interval = enemy.get('ghost_interval', 5.0)
            if not enemy['ghost_mode']:
                if enemy['ghost_timer'] >= ghost_interval:
                    enemy['ghost_mode'] = True
                    enemy['ghost_timer'] = 0
            else:
                if enemy['ghost_timer'] > 3.0 and not enemy.get('fleeing'):
                    # Only exit ghost mode if currently in a tunnel,
                    # otherwise stay ghost until we reach one
                    ex, ey = enemy['x'], enemy['y']
                    if 0 <= ex < GRID_SIZE and 0 <= ey < GRID_SIZE and self.tunnels[ey][ex]:
                        enemy['ghost_mode'] = False
                        enemy['ghost_timer'] = 0

            # Fygar fire breath logic (a fleeing Fygar just runs)
            if enemy['type'] == 'fygar' and not enemy.get('fleeing'):
                self.update_fygar_fire(enemy, dt)

            move_speed = self.get_enemy_speed(enemy['ghost_mode'])

            if enemy['move_timer'] >= move_speed:
                enemy['move_timer'] = 0

                if enemy['ghost_mode']:
                    # Move toward player through dirt (a fleeing enemy heads
                    # for the top-left surface instead)
                    if enemy.get('fleeing'):
                        tx, ty = 0, 8
                    else:
                        tx, ty = self.player_x, self.player_y
                    dx = 1 if tx > enemy['x'] else -1 if tx < enemy['x'] else 0
                    dy = 1 if ty > enemy['y'] else -1 if ty < enemy['y'] else 0

                    if random.random() < 0.5:
                        dx = 0
                    else:
                        dy = 0

                    new_x = enemy['x'] + dx
                    new_y = enemy['y'] + dy
                else:
                    # Normal movement - follow tunnels
                    dx, dy = enemy['dir']
                    new_x = enemy['x'] + dx
                    new_y = enemy['y'] + dy

                    # Check if can move in current direction
                    can_move = False
                    if 0 <= new_x < GRID_SIZE and 8 <= new_y < GRID_SIZE:
                        if self.tunnels[new_y][new_x]:
                            can_move = True

                    if not can_move:
                        # Try to turn - prefer directions toward player (75%)
                        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
                        if random.random() < 0.75:
                            # Sort by distance to player (closest first)
                            directions.sort(key=lambda d: (
                                abs((enemy['x'] + d[0]) - self.player_x) +
                                abs((enemy['y'] + d[1]) - self.player_y)
                            ))
                        else:
                            random.shuffle(directions)
                        for d in directions:
                            tx = enemy['x'] + d[0]
                            ty = enemy['y'] + d[1]
                            if 0 <= tx < GRID_SIZE and 8 <= ty < GRID_SIZE:
                                if self.tunnels[ty][tx]:
                                    enemy['dir'] = d
                                    new_x = tx
                                    new_y = ty
                                    can_move = True
                                    break

                    if not can_move:
                        continue

                # Actually move
                if 0 <= new_x < GRID_SIZE and 8 <= new_y < GRID_SIZE:
                    enemy['x'] = new_x
                    enemy['y'] = new_y

                # Fleeing enemy walks off the top-left edge — no score
                if enemy.get('fleeing') and enemy['x'] <= 0 and enemy['y'] <= 9:
                    self.enemies.remove(enemy)

    def update_fygar_fire(self, enemy: dict, dt: float):
        """Update Fygar's horizontal fire breath attack."""
        if enemy['fire_active']:
            # Fire is currently being breathed
            enemy['fire_duration'] += dt
            if enemy['fire_duration'] >= 0.5:  # Fire lasts 0.5 seconds
                enemy['fire_active'] = False
                enemy['fire_duration'] = 0
                enemy['fire_timer'] = 0
            else:
                # Check if fire hits player (horizontal fire breath)
                fire_dir = enemy['dir'][0]  # Only horizontal component
                if fire_dir == 0:
                    # If moving vertically, fire in a random horizontal direction
                    fire_dir = random.choice([-1, 1])

                # Fire extends up to 8 pixels horizontally (capped at 16 for playability)
                fire_length = min(16, 8 + self.level)  # Fire gets longer, capped at 16
                for i in range(1, fire_length + 1):
                    fire_x = enemy['x'] + fire_dir * i
                    fire_y = enemy['y']

                    if not (0 <= fire_x < GRID_SIZE):
                        break

                    # Fire only travels through tunnels
                    if not self.tunnels[fire_y][fire_x]:
                        break

                    # Check if fire hits player
                    if self.invincible <= 0:
                        if abs(fire_x - self.player_x) <= 1 and abs(fire_y - self.player_y) <= 1:
                            self.player_hit()
                            break
        else:
            # Fire cooldown
            enemy['fire_timer'] += dt
            # Fire more frequently at higher levels
            fire_cooldown = max(1.5, 3.0 - self.level * 0.15)
            if enemy['fire_timer'] >= fire_cooldown:
                # Check if player is in horizontal line of sight
                if abs(enemy['y'] - self.player_y) <= 2:
                    # Player is roughly at same height
                    dist_to_player = abs(enemy['x'] - self.player_x)
                    if dist_to_player <= 15 and dist_to_player > 2:
                        # Close enough to fire, but not too close
                        enemy['fire_active'] = True
                        enemy['fire_duration'] = 0
                        # Face toward player for fire
                        if self.player_x > enemy['x']:
                            enemy['dir'] = (1, 0)
                        else:
                            enemy['dir'] = (-1, 0)

    def update_rocks(self, dt: float):
        """Update falling rocks."""
        for rock in self.rocks[:]:
            # Check if rock should start falling
            if not rock['falling']:
                # Player passing beneath primes the rock (the lure setup)
                if not rock['primed'] and abs(self.player_x - rock['x']) <= 2 \
                        and self.player_y > rock['y']:
                    rock['primed'] = True

                # Falls only once primed and undermined
                if rock['primed'] and rock['y'] + 3 < GRID_SIZE \
                        and self.tunnels[rock['y'] + 3][rock['x']]:
                    rock['fall_timer'] += dt
                    if rock['fall_timer'] > 0.5:
                        rock['falling'] = True
                        rock['fall_timer'] = 0
                else:
                    rock['fall_timer'] = 0
            else:
                # Falling
                rock['fall_timer'] += dt
                if rock['fall_timer'] >= 0.05:
                    rock['fall_timer'] = 0
                    rock['y'] += 1

                    # Dig tunnel as rock falls
                    for dx in range(-1, 2):
                        if 0 <= rock['x'] + dx < GRID_SIZE and rock['y'] < GRID_SIZE:
                            self.tunnels[rock['y']][rock['x'] + dx] = True

                    # Check if hit enemy — multi-crush escalates
                    # (1000 for one, 2500 total for two under one rock)
                    for enemy in self.enemies[:]:
                        if abs(enemy['x'] - rock['x']) <= 2 and abs(enemy['y'] - rock['y']) <= 2:
                            self.enemies.remove(enemy)
                            rock['crushed'] += 1
                            self.score += 1000 if rock['crushed'] == 1 else 1500

                    # Check if hit player
                    if abs(self.player_x - rock['x']) <= 2 and abs(self.player_y - rock['y']) <= 2:
                        if self.invincible <= 0:
                            self.player_hit()

                    # Check if hit ground
                    if rock['y'] >= GRID_SIZE - 2 or (
                        rock['y'] + 1 < GRID_SIZE and not self.tunnels[rock['y'] + 1][rock['x']]
                    ):
                        self.rocks.remove(rock)
                        self.rocks_dropped += 1
                        # Second rock down: a bonus vegetable appears
                        if self.rocks_dropped == 2 and self.vegetable is None:
                            self.vegetable = {
                                'x': 32,
                                'y': 32,
                                'timer': 8.0,
                                'value': 300 + self.level * 300,
                            }

    def player_hit(self):
        """Handle player death."""
        self.lives -= 1
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
        else:
            self.invincible = 2.0
            self.player_x = 32
            self.player_y = 12

    def next_level(self):
        """Advance to next level."""
        self.level += 1
        self.player_x = 32
        self.player_y = 8

        # Reset tunnels
        self.tunnels = [[False] * GRID_SIZE for _ in range(GRID_SIZE)]
        for x in range(GRID_SIZE):
            for y in range(8):
                self.tunnels[y][x] = True
        for y in range(8, 16):
            for tx in range(-1, 2):
                px = self.player_x + tx
                if 0 <= px < GRID_SIZE:
                    self.tunnels[y][px] = True

        self.spawn_enemies()
        self.spawn_rocks()
        self.rocks_dropped = 0
        self.vegetable = None

    def game_over_stat(self):
        return f"LEVEL:{self.level}"

    def draw(self):
        self.display.clear(self.DIRT_COLOR)

        # Draw sky
        for y in range(8):
            self.display.draw_line(0, y, 63, y, Colors.BLUE)

        # Draw tunnels (darker where dug)
        for y in range(8, GRID_SIZE):
            for x in range(GRID_SIZE):
                if self.tunnels[y][x]:
                    self.display.set_pixel(x, y, self.TUNNEL_COLOR)

        # Draw depth layers (stripes)
        for y in range(8, GRID_SIZE, 12):
            for x in range(GRID_SIZE):
                if not self.tunnels[y][x]:
                    self.display.set_pixel(x, y, self.DIRT_DARK)

        # Draw rocks
        for rock in self.rocks:
            self.draw_rock(rock['x'], rock['y'])

        # Draw bonus vegetable
        if self.vegetable:
            self.draw_vegetable(self.vegetable['x'], self.vegetable['y'])

        # Draw enemies
        for enemy in self.enemies:
            self.draw_enemy(enemy)

        # Draw Fygar fire breath
        for enemy in self.enemies:
            if enemy['type'] == 'fygar' and enemy.get('fire_active', False):
                self.draw_fygar_fire(enemy)

        # Draw pump
        if self.pump_active and self.pump_length > 0:
            self.draw_pump()

        # Draw player
        if self.invincible <= 0 or int(self.invincible * 10) % 2 == 0:
            self.draw_player()

        # HUD
        self.display.draw_text_small(1, 1, f"{self.score}", Colors.WHITE)
        for i in range(self.lives - 1):
            self.display.set_pixel(58 - i * 4, 2, Colors.WHITE)

    def draw_player(self):
        """Draw the player."""
        x, y = self.player_x, self.player_y

        # Body
        self.display.set_pixel(x, y, self.PLAYER_COLOR)
        self.display.set_pixel(x - 1, y, self.PLAYER_COLOR)
        self.display.set_pixel(x + 1, y, self.PLAYER_COLOR)
        self.display.set_pixel(x, y - 1, self.PLAYER_COLOR)
        self.display.set_pixel(x, y + 1, Colors.BLUE)  # Legs

        # Direction indicator
        dx, dy = self.player_dir
        self.display.set_pixel(x + dx * 2, y + dy * 2, Colors.RED)

    def draw_enemy(self, enemy: dict):
        """Draw an enemy."""
        x, y = enemy['x'], enemy['y']
        color = self.POOKA_COLOR if enemy['type'] == 'pooka' else self.FYGAR_COLOR

        # Inflate makes them bigger
        size = 1 + enemy['inflate']

        for dy in range(-size, size + 1):
            for dx in range(-size, size + 1):
                if abs(dx) + abs(dy) <= size:
                    px, py = x + dx, y + dy
                    if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                        self.display.set_pixel(px, py, color)

        # Eyes
        if enemy['inflate'] < 3:
            self.display.set_pixel(x - 1, y - 1, Colors.WHITE)
            self.display.set_pixel(x + 1, y - 1, Colors.WHITE)

        # Ghost mode indicator
        if enemy['ghost_mode']:
            self.display.set_pixel(x, y - size - 1, Colors.CYAN)

    def draw_rock(self, x: int, y: int):
        """Draw a rock."""
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) <= 2:
                    px, py = x + dx, y + dy
                    if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                        self.display.set_pixel(px, py, self.ROCK_COLOR)

    def draw_vegetable(self, x: int, y: int):
        """Draw the bonus vegetable (a little turnip)."""
        self.display.set_pixel(x, y - 2, Colors.GREEN)  # Leaves
        self.display.set_pixel(x - 1, y - 1, Colors.GREEN)
        self.display.set_pixel(x + 1, y - 1, Colors.GREEN)
        for dy in range(0, 2):
            for dx in range(-1, 2):
                self.display.set_pixel(x + dx, y + dy, Colors.ORANGE)

    def draw_pump(self):
        """Draw the pump hose."""
        x, y = self.player_x, self.player_y
        dx, dy = self.player_dir

        for i in range(1, self.pump_length + 1):
            px = x + dx * i
            py = y + dy * i
            if 0 <= px < GRID_SIZE and 0 <= py < GRID_SIZE:
                self.display.set_pixel(px, py, Colors.YELLOW)

    def draw_fygar_fire(self, enemy: dict):
        """Draw Fygar's horizontal fire breath."""
        x, y = enemy['x'], enemy['y']
        fire_dir = enemy['dir'][0]  # Horizontal direction

        if fire_dir == 0:
            return  # No horizontal direction, no fire to draw

        fire_length = min(16, 8 + self.level)  # Capped at 16
        for i in range(1, fire_length + 1):
            fire_x = x + fire_dir * i
            fire_y = y

            if not (0 <= fire_x < GRID_SIZE):
                break

            # Fire only travels through tunnels
            if not self.tunnels[fire_y][fire_x]:
                break

            # Draw fire with orange/red gradient
            if i <= 3:
                color = Colors.RED
            elif i <= 6:
                color = Colors.ORANGE
            else:
                color = Colors.YELLOW

            self.display.set_pixel(fire_x, fire_y, color)
            # Make fire thicker (add pixels above and below)
            if fire_y - 1 >= 0:
                self.display.set_pixel(fire_x, fire_y - 1, color)
            if fire_y + 1 < GRID_SIZE:
                self.display.set_pixel(fire_x, fire_y + 1, color)

    def draw_game_over(self):
        self.display.clear(Colors.BLACK)
        self.display.draw_text_small(8, 20, "GAME OVER", Colors.RED)
        self.display.draw_text_small(10, 32, f"SCORE:{self.score}", Colors.WHITE)
        self.display.draw_text_small(4, 50, "BTN:RETRY", Colors.GRAY)
