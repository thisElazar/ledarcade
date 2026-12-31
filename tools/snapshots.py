#!/usr/bin/env python3
"""
Run every visual and game, take pictures as they go, and flag what looks wrong.

    python tools/snapshots.py                        # everything -> snapshots/index.html
    python tools/snapshots.py --only WEAVING,KNOTS   # just these
    python tools/snapshots.py --category automata
    python tools/snapshots.py --against v1.3         # also run v1.3 and mark what changed

Each visual is stepped at the cabinet's 30 updates a second, from a fixed random
seed, and photographed at 0.5, 5, 20 and 50 simulated seconds. Games are left
untouched for 5 seconds. Pictures go to one sheet per category, the measurements
to report.json, and both into index.html.

Flags are prompts to look, not verdicts:
    ERROR    it crashed
    BLACK    nothing ever lit up
    DIM      its brightest pixel never reached 90 of 255
    DYING    it ended with under 2% of the screen lit, and far less than it had
    STILL    nothing moved in the last ten seconds (fine for a card you page through)
    SLOW     it hit the time limit, so later pictures are missing
    CHANGED  it differs from the version named by --against
    VARIES   it differs from itself run to run, so a change can't be told
    NEW      that version did not have it

Pictures are the raw frame, before the panel's own gamma and brightness, so
"too dim" still has to be judged on a cabinet. Paintings, titles and utility
screens are skipped unless asked for by name or category.

Nothing here touches your settings or high scores.
"""
import argparse
import html
import json
import os
import random
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT = 1 / 30
MARKS = (15, 150, 600, 1500)     # frames: 0.5, 5, 20 and 50 seconds
GAME_MARKS = (15, 150)
DRAW_EVERY = 5                   # draw this often between pictures; updates never skip
WATCH = 300                      # frames of the ending watched for movement
LIT = 24                         # a pixel counts as lit above this
SKIP = {"art", "titles", "utility", "visual_mix", "game_mix"}
FAILS = ("ERROR", "BLACK")


def judge(rec):
    """Flags for one item's measurements. Pure, so the tests can pin it."""
    if rec.get("error"):
        return ["ERROR"]
    lit, peak, flags = rec["lit"], rec["peak"], []
    if not peak or max(peak) <= LIT:
        flags.append("BLACK")
    elif max(peak) < 90:
        flags.append("DIM")
    elif len(lit) > 1 and lit[-1] < 0.02 and lit[-1] < max(lit) / 4:
        flags.append("DYING")
    if rec.get("ending_frames", 2) <= 1 and "BLACK" not in flags and rec["kind"] == "visual":
        flags.append("STILL")
    if rec.get("slow"):
        flags.append("SLOW")
    return flags


def _frame(display):
    return bytes(c for y in range(64) for x in range(64)
                 for c in display.get_pixel(x, y))


class _Clock:
    """Stand-ins that make a run repeatable: simulated time, and random.seed()
    with no argument (which several items call) drawing on a fixed sequence
    instead of the operating system."""

    def __enter__(self):
        self.real = random.seed, time.time, time.localtime
        self.now, self.reseeds = 1.8e9, 0
        seed, _, localtime = self.real

        def fixed_seed(a=None, *rest):
            if a is None:
                self.reseeds += 1
                a = 1000 + self.reseeds
            seed(a, *rest)

        random.seed = fixed_seed
        time.time = lambda: self.now
        time.localtime = lambda t=None: localtime(self.now if t is None else t)
        return self

    def __exit__(self, *_):
        random.seed, time.time, time.localtime = self.real


def capture(cls, display, kind, limit, make_input):
    with _Clock() as clock:
        return _capture(cls, display, kind, limit, make_input, clock)


def _capture(cls, display, kind, limit, make_input, clock):
    """Run one item. Returns (measurements, [frame bytes])."""
    marks = MARKS if kind == "visual" else GAME_MARKS
    random.seed(1)
    try:
        import numpy
        numpy.random.seed(1)
    except ImportError:
        pass
    rec = {"class": cls.__name__, "name": getattr(cls, "name", cls.__name__),
           "category": getattr(cls, "category", ""), "kind": kind}
    shots, ending = [], set()
    try:
        obj = cls(display)
        start = time.process_time()
        for i in range(1, marks[-1] + 1):
            clock.now += DT
            obj.update(DT) if kind == "visual" else obj.update(make_input(), DT)
            if i in marks or i % DRAW_EVERY == 0:
                obj.draw()
                if i in marks:
                    shots.append(_frame(display))
                if i > marks[-1] - WATCH:
                    ending.add(hash(_frame(display)))
            if time.process_time() - start > limit and i < marks[-1]:
                rec["slow"] = True
                break
    except Exception as e:                       # a crash is a finding, not our crash
        rec["error"] = f"{type(e).__name__}: {e}"[:200]
    rec["lit"] = [round(sum(max(f[j:j + 3]) > LIT for j in range(0, len(f), 3)) / 4096, 4)
                  for f in shots]
    rec["peak"] = [max(f) for f in shots]
    if ending and not rec.get("slow"):
        rec["ending_frames"] = len(ending)
    return rec, shots


def _items(only, category):
    from visuals import ALL_VISUALS
    from games import ALL_GAMES
    found = [(c, "visual") for c in ALL_VISUALS]
    found += [(c, "game") for c in ALL_GAMES if not hasattr(c, "games")]
    if only:
        want = {n.strip().upper() for n in only.split(",")}
        return [(c, k) for c, k in found
                if c.name.upper() in want or c.__name__.upper() in want]
    if category:
        return [(c, k) for c, k in found if c.category == category]
    return [(c, k) for c, k in found if c.category not in SKIP]


def worker(a):
    """Capture every nth item of the checkout at a.root into a.out."""
    os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
    sys.dont_write_bytecode = True
    sys.path.insert(0, a.root)
    os.chdir(a.root)
    random.seed(1)                  # some modules lay out stars as they load
    import settings
    import highscores
    private = tempfile.mkdtemp(prefix="snap-settings-")
    settings.SETTINGS_FILE = os.path.join(private, "settings.json")
    highscores._manager = highscores.HighScoreManager(os.path.join(private, "scores.json"))
    from arcade import Display, InputState
    display = Display()
    k, n = map(int, a.worker.split("/"))
    records = []
    for cls, kind in _items(a.only, a.category)[k::n]:
        display.clear()
        rec, shots = capture(cls, display, kind, a.limit, InputState)
        for i, f in enumerate(shots):
            with open(os.path.join(a.out, f"{kind}-{rec['class']}-{i}.rgb"), "wb") as fh:
                fh.write(f)
        records.append(rec)
    with open(os.path.join(a.out, f"part{k}.json"), "w") as fh:
        json.dump(records, fh)


def run(root, out, a):
    os.makedirs(out, exist_ok=True)
    cmd = [sys.executable, os.path.abspath(__file__), "--root", root, "--out", out,
           "--limit", str(a.limit)]
    if a.only:
        cmd += ["--only", a.only]
    if a.category:
        cmd += ["--category", a.category]
    # Sets iterate in a different order each run unless the hash seed is fixed.
    env = dict(os.environ, PYTHONHASHSEED="0")
    procs = [subprocess.Popen(cmd + ["--worker", f"{k}/{a.jobs}"], stdout=subprocess.DEVNULL, env=env)
             for k in range(a.jobs)]
    if any([p.wait() for p in procs]):
        sys.exit("a worker stopped early; its error is above")
    records = []
    for k in range(a.jobs):
        with open(os.path.join(out, f"part{k}.json")) as fh:
            records += json.load(fh)
    return sorted(records, key=lambda r: (r["kind"], r["category"], r["name"]))


def _shots(folder, rec):
    found = []
    for i in range(len(rec["lit"])):
        with open(os.path.join(folder, f"{rec['kind']}-{rec['class']}-{i}.rgb"), "rb") as fh:
            found.append(fh.read())
    return found


def difference(new, old):
    """Largest share of pixels that differ at any moment both runs photographed."""
    worst = 0.0
    for a, b in zip(new, old):
        worst = max(worst, sum(a[j:j + 3] != b[j:j + 3] for j in range(0, len(a), 3)) / 4096)
    return worst


def sheet(records, raw, path, zoom=2):
    """One PNG: a labelled strip of pictures per item, two items across."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.font.init()
    font = pygame.font.Font(None, 16)
    side, gap = 64 * zoom, 4
    width, height = 4 * (side + gap) + 12, side + 24
    page = pygame.Surface((2 * width + 12, -(-len(records) // 2) * height + 12))
    page.fill((24, 24, 28))
    for i, rec in enumerate(records):
        x, y = 12 + i % 2 * width, 10 + i // 2 * height
        text = rec["name"] + ("   " + " ".join(rec["flags"]) if rec["flags"] else "")
        page.blit(font.render(text, True, (255, 180, 80) if rec["flags"] else (225, 225, 225)), (x, y))
        for j, f in enumerate(_shots(raw, rec)):
            tile = pygame.image.frombuffer(f, (64, 64), "RGB")
            page.blit(pygame.transform.scale(tile, (side, side)), (x + j * (side + gap), y + 16))
    pygame.image.save(page, path)


def write_page(records, sheets, path, against):
    flagged = [r for r in records if r["flags"]]
    rows = "".join(
        f"<tr><td>{html.escape(r['name'])}<td>{html.escape(r['category'])}"
        f"<td>{' '.join(r['flags'])}<td>{html.escape(r.get('error', ''))}"
        for r in flagged)
    pics = "".join(f"<h2>{html.escape(t)}</h2><img src='{html.escape(p)}' alt='{html.escape(t)}'>"
                   for t, p in sheets)
    note = f" compared with {html.escape(against)}" if against else ""
    with open(path, "w") as fh:
        fh.write(
            "<!DOCTYPE html><meta charset='utf-8'><title>LED Arcade snapshots</title>"
            "<style>body{background:#18181c;color:#ddd;font:15px system-ui;margin:2em}"
            "td{padding:.2em 1em .2em 0}img{max-width:100%;image-rendering:pixelated}</style>"
            f"<h1>Snapshots</h1><p>{len(records)} items{note}, {len(flagged)} flagged. "
            "Visuals at 0.5, 5, 20 and 50 seconds; games at 0.5 and 5.</p>"
            f"<table>{rows}</table>{pics}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", help="names, separated by commas")
    p.add_argument("--category", help="one category key, such as automata")
    p.add_argument("--against", metavar="REF", help="tag, branch or commit to compare with")
    p.add_argument("--out", default=os.path.join(REPO, "snapshots"))
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    p.add_argument("--limit", type=float, default=8, help="processor seconds allowed per item")
    p.add_argument("--root", default=REPO, help=argparse.SUPPRESS)
    p.add_argument("--worker", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.worker:
        return worker(a)

    os.makedirs(a.out, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="snapshots-") as tmp:
        raw = os.path.join(tmp, "new")
        records = run(a.root, raw, a)
        if not records:
            sys.exit("nothing matched; names are as shown on the menu")
        for r in records:
            r["flags"] = judge(r)
        if a.against:
            root, old_raw = os.path.join(tmp, "ref"), os.path.join(tmp, "old")
            os.makedirs(root)
            archive = subprocess.run(["git", "-C", REPO, "archive", a.against],
                                     capture_output=True)
            if archive.returncode:
                sys.exit(archive.stderr.decode().strip())
            subprocess.run(["tar", "-x", "-C", root], input=archive.stdout, check=True)
            old = {(r["kind"], r["class"]): r for r in run(root, old_raw, a)}
            for r in records:
                before = old.get((r["kind"], r["class"]))
                if before is None:
                    r["flags"].append("NEW")
                    continue
                r["difference"] = round(difference(_shots(raw, r), _shots(old_raw, before)), 4)
                if r["difference"] or r.get("error") != before.get("error"):
                    r["flags"].append("CHANGED")
            # A few pick moves against the wall clock or load in the background.
            # Run the changed ones twice: if one differs from itself, say so.
            changed = [r for r in records if "CHANGED" in r["flags"]]
            if changed:
                again = os.path.join(tmp, "again")
                a.only = ",".join(sorted({r["class"] for r in changed}))
                run(a.root, again, a)
                for r in changed:
                    if difference(_shots(raw, r), _shots(again, r)):
                        r["flags"][r["flags"].index("CHANGED")] = "VARIES"
        sheets, groups = [], {}
        for r in records:
            groups.setdefault((r["kind"], r["category"]), []).append(r)
        for (kind, cat), rs in groups.items():
            name = f"{kind}-{cat or 'none'}.png"
            sheet(rs, raw, os.path.join(a.out, name))
            sheets.append((f"{cat} ({kind}s)", name))
    with open(os.path.join(a.out, "report.json"), "w") as fh:
        json.dump(records, fh, indent=1)
    write_page(records, sheets, os.path.join(a.out, "index.html"), a.against)

    by = {}
    for r in records:
        for f in r["flags"]:
            by.setdefault(f, []).append(r["name"])
    print(f"{len(records)} items -> {os.path.join(a.out, 'index.html')}")
    for f, names in sorted(by.items()):
        print(f"  {f:8}{len(names):4}  {', '.join(names)}")
    sys.exit(1 if any(f in by for f in FAILS) else 0)


if __name__ == "__main__":
    main()
