# What's new

Changes to the Wonder Cabinet software, newest first. Your cabinet shows
"update available" in the menu when a new version is out; install it from the
UPDATE menu.

## Unreleased

**New**
- **WEAVING** and JACQUARD are one visual. A chain of punched cards runs above the
  loom, with a hole over every thread that lifts, and the finished cloth fills the
  panel. After the eleven weaves the cards weave four pictures: a heart, a bird, a
  tree and an alien.
- **4-STROKE** and CAMSHAFT are one visual. Two cams above the engine push its valves
  open, and it runs slowly enough to follow.
- **SPIROGRAPH** and PI are one visual. After twelve curves that close comes PI, which
  never does.
- **EARTH** and ATLAS are one visual. Zoom from the whole globe down to roads and
  railroads without a break. Left alone, it flies down to a city now and then.
- **JUNCTIONS** replaces SIGNALS, ROTARY and CLOVERLEAF. The same cars arrive at six
  kinds of crossing, turn red as they wait, and a board at the end compares them.
- **FLUID PLAY** has the colored dye it always promised. It trails the cursor and
  swirls with the fluid, and drops pour in by themselves when nobody is stirring.
- **TWISTER** is a solid column that winds and unwinds, in place of flat stripes. The
  button changes it from square to triangle to round.

- **Make your own games and visuals.** One Python file in `games/local/` or
  `visuals/local/` joins the menu, and updates leave it alone.
  [docs/MAKE_YOUR_OWN.md](docs/MAKE_YOUR_OWN.md) has a template of each, a checker to
  run on a laptop and the steps. **UTILITY > MODS** copies them from a USB stick and
  switches them on and off. A mod that freezes the cabinet while starting is switched
  off on the next start.

**Games**
- **TAP IT** and **SAIMON** end the run when you miss, so your score reaches the
  leaderboard. **LITE OUT** is now a run of 10 puzzles, and **LASER MIRRORS** has two
  minutes of overtime to spend past par, so those scores count too.
- **SKI RUN**: the yeti tires if you stay ahead of him, then comes back stronger. Style
  points are part of the score.
- **BLOONS TD** can be lost: waves after the fifth are bigger than before. Lives left
  at the end are worth points.
- **3D MONSTR MAZE** has more than one way round, and Rex no longer starts on your way
  out in the first three levels.
- **NITE DRIVER** pays 1.25 times on PRO and 1.5 on EXPERT. Bonus time takes 7000, not
  4000.
- **AGAR.IO** starts you with clear space, **TRASHBLASTER** speeds up through its whole
  minute, and clearing every level of **BLOONS** counts as a win.

## v1.4 — December 31, 2026

### New
- **WEAVING** is now a working loom. The heddles lift the threads, the shuttle
  crosses, and the cloth grows row by row in eleven real weaves, from PLAIN to
  HOUNDSTOOTH. Left/Right sets the speed, Up/Down the colors, and the button
  the weave. It replaces LOOM.
- **FLAVORS** shows the five flavors that set each of 20 cuisines apart, three
  that go together, and how often its recipes are sweet, sour, hot, umami,
  herby or spiced, measured from 43,936 recipes.
- **SAFETY** has a REFRESH setting that locks the panel's refresh rate so
  cameras film it without bands, with a test pattern to film.

### Flash safety
- **EPILEPSY** mode is rebuilt. It used to watch only the panel's average
  brightness, so flashing over part of the screen, swapping patterns and gradual
  flashes got through. It now follows every pixel and acts wherever a large patch
  flashes more than three times a second. It is off by default: turn it on in
  SAFETY. It reduces flashing; it is not a medical safeguard.
- FIRE, SAIMON's yellow button and WAVE TANK no longer strobe, in any mode.
- The sleep timer blanks the panel fully with EPILEPSY on.

### Controls
- Speed moves one step per press, repeats when held, and shows on screen, in
  every visual where it used to race while the stick was held.
- Holding Left or Right runs through ELEMENTS, FLAGS, SIGNS, SCRIPTS, LANGUAGE
  and the plate books.
- Visuals that cycle by themselves say AUTO ON or AUTO OFF.
- Down is the next item in more named lists, and Right means more: INK DROPS
  and WIND TUNNEL had viscosity backwards.
- The button plays and pauses DRUM MACHINE and LATIN GROOVES. ROAD's speed is on
  Left/Right. TURNTABLE stops at 33 and 78. Nudging the stick no longer leaves
  CLOCK.
- Two-player game over takes Left/Right as well as Up/Down. Life counters show
  spares, and twelve more games name the level you reached.

### Improved
- The facts the visuals state have been checked against sources, from painting
  captions to crystal shapes, and hundreds of details were corrected. Claims
  that nothing supported are gone. SOURCES.md lists each source and the few
  points still open.
- **KNOTS** is redrawn with nine correctly tied knots and safety advice. The
  trucker's hitch has been removed.
- **LATTICES**, **PEPTIDES**, **MOLECULE**, **ORBITALS** and **SOLIDS** are
  rebuilt from real structures.
- **LATIN GROOVES**, **LATIN DNA**, **RUDIMENTS** and **DRUM MACHINE** play
  parts that match published patterns.
- **FLAGS** has 56 flags with lost colors restored.
- The POOL demo aims better and pots more balls.

### Fixed
- UPDATE no longer gets stuck on an old version after a power cut in the
  middle of an update.
- UPDATE > RLBK now properly returns to the previous version and stays there
  until a newer one is out. A failed update says why, and stays on screen
  until you press the button.
- GO counts the score correctly, CHESS refuses illegal castling, BOWLING
  scores the tenth frame properly, and the LITE OUT demo solves its puzzles
  instead of looping.
- Captions in AUDUBON, MERIAN and GOULD match the pictures.
- GOLD RUNNER never puts gold where you can't get it, and guards leave you room
  when you come back to life. ARCANOID frees a ball stuck among gold bricks.
  BOMBMAN gives you two safe seconds after losing a life.
- EARTH spins on its poles, and MATTER's solid holds together.
- PLASMA no longer races through its palettes while Up or Down is held.
- STARWARS starts a new battle once the last one has burned out. LENIA no longer
  flickers when its settings kill everything, and LENIA LAB and CYCLIC LAB
  refuse to save settings that die or freeze.

## v1.3 — October 23, 2026

### New
- **DOOM** can now be installed on any cabinet: the engine source ships with
  the cabinet and one command builds it and fetches Freedoom, checked against
  known checksums. Until that is run, DOOM stays off the AFTER HOURS list.

## v1.2 — October 23, 2026

### New
- **FORTRESS**: a castle-siege game. Pick a castle, then each round place
  cannons, shell the ships bombarding your walls, and patch the breaches before
  the clock runs out. Leave a castle open to the sea and you surrender.
- **MOVEMENT** grows from three motions to 26, in three groups. GAIT has ten
  ways of getting about, from WALK and SPRINT to SNEAK and MOONWALK. EXERCISE
  has nine, from JUMP JACKS to BURPEE. WALL has seven done against a wall, such
  as SIDLE, PEEK, and WALL JUMP. Up/Down switches group.
- **YOGA** adds MOON SALUTE and INVERSION flows and ten new poses, and SUN
  SALUTE now runs through Plank, Cobra, and Downward Dog.
- **PIANO ROLL** now plays real music: eight pieces by Satie, Bach, Beethoven,
  Chopin, Sousa, and Joplin, on a 64-key roll that shows what each hand is
  doing.
- **MUSIC BOX** plays Scott Joplin's "The Entertainer", note for note, on a
  comb cut for the tune.
- **DRUM MACHINE** steps through 16 core beats and styles, from a plain
  backbeat to a blast beat, in place of patterns from specific songs.
- **GRAND MUSEUM** hides a secret switch room behind a wall of its starting
  chamber. Inside are a PARTY button, which turns the room into a disco, and
  the AFTER HOURS lever.
- **AFTER HOURS** lists the cabinet's mature items, which appear nowhere while
  it is off. Pulling the lever needs a secret code, and it switches itself off
  whenever the cabinet restarts. The menu's separator lines turn red while it
  is on.
- **DOOM**: Freedoom, the free Doom, on the cabinet's panel, with its own
  status display, a GAME / SKILL / MAP menu, an autosave and three save files,
  and a demo that plays itself. It is a mature item, so it is listed only while
  AFTER HOURS is on, and only on cabinets that have the Doom engine installed.

### Fixed
- YOGA's Downward Dog and Bound Angle were drawn nearly twice the size of
  every other pose, and the figure pinched to a line when moving between some
  poses.
- The website's timeline dated SNAKE from Nokia's 1997 phone game. It now
  dates it from Blockade (1976), the arcade game that started the genre.
- SPACE INVADERS opens at half its old pace, while the last few invaders
  still race as they always did.
- The idle screensaver and ALL VISUALS slideshow no longer show items that
  are not in the menu.

## v1.1.1 — September 25, 2026

- **CREDITS** now lists every source the cabinet draws on, checked against the
  original sources.
- **COINS** has been removed while its photographs are replaced. It will come
  back in a later update.

## v1.1 — September 25, 2026

### New
- **MIRROR**: watch your cabinet's screen live in a web browser on the same
  network, with up to four viewers at a time. It's off by default. Turn it on in
  Settings.
- **LIFE LAB**: load a seed pattern, pick a rule, and set it running.
- **JELLYFISH LAB**, plus all 256 of **WOLFRAM**'s rules.
- **GRIDLOCK** now runs its traffic model on a real street grid.
- **RADIOACTIVE** has been rebuilt to show whole decay chains.
- **WIND TUNNEL** adds TESLA REV, which is the Tesla valve installed backwards.
- **MOLECULES** gains methanol, L-DOPA, and noradrenaline, and most of its 3D
  shapes now come from PubChem's reference structures.
- **PAINT** remembers your last tool, and DUP can copy to the next or last
  frame. **PAINT GIF** adds a SCRUB tool for flicking through frames, and undo
  goes further back.
- **USB SHARE**: plug in a USB stick to back up your paintings or swap them
  with another cabinet. It only appears while a stick is plugged in.
- Some games now show a stat line on the game-over screen.
- The Field Guide explains how to play every game and what each on-screen label
  means.

### Improved
- Demo modes play better. FLAPPY, FROGGY, STICK RUNNER, ASTROIDS, and 3D MONSTR
  MAZE now plan ahead instead of dying at random.
- FROGGY's turtles give you 3 seconds of warning before they dive.
- SEISMIC waves now bend through the Earth, and TECTONIC's plates actually move.
- The GRAY-SCOTT LAB and LENIA visuals no longer go blank and stay that way.
- AQUARIUM's tank is properly stocked.

### Fixed
- Text that was wrong, cut off, or never drawn, in many places.
- LITE OUT's bottom row was clipped.
- The level label in 3D MONSTR MAZE sat under the status line.
- A PAINT GIF fill could fill up the undo history.
- Painting names with accented letters showed as gaps.

## v1.0.1 — July 7, 2026

### Fixed
- Winning a game could freeze the cabinet.
- DEFENDR's smart bomb drained too fast. Also fixed: LITE OUT level
  progression, STACK streaks, and pawn promotion in CHESS.
- Nine Field Guide descriptions didn't match how the games actually play.
- The cabinet is now more resilient to power loss during an update, and to a
  bad release.

## v1.0 — June 8, 2026

First release for owners' cabinets.

- Updates install from the menu, and the menu shows faint amber lines when one
  is available. The INFO screen shows the installed version.
- **EARTH**: a rotating globe built from real map data.
- New scenes in TECTONIC and BRAIN, more shapes in CHLADNI, and more
  constellations, flags, weather, and DNA content.
- Hold a button to zoom in MOLECULES, PROTEINS, PEPTIDES, and LATTICES.
- TETROMINOS, ASTROIDS, and BREAK OUT are tuned to match the original arcade games.
- ROTARY: a two-lane roundabout. GREENWAVE cars now stop at red lights.
- Right-to-left scripts (Arabic, Hebrew, Persian, Urdu, Pashto) display
  correctly in LANGUAGE.
