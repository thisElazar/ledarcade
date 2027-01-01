"""Runs that end, scores that count, and games that can be both lost and won."""
import random

import pytest

from _harness import get_sim_display
from arcade import GameState, InputState

DT = 1 / 30
IDLE = InputState()


def press(**held):
    i = InputState()
    for k in held:
        setattr(i, k, True)
    return i


def wait(game, seconds, state=IDLE):
    for _ in range(int(seconds * 30)):
        if game.state != GameState.PLAYING:
            return
        game.update(state, DT)


def test_tap_it_miss_ends_the_run_with_its_score():
    from games.bopit import BopIt
    game = BopIt(get_sim_display())
    game.update(press(action_l=True), DT)
    game.success()
    wait(game, 10)
    assert game.state == GameState.GAME_OVER and game.score == 1


def test_saimon_miss_ends_the_run_with_its_score():
    from games.simon import Simon
    game = Simon(get_sim_display())
    game.start_game()
    game.score = 5
    game._fail('red')
    assert game.state == GameState.PLAYING      # time to see the right answer
    wait(game, 3)
    assert game.state == GameState.GAME_OVER and game.score == 5


def test_laser_mirrors_ends_when_overtime_is_gone():
    from games.lasermirrors import OVERTIME, LaserMirrors
    game = LaserMirrors(get_sim_display())
    game.phase = 'playing'
    wait(game, game.level_par - 1)
    assert game.overtime == OVERTIME
    wait(game, 11)
    assert OVERTIME - 11 < game.overtime < OVERTIME - 9
    left = game.overtime
    game._load_level(1)
    assert game.overtime == left        # one pool for the whole run
    wait(game, game.level_par + OVERTIME)
    assert game.state == GameState.GAME_OVER
    game.reset()
    assert game.overtime == OVERTIME


def test_lite_out_run_is_ten_puzzles():
    from games.lightsout import LightsOut
    game = LightsOut(get_sim_display())
    best = LightsOut.best_level
    for n in range(game.PUZZLES):
        assert game.state == GameState.PLAYING and game.level == n + 1
        game.solved, game.solved_lockout = True, 0.0
        game.update(press(action_l=True), DT)
    LightsOut.best_level = best
    assert game.state == GameState.WIN


def test_bloons_clearing_every_level_is_a_win():
    from games.bloons import LEVELS, Bloons
    game = Bloons(get_sim_display())
    game.level, game.phase_timer = len(LEVELS) - 1, 0
    game._update_level_win(IDLE, DT)
    assert game.state == GameState.WIN


def test_trashblaster_keeps_getting_harder():
    from games.trashblaster import TrashBlaster
    game = TrashBlaster(get_sim_display())
    seen = []
    for _ in range(6):
        wait(game, 9)
        seen.append((game.spawn_interval, -game.pace))
    assert seen == sorted(seen, reverse=True) and seen[-1][0] < 0.75


def test_nite_driver_harder_courses_pay_more():
    from games.nightdriver import NightDriver
    scores = []
    for course in range(3):
        game = NightDriver(get_sim_display())
        game.course, game.started, game.distance = course, True, 4000.0
        game.update(IDLE, DT)
        assert not game.extend_awarded
        scores.append(game.score)
    assert scores[0] < scores[1] < scores[2]


def test_agario_nobody_starts_near_the_player():
    from games.agario import Agario
    for seed in range(40):
        random.seed(seed)
        game = Agario(get_sim_display())
        p = game.player
        assert min(game._wrap_dist(c.x, c.y, p.x, p.y) for c in game.ai_cells) >= game.CLEAR_START


def test_monster_maze_has_more_than_one_way_round():
    from games.monstermaze import LOOPS, MAZE_SIZE, MonsterMaze, generate_maze, shortest_route
    for seed in range(20):
        random.seed(seed)
        walls = generate_maze()
        cells = {(x, y) for y in range(MAZE_SIZE) for x in range(MAZE_SIZE) if not walls[y][x]}
        links = sum((x + 1, y) in cells for x, y in cells) + sum((x, y + 1) in cells for x, y in cells)
        assert links - len(cells) + 1 == LOOPS      # independent loops
        game = MonsterMaze(get_sim_display())
        way = shortest_route(game.walls, (game.px, game.py), (game.exit_x, game.exit_y))
        assert way[-1] == (game.exit_x, game.exit_y)
        assert (game.rex_x, game.rex_y) not in way


def ski(boosts):
    from games.skifree import SkiFree
    random.seed(3)
    game = SkiFree(get_sim_display())
    while game.state == GameState.PLAYING and game.yetis_escaped < 3:
        game.obstacles, game.entities = [], []
        i = InputState()
        if game.yeti_active and not game.yeti_tired and boosts:
            i.action_l_held = game.distance + game.player_y - game.yeti_y < 15
        game.update(i, DT)
    return game


def test_ski_run_yeti_catches_the_slow_and_tires_of_the_quick():
    assert ski(False).yetis_escaped == 0
    assert ski(True).yetis_escaped == 3


def test_ski_run_style_counts():
    from games.skifree import SkiFree
    game = SkiFree(get_sim_display())
    game.style = 35
    game.update(IDLE, DT)
    assert game.score == int(game.distance_meters) + 35


def defend(place):
    """Play BLOONS TD, asking place(game) for a tower twice a second."""
    from games.bloonstd import TOWER_DEFS, BloonsTD
    game, n = BloonsTD(get_sim_display()), 0
    while game.state == GameState.PLAYING:
        n += 1
        game.update(IDLE, DT)
        if n % 15 == 0:
            spot = place(game)
            if spot:
                x, y, kind = spot
                game.money -= TOWER_DEFS[kind]['cost']
                game.towers.append(dict(gx=x, gy=y, type=kind, upgraded=False, cooldown=0.0))
    return game


def test_bloons_td_careless_building_loses():
    from games.bloonstd import TOWER_DEFS
    random.seed(5)

    def anywhere(game):
        x, y, kind = random.randrange(31), random.randrange(31), random.randrange(4)
        if game.money >= TOWER_DEFS[kind]['cost'] and game._can_place(x, y):
            return x, y, kind
    for _ in range(4):
        assert defend(anywhere).state == GameState.GAME_OVER


def test_bloons_td_can_be_won():
    from games.bloonstd import (CELL_SIZE, LIFE_SCORE, PATH_TOTAL, TOWER_DART, TOWER_DEFS,
                                TOWER_TACK, pos_on_path)
    path = [pos_on_path(d) for d in range(0, int(PATH_TOTAL), 2)]

    def covered(x, y, kind):
        reach = TOWER_DEFS[kind]['up_range']
        cx, cy = x * CELL_SIZE + 1, y * CELL_SIZE + 1
        return sum((px - cx) ** 2 + (py - cy) ** 2 <= reach ** 2 for px, py in path)

    spots = {k: sorted(((x, y) for x in range(31) for y in range(31)),
                       key=lambda c: (covered(*c, k), *c), reverse=True)
             for k in (TOWER_DART, TOWER_TACK)}
    turn = [0]

    def sensible(game):
        """Darts and tacks in turn, upgrading every third time."""
        plain = [t for t in game.towers if not t['upgraded']]
        if turn[0] % 3 == 0 and plain and len(game.towers) > 2:
            cost = TOWER_DEFS[plain[0]['type']]['upgrade_cost']
            if game.money >= cost:
                game.money -= cost
                plain[0]['upgraded'] = True
                turn[0] += 1
            return None
        kind = (TOWER_DART, TOWER_TACK)[turn[0] % 2]
        if game.money < TOWER_DEFS[kind]['cost']:
            return None
        turn[0] += 1
        spot = next((c for c in spots[kind] if game._can_place(*c)), None)
        return spot and (*spot, kind)
    game = defend(sensible)
    assert game.state == GameState.WIN
    assert game.lives > 0 and game.score > game.lives * LIFE_SCORE


@pytest.mark.parametrize("demo", ["lightsoutdemo:LightsOutDemo", "bloonstddemo:BloonsTDDemo"])
def test_demos_start_over_when_the_game_ends(demo):
    import importlib
    module, name = demo.split(':')
    v = getattr(importlib.import_module(f"visuals.{module}"), name)(get_sim_display())
    v.game.state = GameState.WIN
    for _ in range(150):
        v.update(DT)
    assert v.game.state == GameState.PLAYING
