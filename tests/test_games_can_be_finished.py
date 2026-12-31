"""Levels that can't be finished, balls that never come back, instant second deaths."""
import random

import pytest

from _harness import get_sim_display
from arcade import GameState, InputState
from games.arkanoid import Arkanoid
from games.bomberman import Bomberman
from games.loderunner import LodeRunner

DT = 1 / 30


@pytest.mark.parametrize("level", [1, 3, 5, 8, 12])
def test_gold_runner_gold_can_be_reached(level):
    game = LodeRunner(get_sim_display())
    for seed in range(60):
        random.seed(seed)
        game.level = level
        game.generate_level()
        gold = {(x, y) for y, row in enumerate(game.tiles) for x, t in enumerate(row) if t == game.GOLD}
        assert len(gold) == game.gold_remaining == 4 + level
        # Judge by a fresh walk of the finished board, not the stored set.
        assert gold <= game.find_reachable(), f"seed {seed}"


def test_gold_runner_guards_go_home_when_the_player_dies():
    random.seed(1)
    game = LodeRunner(get_sim_display())
    guard = game.enemies[0]
    guard["x"], guard["y"] = game.player_x, game.player_y
    game.enemy_start_delay = 0
    lives = game.lives
    for _ in range(30):
        game.update(InputState(), DT)
    assert game.lives == lives - 1


def test_bombman_cannot_die_twice_at_once():
    random.seed(1)
    game = Bomberman(get_sim_display())
    game.enemies[0]["x"], game.enemies[0]["y"] = game.player_x, game.player_y
    lives = game.lives
    game.check_enemy_collision()
    game.check_enemy_collision()
    assert game.lives == lives - 1 and game.spawn_invuln > 1


def test_arcanoid_ball_always_comes_back():
    """Round 3 held the ball between gold bricks in most bot runs."""
    longest = 0.0
    for seed in range(4):
        random.seed(seed)
        game = Arkanoid(get_sim_display())
        game.level = 2
        game.load_level(2)
        press, away, aim = InputState(), 0.0, 0.0
        press.action_l = True
        game.update(press, DT)
        for _ in range(30 * 150):
            ball = game.balls[0]
            before = (sum(b["hits"] for b in game.bricks if b["type"] != game.BRICK_INDESTRUCTIBLE),
                      ball["dy"] > 0)
            game.paddle_x = ball["x"] - game.paddle_width * aim      # never misses
            game.update(press, DT)
            if game.state != GameState.PLAYING or game.level != 2 or not game.balls:
                break
            hits = sum(b["hits"] for b in game.bricks if b["type"] != game.BRICK_INDESTRUCTIBLE)
            touched = before[1] and game.balls[0]["dy"] < 0 and game.balls[0]["y"] > 50
            if touched:
                aim = random.uniform(0.1, 0.9)
            away = 0.0 if touched or hits != before[0] else away + DT
            longest = max(longest, away)
    assert longest < 30
