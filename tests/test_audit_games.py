"""Rule and data checks for the games and their self-playing demos."""
import json
import os
import random
import re

import pytest

from arcade import GameState
from _harness import ROOT, get_sim_display

DT = 1.0 / 30.0


# ── Go ───────────────────────────────────────────────────────────────

def _go(rows):
    from games.go import Go
    game = Go(get_sim_display())
    game.board = [[".BW".index(ch) for ch in row] for row in rows]
    return game


def test_go_counts_whole_regions():
    game = _go(["........."] * 3 + ["BBBBBBBBB"] + ["........."] + ["WWWWWWWWW"] + ["........."] * 3)
    game.end_game()
    # 27 points each; the row between the walls touches both colors
    assert (game.black_score, game.white_score) == (27, 27 + 6.5)


def test_go_neutral_and_empty_boards_score_nothing():
    # (2, 0) touches only black, but its region also reaches the white stone
    game = _go(["BB......W"] + ["........."] * 8)
    game.end_game()
    assert (game.black_score, game.white_score) == (0, 6.5)
    game = _go(["........."] * 9)
    game.end_game()
    assert (game.black_score, game.white_score) == (0, 6.5)


# ── Chess ────────────────────────────────────────────────────────────

def _chess(pieces):
    from games.chess import Chess, Piece
    game = Chess(get_sim_display())
    game.board = [[None] * 8 for _ in range(8)]
    for sq, (color, kind) in pieces.items():
        x, y = "abcdefgh".index(sq[0]), 8 - int(sq[1])
        game.board[y][x] = Piece(kind, color)
    return game


KINGSIDE = {"e1": "wK", "h1": "wR", "e8": "bK"}
G1 = (6, 7)


@pytest.mark.parametrize("pawn, allowed", [
    ("h2", False),   # attacks g1, where the king lands
    ("g2", False),   # attacks f1, which the king crosses
    ("f2", False),   # attacks e1: castling out of check
    ("h3", True),    # attacks only g2
    ("b2", True),
])
def test_chess_castling_respects_pawn_attacks(pawn, allowed):
    game = _chess({**KINGSIDE, pawn: "bP"})
    assert (G1 in game.get_legal_moves(4, 7)) == allowed


def test_chess_pawn_in_front_is_not_an_attack():
    # A pawn on g2 could step to g1 but does not attack it
    game = _chess({**KINGSIDE, "g2": "bP"})
    assert not game.is_square_attacked(6, 7, 'b')
    assert game.is_square_attacked(5, 7, 'b') and game.is_square_attacked(7, 7, 'b')


def test_chess_pawn_check_still_detected():
    game = _chess({"e4": "wK", "e8": "bK", "d5": "bP"})
    assert game.is_square_attacked(4, 4, 'b')
    assert not _chess({"e4": "wK", "e8": "bK", "e5": "bP"}).is_square_attacked(4, 4, 'b')
    # and the other color's pawns attack up the board
    game = _chess({"e5": "bK", "e1": "wK", "d4": "wP"})
    assert game.is_square_attacked(4, 3, 'w')


# ── Bowling ──────────────────────────────────────────────────────────

def _tenth(rolls):
    """Roll the 10th frame; return the game and the pins standing before each ball."""
    from games.bowling import Bowling
    game = Bowling(get_sim_display())
    game.current_frame = 9
    game.ball_in_frame = 0
    game._reset_pins()
    before = []
    for n in rolls:
        before.append(game._standing_count())
        for pin in [p for p in game.pins if not p.knocked][:n]:
            pin.knocked = True
        game._record_roll(n)
    return game, before


@pytest.mark.parametrize("rolls, standing, strike, spare", [
    ((10, 3, 7), [10, 10, 7], False, True),
    ((10, 3, 4), [10, 10, 7], False, False),
    ((10, 0, 10), [10, 10, 10], False, True),
    ((10, 10, 10), [10, 10, 10], True, False),
    ((4, 6, 10), [10, 6, 10], True, False),
])
def test_bowling_tenth_frame_pins(rolls, standing, strike, spare):
    game, before = _tenth(rolls)
    assert before == standing
    assert (game.last_was_strike, game.last_was_spare) == (strike, spare)
    assert game._pending_advance


def test_bowling_no_spare_called_after_strike_then_open_ball():
    game, _ = _tenth((10, 3))
    assert not game.last_was_spare and not game._pending_advance


# ── Checkers ─────────────────────────────────────────────────────────

def _checkers(is_king):
    from games.checkers import PLAYER_1, PLAYER_2, Checkers, Piece
    game = Checkers(get_sim_display())
    game.board = [[None] * 8 for _ in range(8)]
    game.board[2][1] = Piece(PLAYER_1, is_king)
    game.board[1][2] = Piece(PLAYER_2)
    game.board[1][4] = Piece(PLAYER_2)
    game.make_move(1, 2, 3, 0)
    return game


def test_checkers_turn_ends_on_crowning():
    from games.checkers import PLAYER_2
    game = _checkers(is_king=False)
    assert game.board[0][3].is_king
    assert game.multi_jump_pos is None and game.current_player == PLAYER_2


def test_checkers_king_keeps_jumping_from_the_far_row():
    from games.checkers import PLAYER_1
    game = _checkers(is_king=True)
    assert game.multi_jump_pos == (3, 0) and game.current_player == PLAYER_1


# ── Lights Out demo ──────────────────────────────────────────────────

def _lights():
    from visuals.lightsoutdemo import LightsOutDemo
    return LightsOutDemo(get_sim_display())


def test_lights_out_demo_solves_every_bottom_row():
    demo = _lights()
    solvable = [b for b in demo.TOP_ROW_LOOKUP if b]
    assert len(solvable) == 7   # 8 reachable bottom rows, one of them empty
    for bottom in solvable:
        demo.game.grid = [[False] * 5 for _ in range(4)] + [[bool(bottom >> c & 1) for c in range(5)]]
        demo._compute_solution()
        for col, row in demo.solution_moves:
            demo.game.toggle(col, row, animate=False)
        assert demo.game.check_win(), f"bottom row {bottom:05b} not solved"


def test_lights_out_demo_solves_random_boards():
    random.seed(5)
    demo = _lights()
    for level in range(1, 200):
        demo.game.level = level
        demo.game.generate_puzzle()
        demo._compute_solution()
        for col, row in demo.solution_moves:
            demo.game.toggle(col, row, animate=False)
        assert demo.game.check_win()


def test_lights_out_demo_moves_on_and_leaves_best_level_alone(monkeypatch):
    from games.lightsout import LightsOut
    monkeypatch.setattr(LightsOut, "best_level", 0)
    random.seed(1)
    demo = _lights()
    for _ in range(int(60 / DT)):
        demo.update(DT)
    assert demo.game.level > 2
    assert LightsOut.best_level == 0


# ── Smaller rules ────────────────────────────────────────────────────

def test_monster_maze_rex_starts_closer_on_later_levels():
    from games.monstermaze import MonsterMaze, manhattan
    random.seed(2)
    game = MonsterMaze(get_sim_display())
    nearest = {}
    for level in (1, 4, 10):
        game.level = level
        dists = []
        for _ in range(300):
            game._init_level()
            assert not game.walls[game.rex_y][game.rex_x]
            dists.append(manhattan(game.rex_x, game.rex_y, game.px, game.py))
        nearest[level] = min(dists)
    assert nearest[1] >= 6
    assert 3 <= nearest[4] < 6 and 3 <= nearest[10] < 6


def test_tap_it_window_matches_guide():
    from games.bopit import BopIt
    game = BopIt(get_sim_display())
    game.start_game()
    for _ in range(100):
        game.success()
    floor = float(re.search(r"shrinks to ([\d.]+) seconds", BopIt.GUIDE["how"]).group(1))
    assert game.time_limit == pytest.approx(floor)


def test_space_cruise_clock_matches_guide():
    from games.spacecruise import SpaceCruise
    game = SpaceCruise(get_sim_display())
    seconds = int(re.search(r"(\d+)-second clock", SpaceCruise.GUIDE["desc"]).group(1))
    assert game.time_limit == game.time_remaining == seconds


def test_mastermind_peg_colors_match_guide():
    from arcade import Colors
    from games.mastermind import Mastermind
    game = Mastermind(get_sim_display())
    game.secret = [0, 1, 2, 3]
    game.current_guess = [0, 2, 5, 5]    # one exact, one misplaced
    game.submit_guess()
    assert game.guesses[0][1] == (1, 1)
    assert game.EXACT_PEG == Colors.WHITE and game.COLOR_PEG == Colors.GRAY
    how = Mastermind.GUIDE["how"]
    assert "white peg for every correct color in the correct position" in how
    assert "gray peg for every correct color in the wrong spot" in how


def test_pacman_blue_time_table():
    # Same whole seconds as the level tables of floooh/pacman.c and masonicGIT/pacman
    from games.pacman import PacMan
    game = PacMan(get_sim_display())
    seconds = []
    for game.level in range(1, 21):
        seconds.append(game._get_frightened_duration())
    assert seconds == [6, 5, 4, 3, 2, 5, 2, 2, 1, 5, 2, 1, 1, 3, 1, 1, 0, 1, 0, 0]


@pytest.mark.parametrize("maze", range(4))
def test_ms_pacman_fruit_points(maze):
    from games.mspacman import MsPacMan
    game = MsPacMan(get_sim_display())
    game._load_maze(maze)
    spawned = []
    for eaten in range(game.dots_total + 1):
        game.dots_eaten = eaten
        game._check_fruit_spawn()
        if game.fruit["active"]:
            spawned.append(eaten / game.dots_total * game.ARCADE_DOTS[maze])
            game.fruit["active"] = False
    assert spawned == pytest.approx([64, 176], abs=2)


def test_night_driver_demo_stays_on_the_road():
    from visuals.nightdriverdemo import NightDriverDemo
    crashes = 0
    for seed in range(6):
        random.seed(seed)
        demo = NightDriverDemo(get_sim_display())
        demo.game.course = seed % 3
        while demo.game.state == GameState.PLAYING:
            was_crashed = demo.game.crashed
            demo.update(DT)
            crashes += demo.game.crashed and not was_crashed
    assert crashes <= 1


def test_galaga_demo_shoots():
    from visuals.galagademo import GalagaDemo
    random.seed(3)
    demo = GalagaDemo(get_sim_display())
    best = 0
    for _ in range(int(40 / DT)):
        demo.update(DT)
        best = max(best, demo.game.score)
    assert best > 0


def _board_demo(module, cls, seconds):
    """Run a board-game demo and collect the distinct positions it reaches."""
    random.seed(3)
    demo = getattr(__import__(f"visuals.{module}", fromlist=[cls]), cls)(get_sim_display())
    positions = set()
    for _ in range(int(seconds / DT)):
        demo.update(DT)
        positions.add(repr([[p and sorted(vars(p).items()) for p in row] for row in demo.game.board]))
    return positions


@pytest.mark.parametrize("module, cls", [("chessdemo", "ChessDemo"), ("checkersdemo", "CheckersDemo")])
def test_board_demos_keep_moving(module, cls):
    assert len(_board_demo(module, cls, 40)) > 8


def test_bowling_demo_finishes_games():
    from visuals.bowlingdemo import BowlingDemo
    random.seed(3)
    demo = BowlingDemo(get_sim_display())
    for _ in range(int(600 / DT)):
        demo.update(DT)
        if demo.game.state == GameState.GAME_OVER:
            break
    assert demo.game.state == GameState.GAME_OVER
    assert all(sum(r) <= 10 for r in demo.game.rolls[0][:9])


# ── Timeline ─────────────────────────────────────────────────────────

def test_timeline_rows_date_a_sourced_or_credited_thing():
    """A row that names something other than its item must say where its date is from."""
    rows = json.load(open(os.path.join(ROOT, "tools", "history.json"), encoding="utf-8"))
    by_item = {r["item"]: r for r in rows if r.get("item")}
    for item in ("games/bowling.py::Bowling", "games/mancala.py::Mancala", "games/go.py::Go",
                 "games/pinball.py::Pinball", "games/snake.py::Snake", "games/sandgame.py::SandGame",
                 "visuals/microscope.py::Microscope", "visuals/dvd.py::DVD"):
        assert "http" in by_item[item].get("date_source", ""), item
    assert not any(r["date"].endswith("000 BC") or r["date"] == "~3200 BC" for r in rows)
