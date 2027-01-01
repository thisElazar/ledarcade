# Make your own game or visual

One Python file is all it takes. Write it on a laptop, check it, then copy it to
the cabinet over Wi-Fi or on a USB stick.

> **Mods have full control of the cabinet.** Nothing limits what the code can do,
> and it runs as the administrator. Only add mods you wrote or whose author you
> trust.

## 1. Set up a laptop

You need git and a recent Python; cabinets run 3.13.

```bash
git clone https://github.com/thisElazar/ledarcade.git
cd ledarcade
pip install -r requirements.txt
```

## 2. Start from a template

```bash
cp templates/my_game.py games/local/star_catcher.py         # a game
cp templates/my_visual.py visuals/local/color_rings.py      # or a visual
```

Use only letters, numbers and `_` in the file name. Open the file and change the
class name and `name`. Then play it:

```bash
python run_arcade.py
```

Arrow keys are the stick, Space and Z the two buttons. Hold both to go back to the
menu. Yours is listed under its `category`. Restart to see a change.

Both templates are small but complete, so change one thing at a time and keep it
running.

## 3. Check it

```bash
python tools/check_mod.py games/local/star_catcher.py
```

This plays your file on the cabinet's own drawing code and lists what would go
wrong: crashes, a black or frozen screen, slowness, large flashes, a name already in
use, a run that never ends. It also saves a sheet of pictures beside the file. Fix
every PROBLEM; a note is advice.

## 4. Put it on the cabinet

**USB stick:** make these folders on the stick and put your file in the right one.

```
WONDER_CABINET/games/star_catcher.py
WONDER_CABINET/visuals/color_rings.py
```

Plug it in and choose **UTILITY > MODS > ADD FROM USB**, then **RESTART**. A file
with the same name replaces the one on the cabinet, which is kept as `.py.old`.

**Wi-Fi:** with SSH, copy it to the same folder on the cabinet, then restart the
arcade. Use your own cabinet's user name and address.

```bash
scp games/local/star_catcher.py USER@CABINET:led-arcade/games/local/
```

Updates and rollbacks leave both folders alone.

## When something goes wrong

- **MODS** shows a broken file in red, with the reason and line number. The full
  error is in `data/mods.log`.
- **A crash while playing** returns to the menu. The rest of the cabinet is fine.
- **It froze:** unplug the cabinet and plug it back in. If a mod froze it while
  starting, that mod is switched off by itself the next time. If it froze while
  playing, switch it off in MODS.

## What your code gets

A game has `reset()`, `update(input_state, dt)` and `draw()`. A visual has `reset()`,
`update(dt)`, `draw()` and, if it uses the controls, `handle_input(input_state)`.
They run 30 times a second, and `dt` is the time since the last one in seconds.
Multiply speeds by `dt` and things move at the same rate everywhere.

**The screen** is 64 by 64, and (0, 0) is the top left corner. Colors are
`(red, green, blue)`, whole numbers from 0 to 255, or names such as `Colors.CYAN`.

| Call | Draws |
|---|---|
| `display.clear(color)` | The whole screen |
| `display.set_pixel(x, y, color)` | One pixel |
| `display.draw_line(x0, y0, x1, y1, color)` | A line |
| `display.draw_rect(x, y, w, h, color, filled=True)` | A box |
| `display.draw_circle(x, y, r, color, filled=False)` | A circle |
| `display.draw_text_small(x, y, text, color)` | Capitals, 4 pixels a letter, 15 across |
| `display.get_pixel(x, y)` | Nothing: returns the color there |

**The controls**

| Field | True |
|---|---|
| `left`, `right`, `up`, `down` | While the stick is held |
| `left_pressed` and so on | For one frame, when it is first pushed |
| `action_l`, `action_r` | For one frame, when a button is pressed |
| `action_l_held`, `action_r_held` | While a button is held |
| `dx`, `dy` | -1, 0 or 1 |

Holding both buttons for two seconds always leaves, so don't use that yourself.

**Ending a game:** set `self.state = GameState.GAME_OVER`, or `GameState.WIN`. The
cabinet then shows the score, asks for initials and keeps the leaderboard. `score`
must be a whole number, and higher is better. High scores are kept under `name`, so
renaming a game starts a new table.

**Categories**

- Games: `arcade`, `retro`, `modern`, `toys`, `bar`, `2_player` (no leaderboard), `unique`
- Visuals: `art`, `automata`, `cooking`, `culture`, `demos`, `digital`, `household`,
  `math`, `mechanics`, `music`, `nature`, `road_rail`, `science_micro`,
  `science_bench`, `science_macro`

## Making it good

- Big, simple shapes read best. Look from across the room.
- The cabinet is several times slower than a laptop. Filling the screen one pixel at
  a time with heavy math is the usual cause of stutter; work in 2x2 blocks.
- Never flash large areas more than three times a second. It can trigger seizures.
- [CONTROLS.md](CONTROLS.md) is how the built-in items use the stick and buttons.
  Following it makes yours feel at home.
- Every game and visual here is readable code. Find one like yours and borrow from it.
- A file whose name starts with `_` is not loaded as a mod, so shared code can go in
  one and be imported. USB copying skips those.
