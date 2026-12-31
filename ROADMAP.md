# Roadmap

What is still open, checked against the code in December 2026. Finished work
moves to [CHANGELOG.md](CHANGELOG.md); older plans and research are in
[docs/archive](docs/archive/README.md).

## Order of work

1. **Reliable and consistent.** The picture run (`tools/snapshots.py`), checks
   on controls, game balance, flashing and overlapping visuals, and every lab
   mapped so a saved setting always gives a living picture.
2. **Make your own.** A games folder beside `visuals/local/`, a template of each
   kind, a guide, a checker to run on a laptop, and installing from a USB stick.
   Visuals dropped into `visuals/local/` load today; games do not.
3. **Better games.** The table below.
4. **Reasons to come back.** Daily challenge, marathon and a livelier idle screen.

New visuals and games fit in anywhere, built from the same templates owners get.

## Ways to play

- **Marathon:** several games in a row with a combined score and stars.
- **Daily challenge:** the same game and target for everyone each day.
- **Gauntlet, speedrun, duel:** one life across games; targets against the clock; best of 3 or 5.
- **Idle screen:** mix in game demos and leaderboards, and let the owner choose a playlist.
- **Pause**, and an Easy / Normal / Hard setting.
- **Sound effects.** Needs a USB audio adapter.

## Games

| Game | Still missing |
|---|---|
| PIPE MAZE | Levels: the counter never moves past 1 and the flow speed is fixed |
| SPACE CRUISE | Any rise in difficulty |
| JAZZBALL | Faster atoms at higher levels; only their number grows |
| FROGGY | A shorter timer at higher levels |
| PAK-MAN | Bonus fruit |
| BOMBMAN | Kicking bombs |

## Checks we do not have yet

- **Speed on the Pi.** Measured on a desktop, FROZEN LAKE is the slowest visual and EARTH takes seconds to open. Nobody has timed them on a Pi Zero 2 W.
- **Long runs.** `tools/snapshots.py` follows each visual for 50 simulated seconds and flags crashes, black screens and pictures that die or stop. Nothing runs for an hour yet.
- **Legibility.** Nothing flags text that overlaps, is cut off or is too dim. PANTRY's USE label overlaps today.
- **Does it do what its description says?** LOOM did not, and no test noticed.

## Ideas for visuals

- **Automata:** Larger than Life (Bosco's rule), Margolus blocks, Langton's loops, SmoothLife, forest fire, Schelling, termites, Vicsek flocking.
- **Demo effects:** glenz vectors, shadebobs, slit-scan cube, dot tunnel, wormhole, domain warping.
- **Math:** Lyapunov, Newton and Burning Ship fractals, gingerbread man map, logistic map, Pascal's triangle mod N, superformula, harmonograph, Klein bottle.
- **Life and earth science:** epidemic, genetic drift, inheritance squares, tides, phase diagram.
- **Culture and language:** map projections, anatomy of a letter, Morse and Braille.
- **Cooking and music:** cheese, eggs, a wok; chord progressions, time signatures.
- **Household:** hourglass, sundial, abacus, tangram, origami, dominoes, kaleidoscope, pendulum wave, a chain-reaction machine.

A visual that states facts needs an entry in `tools/sources_ledger.json`; a
test enforces it.

## Facts still unsettled

The open questions are marked in [SOURCES.md](SOURCES.md): the year of Kim
Hong-do's *Blacksmith Shop*, the cha-cha güiro strokes and the author of the
STARWARS rule. Atom positions for jade, malachite and porcelain in LATTICES
still need a crystal database.
