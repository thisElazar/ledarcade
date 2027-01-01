#!/usr/bin/env python3
"""
Check a game or visual you made before it goes on a cabinet.

    python tools/check_mod.py games/local/my_game.py

Runs it without a window on the cabinet's own drawing code, with idle hands and
with a player mashing the controls, and reports what would go wrong: crashes, a
blank or frozen picture, slowness, large flashes, a name already in use, a run
that never ends. Also saves a sheet of pictures. Problems must be fixed; notes
are advice. It can't tell whether the thing is fun.

It runs the file for real, so only check files you trust.
"""
import argparse
import faulthandler
import importlib.util
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests')]
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

DT = 1 / 30
SLOW_MS = 6         # a frame on a laptop; the Pi has 33 ms and is several times slower


class Report:
    def __init__(self):
        self.problems, self.notes = [], []

    def problem(self, text):
        self.problems.append(text)

    def note(self, text):
        self.notes.append(text)


class Player:
    """Random stick and buttons, held for a moment each, like a person in a hurry."""

    def __init__(self, seed, idle=False):
        self.rng, self.idle = random.Random(seed), idle
        self.held, self.left = set(), 0

    def next(self):
        from arcade import InputState
        state, before = InputState(), self.held
        if not self.idle:
            self.left -= 1
            if self.left <= 0:
                self.left = self.rng.randint(3, 15)
                self.held = {self.rng.choice(('up', 'down', 'left', 'right', ''))}
                if self.rng.random() < 0.4:
                    self.held.add(self.rng.choice(('action_l', 'action_r')))
        for name in self.held - {''}:
            button = name.startswith('action')
            setattr(state, name + '_held' if button else name, True)
            if name not in before:
                setattr(state, name if button else name + '_pressed', True)
        return state


def load(path, report):
    """(class, 'game' or 'visual') from a file, or (None, None)."""
    import mods
    from arcade import Game
    from visuals import Visual
    why = mods.parse_problem(path)
    if why:
        report.problem(f"{why} ({path})" if why != "bad file name" else
                       "the file name must be letters, numbers and _ only, like my_game.py")
        return None, None
    module_name = '_check_' + os.path.basename(path)[:-3]
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        report.problem("it fails while loading:\n" + where(path))
        return None, None
    found = [(c, 'game') for c in mods.classes_in(module, Game)]
    found += [(c, 'visual') for c in mods.classes_in(module, Visual)]
    if not found:
        report.problem("no game or visual in it: make a class based on Game or Visual "
                       "with reset, update and draw")
        return None, None
    if len(found) > 1:
        report.note(f"{len(found)} classes in it; checking only {found[0][0].__name__}")
    return found[0]


def where(path):
    """The error, with only the lines that are in the mod itself."""
    kind, error, tb = sys.exc_info()
    lines = [f for f in traceback.extract_tb(tb) if os.path.abspath(f.filename) == os.path.abspath(path)]
    text = ''.join(f"      line {f.lineno}: {f.line}\n" for f in lines)
    return text + f"      {kind.__name__}: {error}"


def check_details(cls, kind, report):
    import catalog
    from arcade import _FONT_3X5
    from games import ALL_GAMES
    from visuals import ALL_VISUALS
    name = cls.name
    if not isinstance(name, str) or not name.strip() or name.startswith('Unnamed'):
        report.problem("give it a name")
        return
    strange = sorted({c for c in name.upper() if c not in _FONT_3X5})
    if strange:
        report.problem(f"the font has no {' '.join(strange)} for the name")
    shipped = {c.name.upper() for c in (ALL_GAMES if kind == 'game' else ALL_VISUALS)
               if '.local.' not in c.__module__}
    if name.upper() in shipped:
        text = f"the name {name} is already in use"
        if kind == 'game':
            report.problem(text + ", and high scores are kept by name")
        else:
            report.note(text)
    table = catalog.GAME_CATEGORY_MAP if kind == 'game' else catalog.VISUAL_CATEGORY_MAP
    if getattr(cls, 'category', None) not in table:
        report.problem(f"category must be one of: {', '.join(table)}")
    if not cls.description:
        report.note("no description")


def play(cls, kind, display, player, seconds, meter=None, every=0):
    """Run it. Returns what was seen; raises whatever the mod raises."""
    from arcade import TERMINAL_STATES, GameState
    random.seed(1)
    item = cls(display)
    item.reset()
    seen = dict(item=item, pictures=[], frames=set(), lit=0, times=[], ends=[], bad=None)
    for n in range(int(seconds * 30)):
        state = player.next()
        start = time.perf_counter()
        if kind == 'game':
            item.update(state, DT)
        else:
            item.handle_input(state)
            item.update(DT)
        item.draw()
        seen['times'].append(time.perf_counter() - start)
        picture = bytes(display._fb)
        seen['frames'].add(hash(picture))
        seen['lit'] = max(seen['lit'], max(picture))
        if meter is not None:
            meter.step(picture)
        if every and n % every == every // 2 and len(seen['pictures']) < 8:
            seen['pictures'].append(picture)
        if kind == 'game':
            if not isinstance(item.state, GameState):
                seen['bad'] = "self.state must be a GameState, such as GameState.PLAYING"
                break
            if item.state in TERMINAL_STATES:
                seen['ends'].append((n / 30, item.score))
                if not isinstance(item.score, int):
                    seen['bad'] = f"self.score must be a whole number, not {item.score!r}"
                    break
                stat = item.game_over_stat()
                if stat is not None and len(stat) > 16:
                    seen['bad'] = f"game_over_stat() is too long for the screen: {stat!r}"
                    break
                item.reset()
                if item.state in TERMINAL_STATES or item.score:
                    seen['bad'] = "reset() must set state to PLAYING and score to 0, for PLAY AGAIN"
                    break
        elif getattr(item, 'wants_exit', False):
            break
    item.close()
    return seen


def save_sheet(pictures, path):
    from PIL import Image
    sheet = Image.new('RGB', (4 * 264 - 8, 2 * 264 - 8), (40, 40, 40))
    for i, picture in enumerate(pictures):
        tile = Image.frombytes('RGB', (64, 64), picture).resize((256, 256), Image.NEAREST)
        sheet.paste(tile, (i % 4 * 264, i // 4 * 264))
    sheet.save(path)


def check(path, seconds=60, sheet=None):
    from _harness import make_hw_display
    from _flashmeter import LIMIT, FlashMeter
    report = Report()
    cls, kind = load(path, report)
    if cls is None:
        return report
    check_details(cls, kind, report)
    display = make_hw_display()
    alone, played = FlashMeter(), FlashMeter()
    try:
        idle = play(cls, kind, display, Player(0, idle=True), seconds / 2, alone)
        busy = play(cls, kind, display, Player(1), seconds, played, every=int(seconds * 30 / 8))
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        report.problem("it crashes:\n" + where(path))
        return report

    for seen in (idle, busy):
        if seen['bad'] and seen['bad'] not in report.problems:
            report.problem(seen['bad'])
    if sheet and busy['pictures']:
        save_sheet(busy['pictures'], sheet)
    if max(idle['lit'], busy['lit']) < 40:
        report.problem("the screen stays black, or too dark to see")
    elif len(busy['frames']) < 3:
        report.note("the picture never changes")
    times = sorted(idle['times'] + busy['times'])
    typical = times[len(times) // 2] * 1000
    if typical > SLOW_MS:
        report.note(f"slow: {typical:.0f} ms a frame here. The cabinet is several times slower "
                    f"and has 33 ms, so draw less or work in bigger blocks")
    if kind == 'game' and not (idle['ends'] or busy['ends'] or idle['bad'] or busy['bad']):
        report.note(f"no run ended in {seconds * 1.5:.0f} seconds. Scores are only kept when state "
                    f"becomes GAME_OVER or WIN")
    warning = ("large flashes, more than three a second. That can trigger seizures: "
               "make them slower, smaller or dimmer")
    if alone.worst() > LIMIT:
        report.problem(warning)
    elif played.worst() > LIMIT:        # may only be this player hammering the buttons
        report.note("when played hard: " + warning)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0].strip())
    parser.add_argument('file')
    parser.add_argument('--seconds', type=int, default=60, help="how much play to try (default 60)")
    args = parser.parse_args()
    if not os.path.isfile(args.file) or not args.file.endswith('.py'):
        sys.exit(f"No Python file at {args.file}")
    sheet = args.file[:-3] + '_check.png'
    # An endless loop in the mod would hang this too: after a while, say where it is.
    faulthandler.dump_traceback_later(60 + args.seconds * 4, exit=True)
    report = check(args.file, args.seconds, sheet)
    faulthandler.cancel_dump_traceback_later()
    print()
    for text in report.problems:
        print(f"PROBLEM  {text}")
    for text in report.notes:
        print(f"note     {text}")
    if os.path.exists(sheet):
        print(f"Pictures: {sheet}")
    print("Not ready yet." if report.problems else "Ready for the cabinet.")
    sys.exit(1 if report.problems else 0)


if __name__ == '__main__':
    main()
