# LED Arcade

A self-contained **64×64 RGB LED arcade cabinet** — **60+ playable games** and **550+ visual scenes** running on a Raspberry Pi, with a full desktop emulator for development.

![resolution 64x64](https://img.shields.io/badge/resolution-64%C3%9764-blue)
![python 3.11–3.13](https://img.shields.io/badge/python-3.11–3.13-green)
![pygame 2.x](https://img.shields.io/badge/pygame-2.x-orange)

The same code runs two ways: on a desktop via PyGame (a 640×640 window, 10× scale) for development, and on real hardware via an HUB75 LED matrix and arcade controls. Games and visuals are written once against a shared display interface; `arcade.py` backs it with PyGame, `hardware.py` backs it with the LED matrix — neither the games nor the visuals know the difference.

> **Warning: flashing images.** Many games and visuals flash or move quickly, and a small number of people can have a seizure when exposed to flashing light, even with no history of epilepsy. Stop playing and see a doctor if you feel dizzy, have altered vision, twitch or lose awareness. **SAFETY > EPILEPSY** on the cabinet limits large flashes to the thresholds in [WCAG 2.2](https://www.w3.org/TR/WCAG22/#dfn-general-flash-and-red-flash-thresholds). It is off by default, reduces flashing rather than removing it, has not been measured on a panel, and is not a medical safeguard. It does nothing in the web emulator.

---

## Quick Start (desktop)

```bash
cd led-arcade
pip install -r requirements.txt      # pygame, numpy, Pillow

python run_arcade.py                 # the cabinet in a window, in the LED-dots-on-black look of the marketing clips
python run_arcade.py --paper         # same, on the white page of the Reels and carousels
python run_arcade.py --plain         # same, as a bare window of square pixels
```

> **Python version:** use **3.11–3.13**. Python 3.14 currently trips a circular-import bug in `pygame.font`.

On real hardware, `run_hardware.py` is the entry point (launched by a systemd service). See **[HARDWARE.md](HARDWARE.md)** for the build and **[DEPLOYMENT.md](DEPLOYMENT.md)** for how cabinets are provisioned and updated.

---

## Controls

The cabinet has a **4-way joystick** and **two action buttons**. By convention the two buttons are unified — either button performs the action — so anyone can play without thinking about which button to press. (A few games that genuinely need two distinct actions, like pinball flippers, are the exception.)

| Input | Cabinet | Desktop |
|-------|---------|---------|
| Navigate / move | Joystick | Arrow keys |
| Action / select | Either button | Space or Z |
| Switch category | Joystick left / right | Left / Right |
| Select item | Joystick up / down | Up / Down |
| Back to menu | Hold both buttons | Hold both / Escape |

---

## What's inside

Content is organized into categories you page through in the menu. **The in-app menu is the source of truth** — a test keeps the counts below in step with it.

### Games — 60+ across 7 categories

In-app names are lightly genericized takes on the classics (no trademarked titles), e.g. `ASTROIDS`, `PAK-MAN`, `MONKEY KONG`.

| Category | Count | Examples (as shown in the menu) |
|----------|-------|----------|
| Arcade   | 21 | SNAKE, PING, BREAK OUT, INVADERS, TETROMINOS, ASTROIDS, PAK-MAN, GALAXA, FROGGY, MONKEY KONG, DIG DIG, CENTIPEED |
| Modern   | 10 | 2048, FLAPPY BIRD, GEODASH, STACK, AGAR.IO, PORTAL, BLOONS, BLOONS TD, POWDER GAME |
| Retro    | 9  | ARCANOID, INDIE 500, JAZZBALL, PIPE MAZE, SPACE CRUISE, 3D MONSTR MAZE, SKI RUN, DND |
| 2-Player | 6  | CHESS, CHECKERS, CONNECT FOUR, GO, REVERSI, MANCALA |
| Toys     | 6  | 15 PUZZLE, LITE OUT, MASTER CODE, RUSH HR, SAIMON, TAP IT |
| Bar      | 5  | POOL, DARTS, BOWLING, SHUFFLEBOARD, PINBALL |
| Unique   | 4  | DRIFT, FISHING, LASER MIRRORS, WINDOW WASHER |

Plus curated **playlists** (All Games, Arcade Mix, Quick Play, …) that shuffle through a themed set.

### Visuals — 550+ scenes across 19 categories

Ambient art, simulations, and demos. Many "visuals" are whole collections of scenes, which is why the scene count is large. Headline categories:

| Category | Scenes | What it is |
|----------|--------|------------|
| Art | 235 | Painting and generative-art galleries |
| Titles | 70 | Wonder-cabinet title screens |
| Demos | 48 | Demoscene-style effects |
| Automata | 27 | Cellular automata, flocking, slime mold |
| Mechanics | 17 | Machines, engines, linkages |
| Digital | 18 | Plasma, Matrix rain, attractors, moiré |
| Science (micro/macro/bench) | 36 | Cells, DNA, orbits, tectonics, lab instruments |
| Math · Music · Nature · Household · Gallery · Culture · Cooking · Road+Rail · Visual Mix · Utility | the rest | |

Utility screens live here too — including **SYSTEM INFO**, which shows the cabinet's IP, temperature, Python version, and deployed release (e.g. `VER: v1.4`), and **MIRROR**, which puts the panel on a bigger screen (below).

---

## Watching the cabinet

The panel is 64×64 and lives on a cabinet, which makes it awkward to show
anyone. **MIRROR** (a utility screen on the cabinet) sends each rendered frame
off the Pi so it can be watched elsewhere, in the same look as the marketing
clips. All three outputs are **off by default** and switched on from that
screen; it also sets the port, `30203` unless you change it.

| Output | How to watch | Notes |
|--------|--------------|-------|
| **MIRROR** | `python run_mirror.py` on a laptop | A resizable window. Defaults to `arcade.local`; `--delay` buffers rough Wi-Fi. |
| **WEB** | Open `http://<cabinet-ip>:30203` in any browser | Phones included. The MIRROR screen shows the address to type. |
| **HDMI** | Plug a screen into the Pi | Starts by itself while a screen is connected. |

Watch-only: play on the cabinet. The frame feed is UDP and the browser page is
TCP, so both use that one port without colliding. Several browsers can watch at
once; each costs the Pi up to ~2.9 Mbit/s of Wi-Fi on moving content, and
almost nothing on a still screen.

> **Same Wi-Fi only.** There is no authentication — never port-forward the
> mirror or expose it to the internet. For watching from elsewhere, put the
> cabinet on a private network (Tailscale or similar) instead.

---

## Development & deployment

This repo follows a simple, enforced workflow:

- **`main`** is the always-green trunk. All work lands via pull requests; **CI** (GitHub Actions) runs a headless smoke test that constructs and animates every visual and game, plus a sim↔hardware interface-parity check. Don't commit directly to `main`.
- **Releases are version tags** (`vMAJOR.MINOR`). A tag is cut from a `main` commit after it's verified on the dev cabinet. Distribution cabinets run the latest `v*` tag — never `main`'s tip.

Run the test suite locally the same way CI does:

```bash
pip install -r requirements-dev.txt
SDL_VIDEODRIVER=dummy pytest -q tests/
```

The full workflow — branching, cutting a release, how cabinets update, and rollback — is documented in **[DEPLOYMENT.md](DEPLOYMENT.md)**.

---

## Adding content

**Made for your own cabinet?** Put one file in `games/local/` or `visuals/local/`; no registering needed. [docs/MAKE_YOUR_OWN.md](docs/MAKE_YOUR_OWN.md) has templates, a checker and how to copy it over. The steps below are for adding to this repo.

### A game

```python
# games/mygame.py
from arcade import Game, GameState, Colors

class MyGame(Game):
    name = "MYGAME"            # short menu name
    description = "Fun game!"
    category = "arcade"        # arcade, modern, retro, 2_player, toys, bar, unique

    def reset(self):
        self.state = GameState.PLAYING
        self.score = 0

    def update(self, input_state, dt):
        # Unify both buttons unless the game truly needs two actions.
        if input_state.action_l or input_state.action_r:
            ...

    def draw(self):
        self.display.clear(Colors.BLACK)
        self.display.draw_text_small(10, 30, "HELLO!", Colors.GREEN)
```

Register it in `games/__init__.py` (import the class and add it to `ALL_GAMES`).

### A visual

```python
# visuals/myvisual.py
from visuals import Visual, Colors

class MyVisual(Visual):
    name = "MYVISUAL"
    description = "Cool effect"
    category = "digital"

    def reset(self):
        ...

    def update(self, dt):
        self.time += dt

    def draw(self):
        self.display.clear(Colors.BLACK)
        ...
```

Register it in `visuals/__init__.py` (import the class and add it to `ALL_VISUALS`).

> The CI smoke test will construct and run your new game/visual headless — if it crashes on creation or in its first frames, the PR goes red before it can reach a cabinet.

---

## Display API

```python
display.clear(color)                        # fill screen
display.set_pixel(x, y, color)              # single pixel
display.get_pixel(x, y)                     # read a pixel
display.draw_rect(x, y, w, h, color)        # rectangle
display.draw_line(x0, y0, x1, y1, color)    # line
display.draw_circle(x, y, r, color)         # circle
display.draw_text_small(x, y, text, color)  # 3×5 pixel font (left-align at x=2)
```

**General-purpose colors:** `Colors.BLACK`, `WHITE`, `RED`, `GREEN`, `BLUE`, `YELLOW`, `CYAN`, `MAGENTA`, `ORANGE`, `PINK`, `PURPLE`, `LIME`, `GRAY`, `DARK_GRAY` (plus semantic ones like `PLAYER`, `ENEMY`, `FOOD`).

---

## Project structure

```
led-arcade/
├── shell.py             # the shell: menu, idle screen, game over + high scores
├── run_arcade.py        # desktop launcher: shell.py in a window
├── run_hardware.py      # hardware launcher: shell.py on the matrix (Raspberry Pi)
├── mirror.py            # live frame tap + supervisors for the viewers below
├── run_mirror.py        # desktop viewer for the cabinet's panel
├── run_web_mirror.py    # serves the panel to browsers (MIRROR > WEB)
├── run_hdmi.py          # full-screen viewer on a screen plugged into the Pi
├── arcade.py            # core framework + PyGame display/input (the shared interface)
├── hardware.py          # LED matrix + GPIO driver (same interface as arcade.py)
├── catalog.py           # menu categories / registration
├── settings.py          # persisted user settings (brightness, timers, …)
├── highscores.py        # high-score persistence
├── cabinet_config.py    # per-cabinet hardware config (gitignored JSON)
├── provision.sh         # one-command setup for a fresh cabinet
├── start.sh             # boot-time updater + launcher (systemd)
├── requirements.txt     # runtime deps   ·  requirements-dev.txt  # + test/build deps
├── DEPLOYMENT.md        # branch/release/deploy workflow
├── HARDWARE.md          # wiring + Pi build guide
├── CHANGELOG.md         # what each release changed
├── ROADMAP.md           # what is still open
├── SOURCES.md           # where every stated fact comes from (generated)
├── mods.py              # loads owners' own files from games/local and visuals/local
├── templates/           # a starter game and visual
├── docs/MAKE_YOUR_OWN.md # how to make a game or visual for your cabinet
├── docs/CONTROLS.md     # how every item should use the stick and buttons
├── docs/archive/        # dated plans, research and reviews
├── tests/               # headless smoke + interface-parity tests
├── games/               # 60+ game implementations + playlists
└── visuals/             # 550+ visual scenes
```

---

## Design principles

**64×64 constraints**
- Every pixel matters — bold, readable shapes; high contrast reads best on LED.
- Reserve the top rows for HUD/score; the 3×5 font is uppercase + numbers + punctuation.

**Performance**
- Target **30 FPS**; drive motion with delta time (`dt`) so speed is frame-rate independent.
- The Pi is far weaker than a dev machine — if something is smooth on desktop, still check it on the cabinet.

---

## License

MIT — do whatever you want with it. See `LICENSE`.

One exception: `third_party/doomgeneric/` is the Doom engine and is GPL-2.0
(its own `LICENSE` is in that folder, with a `NOTICE.md` on how it is used).
The cabinet runs it as a separate process over a pipe and never links against
it, so everything else stays MIT.
