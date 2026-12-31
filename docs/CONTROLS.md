# Controls standard

How the stick and buttons should behave in every visual and game.

- **Left/Right** is the main thing: the item in a set, or the speed of anything
  that moves. Right is next, or more.
- **Up/Down** is the second thing: group, palette or another setting. Up is more
  for a value. Down is next in a list whose names show on screen.
- **Button:** either one does the same job: next pattern, restart, or play/pause.
  If the change can't be seen, say so on screen.
- **Lists wrap; values stop at their ends.**
- **One step per press.** Held for 0.4 s, it repeats.
- **Labels** sit top left for two seconds: `SPEED 1.25X`. Machines keep their own
  unit (RPM, BPM).
- **Labs:** Left/Right is the first setting, Up/Down the second, and the button
  picks a new palette and starts over.
- **Games:** score top left, spare lives top right (not the one in play),
  `BTN:START` to begin. The shell draws the ending; `game_over_stat()` adds a line
  such as `LEVEL:3`.

`Visual` has helpers for this:

```python
def handle_input(self, input_state):
    if self.speed_input(input_state, 'speed', 0.1, 0.2, 3.0):
        return True
    if self.pressed(input_state, 'down'):       # repeats while held
        ...
        self.show_label("AUTO OFF")
        return True
    return False

def draw(self):
    ...
    self.draw_label()                           # last
```

Exceptions are fine where the stick means something physical: turning a molecule,
panning a painting, or walking through a gallery.
