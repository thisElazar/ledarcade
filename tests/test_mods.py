"""Owners' own games and visuals: loading, surviving bad ones, copying, checking."""
import os
import shutil
import subprocess
import sys
import textwrap

import pytest

import mods
from _harness import ROOT, get_sim_display
from arcade import InputState

GOOD = """
from arcade import Game, GameState
class {cls}(Game):
    name = "{name}"
    category = "arcade"
    def reset(self): self.state, self.score = GameState.PLAYING, 0
    def update(self, i, dt): {body}
    def draw(self): self.display.clear((0, 90, 0))
"""


def game(name="ZZ TEST", cls="Zz", body="pass"):
    return GOOD.format(name=name, cls=cls, body=body)


@pytest.fixture
def copy(tmp_path):
    """A throwaway copy of the code, so real local folders stay untouched."""
    dst = tmp_path / "arcade"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(
        '.git', 'assets', 'data', 'site', 'tests', 'third_party', 'docs', '__pycache__', '*.png'))
    for kind in mods.KINDS:
        for f in (dst / kind / 'local').iterdir():
            if f.name != '__init__.py':
                f.unlink()
    return dst


def start(copy, code="", timeout=60):
    """Import everything the way the cabinet does, then run `code`."""
    script = "import mods; mods.watch_start()\nimport catalog, games, visuals\n" + textwrap.dedent(code)
    return subprocess.run([sys.executable, '-c', script], cwd=copy, capture_output=True,
                          text=True, timeout=timeout)


def test_good_mods_join_and_bad_ones_are_skipped(copy):
    local = copy / 'games' / 'local'
    (local / 'good.py').write_text(game())
    (local / 'typo.py').write_text("def oops(:\n")
    (local / 'quits.py').write_text("import sys\nsys.exit()\n")
    (local / 'empty.py').write_text("x = 1\n")
    (local / 'thief.py').write_text(game(name="SNAKE", cls="Thief"))
    (local / '_helper.py').write_text("raise RuntimeError\n")
    shutil.copy(copy / 'templates' / 'my_visual.py', copy / 'visuals' / 'local')
    r = start(copy, """
        from games.shuffle import AllGames
        catalog.register_games(games.ALL_GAMES)
        print('GOT', [g.name for g in games.ALL_GAMES if '.local.' in g.__module__],
              [v.name for v in visuals.ALL_VISUALS if '.local.' in v.__module__],
              any(g.name == 'ZZ TEST' for g in AllGames.games))
        print('ERR', sorted((k[1], v) for k, v in mods.ERRORS.items()))
    """)
    assert "GOT ['ZZ TEST'] ['MY VISUAL'] True" in r.stdout, r.stderr
    line = next(x for x in r.stdout.splitlines() if x.startswith('ERR'))
    assert line == ("ERR [('empty.py', 'no Game in it'), ('quits.py', 'SystemExit line 2'), "
                    "('thief.py', 'name SNAKE is taken'), ('typo.py', 'SyntaxError line 1')]")
    assert 'def oops' in (copy / 'data' / 'mods.log').read_text()


def test_a_mod_that_hangs_at_start_is_off_next_time(copy):
    hang = copy / 'games' / 'local' / 'hang.py'
    hang.write_text("print('IN', flush=True)\nwhile True: pass\n")
    with pytest.raises(subprocess.TimeoutExpired) as stuck:     # then the plug is pulled
        start(copy, timeout=12)
    assert b'IN' in stuck.value.stdout
    r = start(copy, "print('UP', mods.installed())")
    assert "UP [('games', 'hang.py', False)]" in r.stdout, r.stderr
    assert not (copy / 'data' / 'mod_loading').exists()


@pytest.fixture
def folders(tmp_path, monkeypatch):
    monkeypatch.setattr(mods, 'ROOT', str(tmp_path))
    monkeypatch.setattr(mods, 'LOG', str(tmp_path / 'mods.log'))
    monkeypatch.setattr(mods, 'ERRORS', {})
    for kind in mods.KINDS:
        (tmp_path / kind / 'local').mkdir(parents=True)
        (tmp_path / 'stick' / kind).mkdir(parents=True)
    return tmp_path


def test_copying_from_a_stick(folders):
    stick, local = folders / 'stick', folders / 'games' / 'local'
    (stick / 'games' / 'one.py').write_text(game())
    (stick / 'games' / 'bad.py').write_text("class\n")
    (stick / 'games' / 'bad-name.py').write_text(game())
    (stick / 'games' / '._one.py').write_bytes(b'\0mac')
    (stick / 'games' / 'notes.txt').write_text("hi")
    (stick / 'visuals' / 'two.py').write_text("x = 1\n")
    assert mods.install(str(stick)) == {'copied': 2, 'skipped': 0, 'bad': 2}
    assert mods.install(str(stick)) == {'copied': 0, 'skipped': 2, 'bad': 2}
    assert mods.installed() == [('games', 'one.py', True), ('visuals', 'two.py', True)]
    mods.set_on('games', 'one.py', False)
    (stick / 'games' / 'one.py').write_text(game(name="NEW"))
    assert mods.install(str(stick))['copied'] == 1
    assert 'NEW' in (local / 'one.py').read_text() and 'ZZ TEST' in (local / 'one.py.old').read_text()
    assert sorted(os.listdir(local)) == ['one.py', 'one.py.old']


def tap(menu, button):
    i = InputState()
    setattr(i, button, True)
    if button in ('up', 'down'):
        setattr(i, button + '_pressed', True)
    menu.handle_input(i)
    menu.handle_input(InputState())
    menu.draw()


def test_mods_screen(folders, monkeypatch):
    from visuals import modsmenu
    menu = modsmenu.ModsMenu(get_sim_display())
    (folders / 'stick' / 'games' / 'one.py').write_text(game())
    monkeypatch.setattr(modsmenu, 'on_stick', lambda work: work(str(folders / 'stick')))
    monkeypatch.setattr(modsmenu.threading, 'Thread',
                        lambda target, daemon: type('T', (), {'start': staticmethod(target)}))
    tap(menu, 'action_l')
    tap(menu, 'action_l')               # the answer starts on NO
    assert menu.page == 'list' and not mods.installed()
    for button in ('action_l', 'up', 'action_l', 'action_l'):
        tap(menu, button)
    assert mods.installed() == [('games', 'one.py', True)]
    assert [r[0] for r in menu.rows()] == ['usb', 'restart', 'mod']
    tap(menu, 'up')
    tap(menu, 'action_r')
    assert mods.installed() == [('games', 'one.py', False)]
    tap(menu, 'up')
    restarted = []
    monkeypatch.setattr(modsmenu.os, 'execv', lambda *a: restarted.append(a))
    tap(menu, 'action_l')
    menu.update(1.1)
    assert restarted


def test_a_crash_while_playing_is_noted(folders):
    item = type('M', (), {'__module__': 'games.local.one'})()
    try:
        raise KeyError('x')
    except KeyError:
        mods.note_crash(item)
        mods.note_crash(None)
    assert list(mods.ERRORS) == [('games', 'one.py')]


@pytest.mark.parametrize("template", ["my_game", "my_visual"])
def test_templates_pass_the_checker(template):
    from tools.check_mod import check
    report = check(os.path.join(ROOT, 'templates', template + '.py'), seconds=30)
    assert not report.problems and not report.notes


@pytest.mark.parametrize("source, expected", [
    (game(), None),
    (game(body="self.nope"), "no attribute 'nope'"),
    (game(body="self.display.set_pixel(1, 1, (0.5, 0, 0))"), "line"),
    (game(body="self.state = 'over'"), "must be a GameState"),
    (game(body="self.state, self.score = GameState.GAME_OVER, 1.5"), "whole number"),
    (game(name="SNAKE"), "already in use"),
    (game().replace('(0, 90, 0)', '(0, 0, 0)'), "stays black"),
    (game().replace('"arcade"', '"fun"'), "category must be"),
    (game().replace('self.display.clear((0, 90, 0))',
                    'self.n = getattr(self, "n", 0) + 1; '
                    'self.display.clear((255,) * 3 if self.n % 6 < 3 else (0,) * 3)'), "seizures"),
    ("class X:\n  pass\n", "no game or visual"),
    ("def f(:\n", "SyntaxError line 1"),
    ("import nonsense_module\n", "nonsense_module"),
])
def test_checker_finds(source, expected, tmp_path):
    from tools.check_mod import check
    path = tmp_path / 'my_mod.py'
    path.write_text(source)
    problems = check(str(path), seconds=6).problems
    if expected is None:
        assert not problems
    else:
        assert any(expected in p for p in problems), problems


def test_guide_names_real_things():
    import catalog
    import arcade
    with open(os.path.join(ROOT, 'docs', 'MAKE_YOUR_OWN.md')) as f:
        guide = f.read()
    import re
    for call in re.findall(r'`display\.(\w+)\(', guide):
        assert hasattr(arcade.Display, call)
    section = guide[guide.index('**Categories**'):guide.index('## Making it good')]
    named = set(re.findall(r'`(\w+)`', section))
    assert named <= set(catalog.GAME_CATEGORY_MAP) | set(catalog.VISUAL_CATEGORY_MAP)


def test_shell_survives_a_crashing_mod_and_notes_it(folders, monkeypatch):
    import shell
    namespace = {'__name__': 'games.local.one'}
    exec(game(body="1 / 0"), namespace)
    seen = {'frames': 0}

    class Hands:
        def update(self):
            seen['frames'] += 1
            if seen['frames'] > 40:
                raise KeyboardInterrupt
            i = InputState()
            i.action_l = seen['frames'] % 10 == 5
            return i

        def cleanup(self):
            pass
    monkeypatch.setattr(shell, 'ALL_GAMES', [namespace['Zz']])
    monkeypatch.setattr(shell, 'ALL_VISUALS', [])
    monkeypatch.setattr(shell, '_show_splash', lambda *a: None)
    monkeypatch.setattr(shell.update_checker, 'start', lambda: None)
    monkeypatch.setattr(shell.time, 'sleep', lambda s: None)
    import catalog
    from games import ALL_GAMES
    from visuals import ALL_VISUALS
    try:
        shell.run(get_sim_display(), Hands())
    finally:
        catalog.register_games(ALL_GAMES)
        catalog.register_visuals(ALL_VISUALS)
    assert seen['frames'] > 40
    assert mods.ERRORS['games', 'one.py'].startswith('ZeroDivisionError')
