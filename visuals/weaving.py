"""
WEAVING — A loom making real weave structures, thread by thread.
========================================================
A chain of punched cards runs across the top, as on Joseph-Marie Jacquard's
machine: one card for each pass, with a hole over every warp thread it lifts.
The shuttle carries the weft through the gap (the shed), the reed beats the new
row against the cloth, and the next card drops into place. The finished cloth
fills the panel, then the next weave begins.

After the eleven weaves the cards weave pictures, which is what they were for.

Controls:
  Left/Right - Adjust weaving speed
  Up/Down    - Change color scheme
  Button     - Next weave
"""

from . import Visual

# ---------------------------------------------------------------------------
# Weave drafts. draft[pick][end] is True where the warp thread is on top.
#
# Only structures with a published thread-by-thread definition belong here:
# each is generated from its definition, listed with its source in
# tools/sources_ledger.json and checked by tests/test_weaving.py. The colors
# are ours unless a comment says otherwise.
# ---------------------------------------------------------------------------


def _twill(over, under, ends, picks):
    """A twill: each warp end floats over `over` picks and under `under`, one
    step along per pick. `ends` and `picks` give the order the steps are
    threaded and woven in; reversing an order reverses the diagonal."""
    n = over + under
    return [[(e - p) % n < over for e in ends] for p in picks]


def _satin(n, counter, warp_faced):
    """An n-end satin: one binding point per pick, moving `counter` ends."""
    return [[(e == p * counter % n) != warp_faced for e in range(n)]
            for p in range(n)]


def _damask(*picture):
    """A picture as single damask: the figure in warp-faced satin, the ground in
    weft-faced sateen, both eight-end. One character is two threads by two picks;
    rows are given top first and woven bottom first."""
    ends, picks = CLOTH_W, PICTURE_ROWS
    satin, sateen = _satin(8, 3, True), _satin(8, 5, False)
    above = (picks // 2 - len(picture)) // 2
    rows = [''] * above + list(picture) + [''] * picks
    rows = [row.center(ends // 2) for row in rows[:picks // 2]]
    return [[(satin if rows[(picks - 1 - p) // 2][e // 2] == '#' else sateen)[p % 8][e % 8]
             for e in range(ends)] for p in range(picks)]


CLOTH_W = 60
PICTURE_ROWS = 64       # fills the panel when finished


# --- Color schemes: (warp, weft). Up/Down steps through them. ---
SCHEMES = [
    ((225, 205, 160), (140, 80, 35)),    # cream, brown
    ((225, 205, 160), (30, 110, 70)),    # cream, green
    ((215, 165, 40), (130, 35, 100)),    # gold, plum
    ((225, 205, 160), (25, 120, 125)),   # cream, teal
    ((40, 60, 150), (225, 220, 205)),    # indigo, white
    ((215, 165, 40), (175, 30, 25)),     # gold, red
    ((30, 60, 150), (175, 30, 25)),      # blue, red
    ((225, 220, 205), (30, 60, 150)),    # white, blue
    ((45, 45, 60), (225, 220, 205)),     # charcoal, white
    ((130, 35, 100), (215, 165, 40)),    # plum, gold
    ((30, 110, 70), (215, 165, 40)),     # green, gold
    ((175, 30, 25), (225, 205, 160)),    # red, cream
]

# 'scheme' is the color scheme a weave starts in. Warp is the scheme's first
# color and weft its second, unless 'band' is set: then both warp and weft
# alternate the two colors in bands of that many threads.
WEAVES = [
    # Over one, under one, alternating every pick
    {'name': 'PLAIN', 'scheme': 0,
     'draft': [[True, False], [False, True]]},
    # Plain weave doubled both ways: 4 ends x 4 picks
    {'name': 'BASKET', 'scheme': 1,
     'draft': [[True, True, False, False]] * 2 + [[False, False, True, True]] * 2},
    # Plain weave with picks grouped in twos: 2 ends x 4 picks
    {'name': 'WARP RIB', 'scheme': 2,
     'draft': [[True, False]] * 2 + [[False, True]] * 2},
    # 2/2: over two, under two
    {'name': 'TWILL', 'scheme': 3,
     'draft': _twill(2, 2, range(4), range(4))},
    # 3/1 warp-faced twill, indigo warp and undyed weft
    {'name': 'DENIM', 'scheme': 4,
     'draft': _twill(3, 1, range(4), range(4))},
    # 2/2 twill threaded to a point and back
    {'name': 'POINT TWILL', 'scheme': 5,
     'draft': _twill(2, 2, [0, 1, 2, 3, 2, 1], range(4))},
    # 2/2 twill that reverses with a break: warp floats meet weft floats
    {'name': 'HERRINGBONE', 'scheme': 6,
     'draft': _twill(2, 2, [0, 1, 2, 3, 4, 5, 6, 7, 5, 4, 3, 2, 1, 0, -1, -2],
                     range(4))},
    # Point threading and point treadling together
    {'name': 'DIAMOND TWILL', 'scheme': 7,
     'draft': _twill(2, 2, [0, 1, 2, 3, 2, 1], [0, 1, 2, 3, 2, 1])},
    # 2/2 twill in bands of four dark, four light, both ways
    {'name': 'HOUNDSTOOTH', 'scheme': 8, 'band': 4,
     'draft': _twill(2, 2, range(4), range(4))},
    # Five-end satin: warp over four, under one
    {'name': 'SATIN', 'scheme': 9,
     'draft': _satin(5, 2, warp_faced=True)},
    # Its weft-faced counterpart
    {'name': 'SATEEN', 'scheme': 10,
     'draft': _satin(5, 3, warp_faced=False)},
    # Pictures, one card per row
    {'name': 'HEART', 'scheme': 11, 'draft': _damask(
        '   #####     #####   ',
        '  #######   #######  ',
        ' ######### ######### ',
        '#####################',
        '#####################',
        '#####################',
        '#####################',
        ' ################### ',
        ' ################### ',
        '  #################  ',
        '   ###############   ',
        '    #############    ',
        '     ###########     ',
        '      #########      ',
        '       #######       ',
        '        #####        ',
        '         ###         ',
        '          #          ',)},
    {'name': 'BIRD', 'scheme': 7, 'draft': _damask(
        '               #####     ',
        '              #######    ',
        '             ###  #####  ',
        '             ###  #######',
        '             #########   ',
        '             ########    ',
        '            #########    ',
        ' ##        ##########    ',
        ' ####     ###########    ',
        '  #####  ############    ',
        '  ###################    ',
        '   ##################    ',
        '   ##################    ',
        '    #################    ',
        '     ################    ',
        '      ##############     ',
        '       ############      ',
        '         ########        ',
        '           # #           ',
        '           # #           ',
        '           # #           ',
        '          ## ##          ',)},
    {'name': 'TREE', 'scheme': 10, 'draft': _damask(
        '            ##            ',
        '           ####           ',
        '          ######          ',
        '         ########         ',
        '        ##########        ',
        '          ######          ',
        '         ########         ',
        '        ##########        ',
        '       ############       ',
        '      ##############      ',
        '        ##########        ',
        '       ############       ',
        '      ##############      ',
        '     ################     ',
        '    ##################    ',
        '      ##############      ',
        '     ################     ',
        '    ##################    ',
        '   ####################   ',
        '  ######################  ',
        ' ######################## ',
        '           ####           ',
        '           ####           ',
        '           ####           ',
        '         ########         ',
        '         ########         ',)},
    {'name': 'ALIEN', 'scheme': 2, 'draft': _damask(
        '     ##            ##     ',
        '     ##            ##     ',
        '      ##          ##      ',
        '       ##        ##       ',
        '    ##################    ',
        '   ####################   ',
        '  ######################  ',
        ' ####   ##########   #### ',
        ' ####   ##########   #### ',
        ' ####   ##########   #### ',
        '##########################',
        '##########################',
        '##########################',
        '##########################',
        ' ######################## ',
        '  ######################  ',
        '   ##  ###  ##  ###  ##   ',
        '  ##   ##        ##   ##  ',
        ' ##    ##        ##    ## ',
        '##      ##      ##      ##',
        '##       ##    ##       ##',
        ' ##                    ## ',)},
]

# --- Speed ---
SPEEDS = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0]
SPEED_LABELS = ['.25X', '.5X', '1X', '1.5X', '2X', '3X']
DEFAULT_SPEED_IDX = 2
PASSES_PER_SEC = 2.0
PICTURE_PASSES_PER_SEC = 4.0                  # finer thread, twice as many rows

# --- Layout ---
CLOTH_X = 2
CARD_TOP = 7                                  # the card chain, above the beam
CARD_H = 3
CLOTH_TOP = 36                                # the fell: where new rows join
TOTAL_ROWS = 48                               # woven before the next weave
UNROLL = 0.8                                  # finished cloth rises to fill the panel
FINISH_HOLD = 4.0                             # seconds from the last row to the next weave
BEAM_Y = 15
EYE_UP = 18
EYE_DOWN = 23
REED_BACK = 26
REED_FRONT = CLOTH_TOP - 2
SHUTTLE_Y = 30
SHUTTLE_W = 7

# --- One pass, as fractions of its duration ---
SHED_OPEN = 0.2       # heddles have finished moving
FLIGHT_END = 0.75     # shuttle is across
BEAT = 0.88           # reed reaches the cloth and the row is added

IRON = (80, 80, 90)
IRON_LIGHT = (105, 105, 115)
STEEL = (88, 88, 98)          # the reed swings every pass: brighter would strobe
STEEL_DARK = (58, 58, 68)
COPPER = (200, 120, 60)
COPPER_BRIGHT = (230, 145, 80)
BRASS = (200, 170, 50)
CARD = (205, 190, 150)
CARD_WAITING = (125, 116, 92)
HOLE = (25, 20, 15)
HOLE_LIT = (255, 190, 40)


def _dim(c, f):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f))


class Weaving(Visual):
    name = "WEAVING"
    description = "A loom weaving real cloth"
    category = "culture"
    GUIDE = {
        'desc': 'How cloth is made, and how a machine was told what to make. Each punched card is one row: a hole over a thread lets it lift, and no hole leaves it down. The shuttle carries the weft through the gap and the reed beats it tight. Eleven real weave structures, then four pictures. Joseph-Marie Jacquard patented the card machine in 1804, and Charles Babbage planned to run his Analytical Engine on cards like these.',
        'credit': 'Joseph-Marie Jacquard, 1804',
    }

    def reset(self):
        self.time = 0.0
        self.weave_idx = 0
        self.speed_idx = DEFAULT_SPEED_IDX
        self.overlay_timer = 0.0
        self._start_weave()

    def _start_weave(self):
        """Clear the loom and thread it for the current weave."""
        self.weave = WEAVES[self.weave_idx]
        self.scheme_idx = self.weave['scheme']
        picture = len(self.weave['draft']) == PICTURE_ROWS
        self.thread_px = 1 if picture else 2
        self.ends = CLOTH_W // self.thread_px
        self.total_rows = PICTURE_ROWS if picture else TOTAL_ROWS
        self.rate = PICTURE_PASSES_PER_SEC if picture else PASSES_PER_SEC
        self.rows_woven = 0
        self.phase = 0.0
        self.hold = 0.0

    def _next_weave(self):
        self.weave_idx = (self.weave_idx + 1) % len(WEAVES)
        self._start_weave()

    def handle_input(self, input_state) -> bool:
        consumed = False
        if input_state.left_pressed:
            self.speed_idx = max(0, self.speed_idx - 1)
            self.overlay_timer = 2.0
            consumed = True
        if input_state.right_pressed:
            self.speed_idx = min(len(SPEEDS) - 1, self.speed_idx + 1)
            self.overlay_timer = 2.0
            consumed = True
        if input_state.up_pressed:
            self.scheme_idx = (self.scheme_idx - 1) % len(SCHEMES)
            consumed = True
        if input_state.down_pressed:
            self.scheme_idx = (self.scheme_idx + 1) % len(SCHEMES)
            consumed = True
        if input_state.action_l or input_state.action_r:
            self._next_weave()
            consumed = True
        return consumed

    def update(self, dt: float):
        self.time += dt
        if self.overlay_timer > 0:
            self.overlay_timer = max(0.0, self.overlay_timer - dt)

        if self.rows_woven >= self.total_rows and self.phase >= 1.0:
            self.hold += dt
            if self.hold >= FINISH_HOLD:
                self._next_weave()
            return

        before = self.phase
        self.phase += dt * self.rate * SPEEDS[self.speed_idx]
        if before < BEAT <= self.phase:
            self.rows_woven += 1
        if self.phase >= 1.0:
            # The last pass stays finished; any other rolls into the next
            self.phase = 1.0 if self.rows_woven >= self.total_rows else 0.0

    # --- Draft lookups ---

    def _raised(self, pick, end):
        draft = self.weave['draft']
        row = draft[pick % len(draft)]
        return row[end % len(row)]

    def _color(self, thread, side):
        """Color of a warp (side 0) or weft (side 1) thread."""
        band = self.weave.get('band')
        if band:
            side = thread // band % 2
        return SCHEMES[self.scheme_idx][side]

    def _warp_color(self, end):
        return self._color(end, 0)

    def _weft_color(self, pick):
        return self._color(pick, 1)

    def _current_pick(self):
        """The pick being woven; after the beat its row is already counted."""
        return self.rows_woven - (1 if self.phase >= BEAT else 0)

    # --- Drawing ---

    def draw(self):
        d = self.display
        d.clear()
        pick = self._current_pick()
        reed_y = self._reed_y()

        d.draw_rect(0, BEAM_Y, 64, 2, IRON)
        d.draw_line(0, BEAM_Y, 63, BEAM_Y, IRON_LIGHT)
        self._draw_warp(d, pick, raised=False)
        self._draw_cards(d, pick)
        self._draw_weft(d, pick, reed_y)
        self._draw_warp(d, pick, raised=True)
        self._draw_reed(d, reed_y)
        self._draw_shuttle(d, pick)
        # Off the loom, the cloth rises to fill the panel
        top = CLOTH_TOP - int(CLOTH_TOP * min(1.0, self.hold / UNROLL))
        if self.hold >= UNROLL:
            d.clear()
        self._draw_cloth(d, top)
        if top > CARD_TOP or self.overlay_timer > 0:
            self._draw_text(d)

    def _draw_cards(self, d, pick):
        """The card being read, with the next ones waiting above it. After the
        beat the chain moves down one card."""
        moved = max(0.0, (self.phase - BEAT) / (1.0 - BEAT))
        slide = int(moved * CARD_H)
        reading = self.phase < BEAT
        for ahead in range(4):
            if pick + ahead >= self.total_rows:
                break
            y = BEAM_Y - CARD_H * (ahead + 1) + slide
            for row in range(CARD_H):
                if not CARD_TOP <= y + row < BEAM_Y:
                    continue
                # Lit by place, not by card: a card that brightened as it was
                # read would blink with every pass
                paper = CARD if y + row >= BEAM_Y - CARD_H else CARD_WAITING
                d.draw_line(1, y + row, 62, y + row, _dim(paper, 0.6) if row == 0 else paper)
                if row == 1:
                    for end in range(self.ends):
                        if self._raised(pick + ahead, end):
                            d.set_pixel(CLOTH_X + end * self.thread_px, y + row,
                                        HOLE_LIT if ahead == 0 and reading else HOLE)

    def _reed_y(self):
        if self.phase <= FLIGHT_END or self.phase >= 1.0:
            return REED_BACK
        if self.phase < BEAT:
            t = (self.phase - FLIGHT_END) / (BEAT - FLIGHT_END)
        else:
            t = (1.0 - self.phase) / (1.0 - BEAT)
        return REED_BACK + int(round(t * (REED_FRONT - REED_BACK)))

    def _draw_warp(self, d, pick, raised):
        """Warp threads of one layer of the shed, with their heddle eyes."""
        t = min(1.0, self.phase / SHED_OPEN)
        for end in range(self.ends):
            up = self._raised(pick, end)
            if up != raised:
                continue
            was_up = self._raised(pick - 1, end) if pick > 0 else False
            lift = was_up + (up - was_up) * t
            x = CLOTH_X + end * self.thread_px
            color = _dim(self._warp_color(end), 0.4 + 0.6 * lift)
            d.draw_line(x, BEAM_Y + 2, x, CLOTH_TOP - 1, color)
            eye = EYE_DOWN - int(round(lift * (EYE_DOWN - EYE_UP)))
            d.set_pixel(x, eye, BRASS)
            d.set_pixel(x, eye + 1, COPPER)

    def _shuttle_x(self, pick):
        """Left edge of the shuttle; it alternates direction every pick."""
        t = (self.phase - SHED_OPEN) / (FLIGHT_END - SHED_OPEN)
        t = max(0.0, min(1.0, t))
        if pick % 2:
            t = 1.0 - t
        return int(round(-SHUTTLE_W + t * (64 + SHUTTLE_W)))

    def _draw_weft(self, d, pick, reed_y):
        """The new weft, laid behind the shuttle then pushed down by the reed."""
        if self.phase < SHED_OPEN or self.phase >= BEAT:
            return
        sx = self._shuttle_x(pick)
        left, right = CLOTH_X, CLOTH_X + CLOTH_W - 1
        if pick % 2:
            left = max(left, sx + SHUTTLE_W)
        else:
            right = min(right, sx - 1)
        if left <= right:
            y = max(SHUTTLE_Y, reed_y + 2)
            d.draw_line(left, y, right, y, self._weft_color(pick))

    def _draw_reed(self, d, y):
        d.draw_line(1, y, 62, y, STEEL)
        d.draw_line(1, y + 1, 62, y + 1, STEEL_DARK)

    def _draw_shuttle(self, d, pick):
        if not SHED_OPEN <= self.phase < FLIGHT_END:
            return
        x = self._shuttle_x(pick)
        for dx in range(SHUTTLE_W):
            tip = dx in (0, SHUTTLE_W - 1)
            for dy in ((0,) if tip else (-1, 0, 1)):
                px = x + dx
                if 0 <= px < 64:
                    d.set_pixel(px, SHUTTLE_Y + dy, COPPER_BRIGHT if tip else COPPER)
        for dx in (2, 3, 4):
            if 0 <= x + dx < 64:
                d.set_pixel(x + dx, SHUTTLE_Y, self._weft_color(pick))

    def _draw_cloth(self, d, top):
        """The newest row is at the fell; older rows hang below it."""
        for i in range(min(self.rows_woven, (64 - top + self.thread_px - 1) // self.thread_px)):
            pick = self.rows_woven - 1 - i
            weft = self._weft_color(pick)
            y = top + i * self.thread_px
            for end in range(self.ends):
                color = self._warp_color(end) if self._raised(pick, end) else weft
                d.draw_rect(CLOTH_X + end * self.thread_px, y, self.thread_px, self.thread_px, color)

    def _draw_text(self, d):
        if self.overlay_timer > 0:
            f = min(1.0, self.overlay_timer / 0.5)
            d.draw_text_small(2, 1, 'SPEED ' + SPEED_LABELS[self.speed_idx],
                              _dim((200, 200, 200), f))
        else:
            d.draw_text_small(2, 1, self.weave['name'], (180, 180, 180))
