"""Household, food and culture visuals: the pictures and tables say what is true."""
import itertools
from collections import Counter

import pytest

from _harness import get_sim_display


# ── KNOTS ────────────────────────────────────────────────────────────
# Close each rope into a loop and compute its Jones polynomial (in the
# variable A, t = A**-4) by summing the Kauffman bracket over all smoothings.

def _knot(name):
    from visuals import knots
    idx = next(i for i, k in enumerate(knots.KNOTS) if k['name'] == name)
    return knots.KNOTS[idx], knots.diagram(idx)


def _mul(p, q):
    out = Counter()
    for (a, x), (b, y) in itertools.product(p.items(), q.items()):
        out[a + b] += x * y
    return {k: v for k, v in out.items() if v}


def _mirror(p):
    return {-k: v for k, v in p.items()}


def _jones(loop):
    """Jones polynomial of one closed polyline of (x, y, z, ...) points."""
    from visuals.knots import find_crossings
    loop = list(loop) + [loop[0]]
    crossings = find_crossings([loop])
    crossings = [c for c in crossings
                 if {int(c[2][1]), int(c[3][1])} != {0, len(loop) - 2}]
    passes = sorted((pos[1], n, role) for n, c in enumerate(crossings)
                    for role, pos in (('over', c[2]), ('under', c[3])))
    count = len(passes)
    if not count:
        return {0: 1}
    ends, dirs = {}, {}
    for k, (pos, n, role) in enumerate(passes):
        ends[n, role] = ((k - 1) % count, k)       # edge in, edge out
        a, b = loop[int(pos)], loop[int(pos) + 1]
        dirs[n, role] = (b[0] - a[0], b[1] - a[1])

    codes, writhe = [], 0
    for n in range(len(crossings)):
        (ox, oy), (ux, uy) = dirs[n, 'over'], dirs[n, 'under']
        left = ux * oy - uy * ox > 0
        a, c = ends[n, 'under']
        b, d = ends[n, 'over'] if left else ends[n, 'over'][::-1]
        codes.append((a, b, c, d))
        writhe += 1 if left else -1

    bracket = Counter()
    for state in itertools.product((0, 1), repeat=len(codes)):
        parent = list(range(count))

        def root(e):
            while parent[e] != e:
                e = parent[e]
            return e
        for s, (a, b, c, d) in zip(state, codes):
            for p, q in (((a, d), (b, c)) if s == 0 else ((a, b), (c, d))):
                parent[root(p)] = root(q)
        loops = sum(parent[e] == e for e in range(count))
        term = {len(codes) - 2 * sum(state): 1}
        for _ in range(loops - 1):
            term = _mul(term, {2: -1, -2: -1})
        for k, v in term.items():
            bracket[k] += v
    sign = -1 if writhe % 2 else 1
    return {k - 3 * writhe: sign * v for k, v in bracket.items() if v}


TREFOIL = {4: 1, 12: 1, 16: -1}
FIGURE_8 = {-8: 1, -4: -1, 0: 1, 4: -1, 8: 1}


def _is(poly, ref):
    return poly == ref or poly == _mirror(ref)


def _around(z=0.0, side=-20):
    """Closing arc from right to left, well clear of the picture."""
    return [(90, 25, z, 0), (90, side, z, 0), (-30, side, z, 0), (-30, 25, z, 0)]


@pytest.mark.parametrize('name,ref', [('OVERHAND', TREFOIL), ('FIGURE EIGHT', FIGURE_8)])
def test_stopper_knots_are_the_named_knot(name, ref):
    _k, dia = _knot(name)
    assert _is(_jones(dia.paths[0] + _around()), ref)


def test_slip_knot_pulls_free_but_holds_while_the_loop_is_kept():
    knot, dia = _knot('SLIP KNOT')
    path = dia.paths[0]
    assert _jones(path + _around()) == {0: 1}
    tip = max(range(len(path)), key=lambda i: path[i][0] - 40 * (path[i][1] > 30))
    assert _is(_jones(path[:tip + 1] + _around()), TREFOIL)


def test_square_knot_is_square_and_not_granny_or_thief():
    _k, dia = _knot('SQUARE KNOT')
    one, two = dia.paths
    loop = (one + [(-30, 34, 0, 0), (-30, 70, 0, 0), (90, 70, 0, 0), (90, 30, 0, 0)]
            + two[::-1] + _around())
    assert _jones(loop) == _mul(TREFOIL, _mirror(TREFOIL))
    # Each rope's two ends leave together, on its own side
    assert one[0][0] < 5 and one[-1][0] < 5 and two[0][0] > 58 and two[-1][0] > 58


def test_bowline_and_sheet_bend_are_the_same_structure():
    """A bowline is a sheet bend whose two ropes are joined to make the loop."""
    _k, bow = _knot('BOWLINE')
    _k, bend = _knot('SHEET BEND')
    path = bow.paths[0]
    bowline = _jones(path + [(-30, path[-1][1], -9, 0)] + _around(-9)[::-1][1:])
    bight, wrap = bend.paths
    joined = (wrap + [(48, -10, 0, 0), (-10, -10, 0, 0), (-10, 34, 0, 0)] + bight)
    sheet = _jones(joined + [(-30, bight[-1][1], 9, 0)] + _around(9)[::-1][1:])
    assert len(bowline) > 1
    assert bowline == _mirror(sheet)


def test_sheet_bend_short_ends_are_on_the_same_side():
    _k, dia = _knot('SHEET BEND')
    bight, wrap = dia.paths
    assert bight[-1][1] < bight[0][1] and wrap[-1][1] < wrap[0][1]


def _solid_passes(dia, box, axis):
    """Each trip across a post (axis 0) or cleat bar (axis 1)."""
    lo, hi = (box[0], box[2]) if axis == 0 else (box[1], box[3])
    mid = (lo + hi) / 2
    out = []
    path = dia.paths[0]
    for a, b in zip(path, path[1:]):
        if (a[axis] < mid) != (b[axis] < mid):
            out.append(('front' if a[2] + b[2] > 0 else 'behind',
                        1 if b[axis] > a[axis] else -1, a))
    return out


def _over_events(dia):
    """[(position, crossing, is_over)] along the first rope."""
    ev = []
    for n, (_x, _y, over, under) in enumerate(dia.crossings):
        ev += [(over[1], n, True), (under[1], n, False)]
    return sorted(ev)


def test_clove_hitch_is_two_turns_under_one_diagonal():
    knot, dia = _knot('CLOVE HITCH')
    passes = _solid_passes(dia, knot['post'], 0)
    assert [p[:2] for p in passes] == [('front', 1), ('behind', -1), ('front', 1),
                                       ('behind', -1), ('front', 1)]
    assert [e[2] for e in _over_events(dia)] == [False, True, True, False]
    # Both ends leave between the two turns
    first, last = passes[0][2][1], passes[-1][2][1]
    backs = [p[2][1] for p in passes if p[0] == 'behind']
    assert min(backs) < min(first, last) and max(first, last) < max(backs)
    # Off the post it falls apart
    assert _jones(dia.paths[0] + _around()) == {0: 1}


def test_cleat_hitch_locks_under_its_own_last_diagonal():
    knot, dia = _knot('CLEAT HITCH')
    passes = _solid_passes(dia, knot['cleat'], 1)
    assert [p[0] for p in passes] == ['behind', 'behind', 'front', 'behind',
                                      'front', 'behind', 'front']
    # Round one horn, then the other, turn about
    mid = (knot['cleat'][0] + knot['cleat'][2]) / 2
    horns = [p[2][0] > mid for p in passes if p[0] == 'behind']
    assert horns == [True, False, True, False]
    # The end rides over everything except the diagonal laid just before it
    control = [i for i, s in enumerate(dia.paths[0]) if s[3] == int(s[3])]
    last = [e for e in _over_events(dia) if e[0] > control[19]]
    assert [e[2] for e in last].count(False) == 1


def test_taut_line_has_two_wraps_inside_the_loop_and_one_outside():
    knot, dia = _knot('TAUT-LINE')
    path = dia.paths[0]
    control = [i for i, s in enumerate(path) if s[3] == int(s[3])]
    line_end = control[2]                     # standing line ends at the post
    hits = []
    for n, (x, _y, over, under) in enumerate(dia.crossings):
        a, b = sorted((over[1], under[1]))
        if a < line_end < b:
            hits.append((b, x, over[1] == b))
    hits.sort()
    assert [h[2] for h in hits] == [True, False] * 3 + [True]
    fronts = [h[1] for h in hits if h[2]]
    assert fronts[1] < fronts[0] < fronts[3]     # two toward the post, one beyond
    assert _over_events(dia)[-1][2] is False     # and the end tucks under


def test_every_knot_is_drawn_inside_its_panel():
    from visuals import knots
    for i, k in enumerate(knots.KNOTS):
        dia = knots.diagram(i)
        for x, y in dia.pixels(dia.length):
            assert knots.Knots.ANIM_TOP <= y <= knots.Knots.ANIM_BOT, k['name']
        stops = [n for _l, n in k['steps']]
        assert stops == sorted(stops) and len(dia.control_arc) >= stops[-1]
        assert all(len(label) <= 15 for label, _n in k['steps'])


def test_knots_animation_reaches_the_finished_knot_and_starts_over():
    from visuals import knots
    v = knots.Knots(get_sim_display())
    v.reset()
    seen = set()
    for _ in range(60 * 40):
        v.update(1 / 60)
        seen.add(v.frame)
    assert seen == set(range(len(knots.KNOTS[0]['steps'])))


# ── LANGUAGE ────────────────────────────────────────────────────────

def test_cyrillic_letters_are_distinct():
    from visuals import language
    drawn = {}
    for key, glyph in language._cy.items():
        if key == 'r':          # Р and р share a shape
            continue
        shape = frozenset(glyph)
        assert shape not in drawn, (key, drawn.get(shape))
        drawn[shape] = key
    # й is и with a breve above it
    extra = set(language._cy['j']) - set(language._cy['i'])
    assert set(language._cy['i']) < set(language._cy['j'])
    assert all(y < 0 for _, y in extra)


def test_greeting_glyphs_fit_the_panel():
    from visuals import language
    for g in language.GREETINGS:
        for key in ('name_glyph', 'hello_glyph'):
            pts = g[key]
            if pts:
                xs = [x for x, _ in pts]
                assert max(xs) - min(xs) + 1 <= 64, (g['lang'], key)


# ── FLAVORS ─────────────────────────────────────────────────────────

def test_flavor_palettes_are_measured_and_fit():
    from visuals.flavors import CUISINES, PROFILE_ROWS, REGIONS
    assert len({c['name'] for c in CUISINES}) == len(CUISINES) == 20
    assert {c['region'] for c in CUISINES} == set(range(len(REGIONS)))
    for c in CUISINES:
        assert c['recipes'] >= 300, 'too few recipes to speak of a palette'
        assert len(c['palette']) == 5 and len(c['profile']) == len(PROFILE_ROWS)
        for name, pct in c['palette']:
            assert 0 < pct <= 100
            assert (len(name) + len(str(pct))) * 4 + 4 <= 64, (c['name'], name)
        # three flavors cannot meet more often than the rarest of them appears
        for name, pct in c['palette']:
            if name in c['trio']:
                assert c['trio_share'] <= pct, (c['name'], name)


def test_flavor_rules_read_the_recipe_wording():
    import re
    from tools.build_flavor_palettes import FLAVORS
    rules = {n: re.compile(p) for n, p, _ in FLAVORS}
    def found(line):
        return {n for n, r in rules.items() if r.search(line)}
    assert found('2 tablespoons thai red curry paste') == {'CURRY PASTE'}
    assert found('1/4 cup fish sauce') == {'FISH SAUCE'}
    assert found('3 tablespoons rice wine vinegar') == {'RICE VINEGAR'}
    assert found('4 green onions, chopped') == {'SCALLION'}
    assert found('1/2 cup peanut butter') == {'PEANUT'}
    assert found('1 cup sour cream') == {'SOUR CREAM'}
    assert found('2 cups buttermilk') == {'BUTTERMILK'}
    assert found('1 tablespoon cornstarch') == set()


def test_spice_origins_fit_the_screen():
    from visuals.spices import BLENDS
    for b in BLENDS:
        assert len(b['origin']) <= 15, b['name']


# ── BAKING, SAUCES, SPICES, PANTRY ──────────────────────────────────

def test_baking_bars_match_the_printed_ratio():
    import re
    from visuals.baking import RECIPES
    for r in RECIPES:
        printed = sorted(float(n) for n in re.findall(r'(?<!\S)[\d.]+', r['ratio']))
        bars = sorted(v for _, v, _ in r['bars'])
        assert len(printed) == len(bars), r['name']
        for p, b in zip(printed, bars):
            assert abs(p / printed[-1] - b / bars[-1]) < 0.01, (r['name'], p, b)


def test_ratios_stay_in_the_sourced_range():
    from visuals.baking import RECIPES
    parts = {r['name']: {k: v for k, v, _ in r['bars']} for r in RECIPES}
    assert parts['DETROIT']['WATER'] >= 70
    assert 50 <= parts['BAGEL']['WATER'] <= 57
    assert 55 <= parts['NEAPOLITAN']['WATER'] <= 62
    assert len(set(parts['POUND CAKE'].values())) == 1


def test_marinara_adds_something_to_tomato():
    from visuals.sauces import SAUCES
    by_name = {s['name']: s for s in SAUCES}
    base = {x.strip() for x in by_name['TOMATO']['add'].split('+')}
    added = {x.strip() for x in by_name['MARINARA']['add'].split('+')} - {''}
    assert added and not added & base


def test_ethiopia_is_not_filed_under_north_africa():
    from visuals.spices import BLENDS, REGIONS
    berbere = next(b for b in BLENDS if b['name'] == 'BERBERE')
    assert REGIONS[berbere['region']] == 'AFRICA'


# ── BUTCHER ─────────────────────────────────────────────────────────

def test_every_cut_shows_and_every_body_pixel_has_one():
    from visuals import butcher
    for animal in butcher.ANIMALS:
        body = {p for p in butcher._spans_to_pixels(animal['spans'])
                if p[1] >= animal['body_top']}
        assert set(animal['owner']) == body, animal['name']
        shown = set(animal['owner'].values())
        assert shown == set(range(len(animal['cuts']))), animal['name']


# ── SCRIPTS ─────────────────────────────────────────────────────────

def test_script_labels_can_be_drawn():
    import arcade
    from visuals.scripts import CHARACTERS
    for text in {c['origin'] for c in CHARACTERS} | {c['concept'] for c in CHARACTERS}:
        missing = [ch for ch in text if ch not in arcade._FONT_3X5 and ch != ' ']
        assert not missing, (text, missing)


def test_chinese_set_is_traditional():
    from visuals.scripts import CHARACTERS
    for c in CHARACTERS:
        if c['script'] == 'CHINESE':
            ch = chr(int(c['name'], 16))
            ch.encode('big5')       # raises for Japanese-only and simplified forms
            assert ch not in '来内国'


def test_script_presets_match_the_shown_origins():
    import ast
    import os
    from visuals.scripts import CHARACTERS
    path = os.path.join(os.path.dirname(__file__), '..', 'tools', 'extract_font_data.py')
    with open(path, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    presets = next(ast.literal_eval(n.value) for n in tree.body
                   if isinstance(n, ast.Assign)
                   and getattr(n.targets[0], 'id', '') == 'SCRIPT_PRESETS')
    for c in CHARACTERS:
        assert c['origin'] == presets[c['script']]['origin']


# ── YOGA, CALENDARS, DANCE, KNITTING ────────────────────────────────

def test_every_yoga_pose_is_used_and_flows_say_whose_order():
    from visuals import yoga
    used = {name for _, flow in yoga.FLOWS for name, _ in flow}
    assert used == set(yoga.POSES)
    texts = []
    v = yoga.Yoga(get_sim_display())
    v.reset()
    real = v.display.draw_text_small
    v.display.draw_text_small = lambda x, y, t, c: texts.append(t)
    try:
        v.draw()
    finally:
        v.display.draw_text_small = real
    assert any('OWN' in t for t in texts)


def test_chinese_year_number_matches_its_animal():
    from visuals.calendars import ZODIAC_ANIMALS, chinese_year
    # Year 1 of the sixty-year count is a Rat year
    for ce in range(1900, 2100):
        number, animal = chinese_year(ce)
        assert ZODIAC_ANIMALS[(number - 1) % 12] == animal
    assert chinese_year(2026)[1] == 'HORSE'


def test_decimal_minute_hand_turns_ten_times_as_fast():
    from visuals.calendars import decimal_time
    assert decimal_time(0.5) == (5.0, 0.0)
    h, m = decimal_time(0.525)
    assert abs(h - 5.25) < 1e-9 and abs(m - 25) < 1e-6


def test_february_2026_starts_on_sunday():
    from visuals import calendars
    v = calendars.Calendars(get_sim_display())
    v.reset()
    placed = {}
    real = v.display.draw_text_small
    v.display.draw_text_small = lambda x, y, t, c: placed.setdefault(t, x)
    try:
        v._draw_gregorian(v.display, 1.0)
    finally:
        v.display.draw_text_small = real
    assert placed['1'] == 5 and placed['7'] == 5 + 6 * 8 and placed['8'] == 5


def test_dance_data_matches_its_builder():
    import importlib.util
    import os
    from visuals.dance import DANCES
    path = os.path.join(os.path.dirname(__file__), '..', 'tools', 'build_dance_steps.py')
    spec = importlib.util.spec_from_file_location('build_dance_steps', path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert DANCES == [tool.build_dance(k) for k in tool.DANCE_ORDER]
    three = next(f for d in DANCES for f in d['figures'] if f['name'] == 'Three Step')
    assert [s['foot'] for s in three['steps']] == ['L', 'R', 'L']


def test_knitting_charts_are_all_different():
    from visuals.knitting import GRID, PATTERNS, _tile
    tiled = [_tile(p['chart'], GRID, GRID) for p in PATTERNS]
    for i, a in enumerate(tiled):
        for b in tiled[:i]:
            assert sum(x != y for ra, rb in zip(a, b) for x, y in zip(ra, rb)) > 8


def test_stock_ratios_match_the_saucier_textbook():
    from visuals.pantry import ITEMS
    parts = {i['name']: [p[1] for p in i['parts']] for i in ITEMS}
    assert parts['CHICKEN STOCK'] == parts['BROWN BEEF'] == [8, 12, 1]
    assert parts['FISH FUMET'] == [10, 14, 1.5, 1]
