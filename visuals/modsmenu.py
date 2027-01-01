"""
Mods - Switch your own games and visuals on and off
===================================================
Lists the files in games/local and visuals/local, and copies new ones in from
the WONDER_CABINET folder of a USB stick. See docs/MAKE_YOUR_OWN.md.

Controls:
  Up/Down    - Pick a line
  Button     - Switch it on or off, or confirm
  Left/Right - Back to menu
"""

import os
import sys
import threading

import mods
from . import Visual, Colors
from .usb_share import on_stick

ROWS = 5


def _copy(stick):
    if not mods.on_stick(stick):
        return False, "NO MODS"
    return True, mods.install(stick)


class ModsMenu(Visual):
    name = "MODS"
    description = "Your own games and visuals"
    category = "utility"
    GUIDE = {
        'desc': 'Games and visuals you or someone else made. Switch each one on or off, or copy new ones from a USB stick. Mods have full control of the cabinet, so only add ones you trust.',
        'legend': {
            'G / V': 'Game or visual.',
            'green / gray / red name': 'On, off, or on but it failed. Pick a red one to see why at the bottom.',
            'RESTART': 'Start the arcade again so your changes take effect.',
            'NO MODS': 'The stick has no .py files in WONDER_CABINET/games or WONDER_CABINET/visuals.',
            'BAD': 'Files on the stick that are not working Python, so were not copied.',
        },
    }

    def reset(self):
        self.time = 0.0
        self.row = 0
        self.page = 'list'      # list, ask, busy, done, restart
        self.yes = False
        self.changed = False
        self.result = None
        self.restart_timer = 0.0
        self.mods = mods.installed()

    def rows(self):
        rows = [('usb', "ADD FROM USB")]
        if self.changed:
            rows.append(('restart', "RESTART"))
        return rows + [('mod', m) for m in self.mods]

    def _work(self):
        self.result = on_stick(_copy)
        self.page = 'done'

    def handle_input(self, input_state) -> bool:
        button = input_state.action_l or input_state.action_r
        up = self.pressed(input_state, 'up')
        down = self.pressed(input_state, 'down')
        if self.page in ('busy', 'restart'):
            return True
        if self.page == 'done':
            if button:
                ok, info = self.result
                self.changed |= bool(ok and info['copied'])
                self.mods = mods.installed()
                self.page, self.row = 'list', 0
            return True
        if self.page == 'ask':
            if up or down:
                self.yes = not self.yes
            elif button and self.yes:
                self.page = 'busy'
                threading.Thread(target=self._work, daemon=True).start()
            elif button:
                self.page = 'list'
            return True
        rows = self.rows()
        if up or down:
            self.row = (self.row + (1 if down else -1)) % len(rows)
        elif input_state.left_pressed or input_state.right_pressed:
            self.wants_exit = True
        elif button:
            what, mod = rows[self.row]
            if what == 'usb':
                self.page, self.yes = 'ask', False
            elif what == 'restart':
                self.page = 'restart'
            else:
                kind, name, on = mod
                try:
                    mods.set_on(kind, name, not on)
                except OSError:
                    return True
                self.mods = mods.installed()
                if not self.changed:
                    self.changed = True
                    self.row += 1       # the RESTART line pushed it down
        return True

    def update(self, dt: float):
        self.time += dt
        if self.page == 'restart':
            self.restart_timer += dt
            if self.restart_timer >= 1.0:
                os.execv(sys.executable, [sys.executable] + sys.argv)

    def draw(self):
        d = self.display
        d.clear(Colors.BLACK)
        d.draw_text_small(2, 2, "MODS", Colors.CYAN)
        d.draw_line(2, 9, 61, 9, Colors.GRAY)
        if self.page == 'ask':
            d.draw_text_small(2, 13, "MODS CONTROL", Colors.WHITE)
            d.draw_text_small(2, 20, "THE CABINET.", Colors.WHITE)
            d.draw_text_small(2, 29, "TRUST WHO", Colors.YELLOW)
            d.draw_text_small(2, 36, "MADE THEM?", Colors.YELLOW)
            d.draw_text_small(2, 46, "> YES" if self.yes else "  YES", Colors.GREEN if self.yes else Colors.GRAY)
            d.draw_text_small(2, 54, "  NO" if self.yes else "> NO", Colors.GRAY if self.yes else Colors.GREEN)
        elif self.page == 'busy':
            d.draw_text_small(2, 20, "COPYING", Colors.YELLOW)
            d.draw_text_small(2, 28, "." * (int(self.time * 3) % 4), Colors.YELLOW)
            d.draw_text_small(2, 46, "DONT UNPLUG", Colors.RED)
        elif self.page == 'restart':
            d.draw_text_small(2, 28, "RESTARTING", Colors.CYAN)
        elif self.page == 'done':
            self._draw_done(*self.result)
        else:
            self._draw_list()

    def _draw_done(self, ok, info):
        d = self.display
        if ok:
            d.draw_text_small(2, 14, f"ADDED {info['copied']}", Colors.GREEN)
            d.draw_text_small(2, 22, f"ALREADY {info['skipped']}", Colors.GRAY)
            if info['bad']:
                d.draw_text_small(2, 30, f"BAD {info['bad']}", Colors.ORANGE)
            d.draw_text_small(2, 40, "SAFE TO", Colors.WHITE)
            d.draw_text_small(2, 47, "UNPLUG", Colors.WHITE)
        else:
            d.draw_text_small(2, 20, info, Colors.RED)
        d.draw_text_small(2, 56, "BTN:OK", Colors.GRAY)

    def _draw_list(self):
        d = self.display
        rows = self.rows()
        top = max(0, min(self.row - ROWS // 2, len(rows) - ROWS))
        for i, (what, item) in enumerate(rows[top:top + ROWS]):
            y, picked = 12 + i * 8, top + i == self.row
            if what == 'mod':
                kind, name, on = item
                color = Colors.RED if on and (kind, name) in mods.ERRORS else Colors.GREEN if on else Colors.GRAY
                text = f"{kind[0]} {name[:-3].replace('_', ' ')}"[:14]
            else:
                text, color = item, Colors.YELLOW if what == 'restart' else Colors.WHITE
            if picked:
                d.draw_rect(0, y - 1, 64, 7, (30, 30, 60))
                d.draw_text_small(1, y, ">", Colors.YELLOW)
            d.draw_text_small(6, y, text, color)
        what, item = rows[self.row]
        if what == 'mod':
            kind, name, on = item
            error = mods.ERRORS.get((kind, name)) if on else None
            if error:
                wide = len(error) * 4 + 20
                x = 2 if len(error) <= 15 else 2 - int(self.time * 14) % wide
                d.draw_text_clipped(x, 56, error, Colors.RED, 0, 64)
            else:
                d.draw_text_small(2, 56, "BTN:TURN OFF" if on else "BTN:TURN ON", Colors.GRAY)
        elif not self.mods and what == 'usb':
            d.draw_text_small(2, 56, "NONE YET", Colors.GRAY)
