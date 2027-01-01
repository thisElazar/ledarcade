"""
Mods - Owners' own games and visuals
====================================
Python files in games/local/ and visuals/local/ join the menu when the arcade
starts. Git ignores both folders, so updates and rollbacks leave them alone.

A mod is ordinary code with full control of the cabinet; nothing here sandboxes
it. What this does is keep a broken one from taking the cabinet down:

  - a file that fails to load is skipped, and the reason kept;
  - a file that hangs or kills the cabinet while loading is switched off on the
    next start (renamed to NAME.py.off);
  - a crash while running is contained by the shell, and noted here.

The MODS screen (visuals/modsmenu.py) shows all this and switches mods on and off.
"""

import ast
import importlib
import inspect
import os
import shutil
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
KINDS = ('games', 'visuals')
LOG = os.path.join(ROOT, 'data', 'mods.log')
LOADING = os.path.join(ROOT, 'data', 'mod_loading')
MAX_BYTES = 1024 * 1024
OFF = '.off'

ERRORS = {}         # (kind, file name) -> short reason, for this run
_watching = False


def folder(kind):
    return os.path.join(ROOT, kind, 'local')


def log(text):
    print(f"[mods] {text}")
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000:
            os.replace(LOG, LOG + '.1')
        with open(LOG, 'a') as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {text}\n")
    except OSError:
        pass


# ── Starting up safely (cabinet only) ─────────────────────────────────

def watch_start():
    """Call before anything imports games or visuals. Each mod's name is written
    down while it loads; if the name is still there now, that mod never finished
    and the cabinet was stuck or dead. Switch it off."""
    global _watching
    _watching = True
    try:
        with open(LOADING) as f:
            kind, name = f.read().strip().split('/')
        os.remove(LOADING)
    except (OSError, ValueError):
        return
    if kind in KINDS and name == os.path.basename(name) and \
            os.path.exists(os.path.join(folder(kind), name)):
        set_on(kind, name, False)
        log(f"{kind}/local/{name} switched off: the last start stopped while loading it")


def _mark(text):
    if not _watching:
        return
    try:
        if text is None:
            os.remove(LOADING)
            return
        os.makedirs(os.path.dirname(LOADING), exist_ok=True)
        with open(LOADING, 'w') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())        # must survive the plug being pulled
        d = os.open(os.path.dirname(LOADING), os.O_RDONLY)
        try:
            os.fsync(d)
        finally:
            os.close(d)
    except OSError:
        pass


# ── Loading ───────────────────────────────────────────────────────────

def classes_in(module, base):
    """The games or visuals a module defines itself."""
    return [c for n, c in inspect.getmembers(module, inspect.isclass)
            if issubclass(c, base) and c.__module__ == module.__name__
            and not n.startswith('_') and not inspect.isabstract(c)]


def load(kind, base, taken=()):
    """Every class from `kind`/local. Names in `taken` are refused: a game's name
    is also the key its high scores are kept under."""
    found, taken = [], {n.upper() for n in taken}
    here = folder(kind)
    for name in sorted(os.listdir(here)) if os.path.isdir(here) else ():
        if not name.endswith('.py') or name.startswith(('_', '.')):
            continue
        _mark(f"{kind}/{name}")
        try:
            classes = classes_in(importlib.import_module(f"{kind}.local.{name[:-3]}"), base)
            if not classes:
                raise ValueError(f"no {base.__name__} in it")
            for c in classes:
                if c.name.upper() in taken:
                    raise ValueError(f"name {c.name} is taken")
            taken.update(c.name.upper() for c in classes if kind == 'games')
            found += classes
        except KeyboardInterrupt:
            raise
        except BaseException as e:      # SystemExit too: it must not stop the cabinet
            ERRORS[kind, name] = reason(e)
            log(f"skipped {kind}/local/{name}\n{traceback.format_exc()}")
        finally:
            _mark(None)
    return found


def reason(error):
    """An exception in a few words, for the panel."""
    if isinstance(error, ValueError) and error.args:
        return str(error.args[0])
    line = getattr(error, 'lineno', None)
    if line is None and error.__traceback__:
        line = traceback.extract_tb(error.__traceback__)[-1].lineno
    return f"{type(error).__name__} line {line}"


def note_crash(item):
    """The shell calls this while handling an exception from `item`."""
    parts = type(item).__module__.split('.')
    if len(parts) == 3 and parts[0] in KINDS and parts[1] == 'local':
        name = parts[2] + '.py'
        ERRORS[parts[0], name] = reason(sys.exc_info()[1])
        log(f"{parts[0]}/local/{name} crashed\n{traceback.format_exc()}")


# ── Managing (the MODS screen) ────────────────────────────────────────

def installed():
    """[(kind, file name without .off, is it on)], sorted."""
    out = []
    for kind in KINDS:
        here = folder(kind)
        for name in os.listdir(here) if os.path.isdir(here) else ():
            on = not name.endswith(OFF)
            name = name if on else name[:-len(OFF)]
            if name.endswith('.py') and not name.startswith(('_', '.')):
                out.append((kind, name, on))
    return sorted(out)


def set_on(kind, name, on):
    path = os.path.join(folder(kind), name)
    os.replace(path + OFF if on else path, path if on else path + OFF)


def parse_problem(path):
    """Why a file can't be a mod, without running it. None if it looks fine."""
    name = os.path.basename(path)
    if not name[:-3].isidentifier():
        return "bad file name"
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return "too big"
        with open(path, 'rb') as f:
            ast.parse(f.read(), name)
    except SyntaxError as e:
        return f"SyntaxError line {e.lineno}"
    except (OSError, ValueError):
        return "can't read"
    return None


def on_stick(stick):
    """[(kind, path)] for the .py files in games/ and visuals/ on a stick."""
    out = []
    for kind in KINDS:
        here = os.path.join(stick, kind)
        for name in sorted(os.listdir(here)) if os.path.isdir(here) else ():
            path = os.path.join(here, name)
            if name.endswith('.py') and not name.startswith(('_', '.')) \
                    and os.path.isfile(path) and not os.path.islink(path):
                out.append((kind, path))
    return out


def install(stick):
    """Copy every mod on a stick in. One that replaces a different file keeps the
    old one as NAME.py.old. Returns counts: copied, skipped (same), bad."""
    counts = {'copied': 0, 'skipped': 0, 'bad': 0}
    for kind, src in on_stick(stick):
        name = os.path.basename(src)
        why = parse_problem(src)
        if why:
            log(f"not copied: {kind}/{name}: {why}")
            counts['bad'] += 1
            continue
        dst = os.path.join(folder(kind), name)
        now = dst if os.path.exists(dst) else dst + OFF
        if os.path.exists(now):
            with open(now, 'rb') as a, open(src, 'rb') as b:
                if a.read() == b.read():
                    counts['skipped'] += 1
                    continue
        # A hidden temp name, then a rename: a pulled stick never leaves half a file
        tmp = os.path.join(folder(kind), '.tmp-' + name)
        shutil.copyfile(src, tmp)
        try:        # the cabinet runs as root; let the owner edit it over SSH
            owner = os.stat(folder(kind))
            os.chown(tmp, owner.st_uid, owner.st_gid)
        except (OSError, AttributeError):
            pass
        if os.path.exists(now):
            os.replace(now, dst + '.old')
        os.replace(tmp, dst)
        counts['copied'] += 1
    return counts
