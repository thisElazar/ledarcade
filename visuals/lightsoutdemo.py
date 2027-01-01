"""
Lights Out Demo - AI Attract Mode
=================================
Lights Out plays itself using the "chase the lights" algorithm.

AI Strategy (Chase the Lights):
- Process each row from top to bottom
- For each lit cell in a row, toggle the cell directly below it
- This "pushes" the lit cells downward
- The bottom row left over determines which top row cells to toggle
- Toggle those and chase again: this solves every solvable puzzle
"""

from . import Visual, Display, Colors, GRID_SIZE
from arcade import GameState, InputState

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from games.lightsout import LightsOut


def _toggle(grid, col, row):
    """Toggle a cell and its neighbors on a 5x5 grid of bools."""
    for c, r in ((col, row), (col - 1, row), (col + 1, row), (col, row - 1), (col, row + 1)):
        if 0 <= c < 5 and 0 <= r < 5:
            grid[r][c] = not grid[r][c]


def _chase(grid):
    """Clear rows 0-3 by toggling below every lit cell. Returns the toggles made."""
    moves = []
    for row in range(4):
        for col in range(5):
            if grid[row][col]:
                _toggle(grid, col, row + 1)
                moves.append((col, row + 1))
    return moves


def _bottom_row(grid):
    """Bottom row as a 5-bit number (bit 0 = col 0)."""
    return sum(1 << col for col in range(5) if grid[4][col])


def _build_top_row_lookup():
    """Bottom row left after a chase -> top row toggles that clear it.

    Toggles add up modulo 2, so the top row toggles that turn an empty board
    into a given bottom row also cancel that bottom row on any other board.
    The 32 top rows reach only 8 bottom rows; a board that chases down to one
    of the other 24 has no solution. The entry with fewest toggles is kept.
    """
    lookup = {}
    for top in sorted(range(32), key=lambda t: bin(t).count('1')):
        grid = [[False] * 5 for _ in range(5)]
        for col in range(5):
            if top & (1 << col):
                _toggle(grid, col, 0)
        _chase(grid)
        lookup.setdefault(_bottom_row(grid), top)
    return lookup


class _DemoGame(LightsOut):
    """The game without the player's best-level message."""

    def draw_win(self):
        self.display.draw_text_small(18, 1, "CLEAR!", Colors.GREEN)


class LightsOutDemo(Visual):
    name = "LITE OUT"
    description = "AI solves puzzle"
    category = "demos"

    TOP_ROW_LOOKUP = _build_top_row_lookup()

    def __init__(self, display: Display):
        super().__init__(display)

    def reset(self):
        self.time = 0.0
        self.game = _DemoGame(self.display)
        self.game.reset()
        self.move_timer = 0.0
        self.move_delay = 0.4  # Time between AI moves
        self.solved_timer = 0.0  # Time spent on the CLEAR! screen
        self.solution_moves = []   # Pre-computed solution moves

    def handle_input(self, input_state):
        # Demo doesn't respond to input (auto-plays)
        return False

    def update(self, dt):
        self.time += dt

        if self.game.state != GameState.PLAYING:
            self.reset()    # all ten done: start over
            return

        # Puzzle cleared: let it show, then press the button for the next level
        if self.game.solved:
            self.solved_timer += dt
            ai_input = InputState()
            if self.solved_timer > 2.0:
                ai_input.action_l = True
                self.solved_timer = 0.0
                self.move_timer = 0.0
                self.solution_moves = []
            self.game.update(ai_input, dt)
            return

        # Wait for toggle flash animation
        if self.game.toggle_flash > 0:
            self.game.update(InputState(), dt)
            return

        # AI movement timing
        self.move_timer += dt
        if self.move_timer < self.move_delay:
            return

        self.move_timer = 0.0

        # Get AI move
        move = self._get_ai_move()

        if move:
            col, row = move
            # Move cursor to target
            self.game.cursor_x = col
            self.game.cursor_y = row

            # Create input to toggle
            ai_input = InputState()
            ai_input.action_l = True
            # BEST belongs to the players: don't let a demo win raise it
            best = LightsOut.best_level
            self.game.update(ai_input, dt)
            LightsOut.best_level = best

    def draw(self):
        self.game.draw()

        # Overlay "DEMO" text (blinking)
        if int(self.time * 2) % 2 == 0:
            self.display.draw_text_small(46, 1, "DEMO", Colors.GRAY)

    def _get_ai_move(self):
        """
        Get the next AI move using chase the lights algorithm.
        Returns (col, row) to toggle, or None if puzzle is solved.
        """
        # If we have pre-computed moves, use them
        if self.solution_moves:
            return self.solution_moves.pop(0)

        # Compute the full solution
        self._compute_solution()

        if self.solution_moves:
            return self.solution_moves.pop(0)

        return None

    def _compute_solution(self):
        """
        Compute the full solution using chase the lights algorithm.
        """
        # Chase a copy down to see which bottom row is left
        test_grid = [row[:] for row in self.game.grid]
        _chase(test_grid)
        top_pattern = self.TOP_ROW_LOOKUP.get(_bottom_row(test_grid), 0)

        # Top row toggles first, then chase again: this time it ends clear
        grid = [row[:] for row in self.game.grid]
        moves = []
        for col in range(5):
            if top_pattern & (1 << col):
                moves.append((col, 0))
                _toggle(grid, col, 0)
        self.solution_moves = moves + _chase(grid)
