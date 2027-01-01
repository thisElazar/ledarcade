"""
My Game - Catch the stars
=========================
A small complete game to start from. Copy it to games/local/, rename the file
and the class, and change anything. Guide: docs/MAKE_YOUR_OWN.md.

Controls:
  Left/Right - Move the basket
  Button     - Dash
"""

import random

from arcade import Game, GameState, Colors, GRID_SIZE


class MyGame(Game):
    name = "MY GAME"                    # menu name; high scores are kept under it
    description = "Catch the stars"
    category = "arcade"                 # arcade, retro, modern, toys, bar, 2_player, unique

    BASKET_W = 9
    BASKET_Y = 59

    def __init__(self, display):
        super().__init__(display)
        self.reset()

    def reset(self):
        """Start a new run. Called for every PLAY AGAIN too, so set everything here."""
        self.state = GameState.PLAYING
        self.score = 0
        self.lives = 3
        self.x = 27.0                   # the basket's left edge
        self.stars = []                 # each is [x, y]
        self.next_star = 0.5            # seconds until one falls

    @property
    def level(self):
        return 1 + self.score // 10

    def update(self, input_state, dt):
        """Move everything. Called 30 times a second; dt is the seconds since last time."""
        if self.state != GameState.PLAYING:
            return

        # input_state.left is True while held; input_state.left_pressed for one frame.
        speed = 45
        if input_state.action_l_held or input_state.action_r_held:
            speed = 90
        self.x += input_state.dx * speed * dt
        self.x = max(0, min(GRID_SIZE - self.BASKET_W, self.x))

        self.next_star -= dt
        if self.next_star <= 0:
            self.stars.append([random.randint(2, GRID_SIZE - 3), 8.0])
            self.next_star = max(0.45, 1.5 - 0.1 * self.level)

        fall = 18 + 3 * self.level      # pixels a second
        for star in list(self.stars):
            star[1] += fall * dt
            if star[1] >= self.BASKET_Y:
                self.stars.remove(star)
                if self.x - 1 <= star[0] <= self.x + self.BASKET_W:
                    self.score += 1
                else:
                    self.lives -= 1
                    if self.lives == 0:
                        # The cabinet takes over: game over, initials, leaderboard.
                        # Use GameState.WIN for a game you can beat.
                        self.state = GameState.GAME_OVER
                        return

    def draw(self):
        """Draw the whole screen, from scratch, every frame."""
        d = self.display
        d.clear(Colors.BLACK)
        for x, y in self.stars:
            x, y = int(x), int(y)
            d.draw_line(x - 1, y, x + 1, y, Colors.YELLOW)
            d.draw_line(x, y - 1, x, y + 1, Colors.YELLOW)
        d.draw_rect(int(self.x), self.BASKET_Y, self.BASKET_W, 3, Colors.CYAN)

        d.draw_text_small(1, 1, str(self.score), Colors.WHITE)
        for i in range(self.lives - 1):         # spare lives, not the one in play
            d.draw_rect(60 - i * 5, 2, 3, 3, Colors.RED)

    def game_over_stat(self):
        """One extra line for the game over screen."""
        return f"LEVEL:{self.level}"
