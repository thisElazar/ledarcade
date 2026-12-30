"""Facts and invariants behind the music, machine and road visuals."""
import math
import random
import re

import pytest

import _harness

from visuals import antikythera, astrolabe, chordchart, curta, gramophone  # noqa: E402
from visuals import grandfather, gutenberg, gyroscope, highway, interchange  # noqa: E402
from visuals import intersection, jacquard, latindna, latingrooves, orrery  # noqa: E402
from visuals import metronome, rudiments, scales, signs, singer, theremin, turingmachine  # noqa: E402
from visuals import turntable, watchgears  # noqa: E402

NOTES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']


def make(cls):
    v = cls(_harness.get_sim_display())
    v.reset()
    return v


def run(v, seconds, dt=1 / 60):
    for _ in range(round(seconds / dt)):
        v.update(dt)


# ── TURING MACHINE ───────────────────────────────────────────────────

def program(name):
    return next(p for p in turingmachine.PROGRAMS if p[0] == name)


def test_binary_counter_counts():
    _, _, rules, start = program("BINARY CTR")
    tape, head, state = start()
    counts = [0]
    for _ in range(3000):
        write, move, state = rules[(state, tape.get(head, 0))]
        tape[head] = write
        head += move
        if state == 'A' and head == 0:      # back on the ones digit
            counts.append(sum(1 << -p for p, s in tape.items() if p <= 0 and s == 1))
    assert len(counts) > 200
    assert counts == list(range(len(counts)))


@pytest.mark.parametrize("name", ["BB-3", "BB-4"])
def test_busy_beaver_text_matches_its_table(name):
    _, desc, rules, start = program(name)
    tape, head, state = start()
    steps = 0
    while (state, tape.get(head, 0)) in rules:
        write, move, state = rules[(state, tape.get(head, 0))]
        tape[head] = write
        head += move
        steps += 1
        assert steps < 1000
    ones = sum(1 for s in tape.values() if s)
    assert [int(n) for n in re.findall(r"\d+", desc)][-2:] == [ones, steps]


# ── LATIN DNA / LATIN GROOVES ────────────────────────────────────────

def onsets(grid):
    return [i for i, on in enumerate(grid) if on]


def dna(name):
    return next(p['grid'] for p in latindna.PATTERNS if p['name'] == name)


def test_latin_timelines():
    assert onsets(dna('BEMBE BELL')) == [0, 2, 4, 5, 7, 9, 11]
    assert onsets(dna('BOSSA NOVA CLAVE')) == [0, 3, 6, 10, 13]
    habanera = next(p for p in latindna.PATTERNS if 'HABANERA' in p['name'])
    assert onsets(habanera['grid'][:8]) == [0, 3, 4, 6]
    # The habanera is the tresillo plus the backbeat
    tresillo = next(p for p in latindna.PATTERNS if 'TRESILLO' in p['name'])
    assert set(onsets(tresillo['grid'][:8])) | {4} == {0, 3, 4, 6}


def test_grooves_use_the_same_timelines():
    rows = [g for pats in latingrooves.PATTERNS.values() for g in pats.values()]
    for name in ('BEMBE BELL', 'BOSSA NOVA CLAVE', 'CASCARA'):
        assert dna(name) in rows
    assert all(len(g) == 12 for g in latingrooves.PATTERNS['Bembe'].values())


def lane(genre, row):
    return onsets(latingrooves.PATTERNS[genre][row])


def test_groove_parts_match_their_printed_notation():
    bell, slap, opens, timbal, bass = 1, 2, 3, 4, 6
    # Bell patterns are printed over 2-3 clave; the 3-2 grooves turn them a bar
    def turned(steps):
        return sorted((s + 8) % 16 for s in steps)
    assert lane('Salsa', bell) == turned([0, 2, 4, 6, 7, 8, 10, 11, 12, 14, 15])
    assert lane('Mambo', bell) == turned([0, 2, 4, 5, 7, 9, 10, 11, 13, 15])
    assert lane('Mozambique', bell) == [0, 2, 4, 6, 7, 9, 10, 11, 12, 14, 15]
    assert lane('Songo', timbal) == [2, 5, 7, 9, 10, 13, 15]
    for genre in ('Salsa', 'Mambo'):
        assert lane(genre, slap) == [2, 10]
        assert lane(genre, opens) == [6, 14, 15]
        assert lane(genre, bass) == [3, 6, 11, 14]      # bombo and ponche
    # Bossa surdo: beats 1 and 3, each led in by an eighth
    assert lane('Bossa Nova', bass) == [0, 3, 4, 7, 8, 11, 12, 15]
    assert lane('Samba', bell) == [0, 3, 4, 7, 8, 10, 12, 15]
    assert lane('Merengue', timbal) == [0, 3, 4, 6, 8, 10, 12, 13, 14, 15]


def test_metronome_keeps_to_a_real_metronomes_range():
    v = make(metronome.Metronome)
    keys = type('I', (), {'__getattr__': lambda self, n: n == self.on})
    for on, limit in (('right_pressed', 208), ('up_pressed', 208),
                      ('left_pressed', 40), ('down_pressed', 40)):
        inp = keys()
        inp.on = on
        for _ in range(300):
            v.handle_input(inp)
        assert v.bpm == limit


def test_two_bar_clave_lasts_two_bars():
    v = make(latingrooves.LatinGrooves)
    name = next(g for g in latingrooves.GENRE_NAMES if g.startswith('Cha'))
    v.__dict__.update({k: latingrooves.GENRE_NAMES.index(name)
                       for k in v.__dict__ if k in ('genre_index', 'genre_idx', 'pattern_idx')})
    v._load_pattern()
    v.bpm = 120
    assert v.cols * v._step_interval() == pytest.approx(8 * 60 / 120)


# ── RUDIMENTS ────────────────────────────────────────────────────────

def rudiment(text):
    return next(r for r in rudiments.RUDIMENTS
                if text in ' '.join(str(x) for x in r.values()).upper())


def notes_of(rud):
    return next(v for v in rud.values() if isinstance(v, list))


def test_rudiments():
    assert len(rudiments.RUDIMENTS) == 40
    for rud in rudiments.RUDIMENTS:
        assert all(hand in 'RL' and length > 0 for hand, _, length in notes_of(rud))
    buzz = notes_of(rudiment('MULTIPLE BOUNCE'))
    double = notes_of(rudiment('DOUBLE STROKE OPEN'))
    assert [t for _, t, _ in buzz] != [t for _, t, _ in double]
    # Two of every four notes in a pataflafla are flams: the first and last
    pata = notes_of(rudiment('PATAFLAFLA'))
    flams = [t in (rudiments.FN, rudiments.FA) for _, t, _ in pata]
    assert flams == [True, False, False, True] * (len(pata) // 4)


# ── CHORD CHART ──────────────────────────────────────────────────────

CHORD_TONES = {
    'major': (0, 4, 7), 'minor': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11),
    'm7': (0, 3, 7, 10), 'dim': (0, 3, 6), 'aug': (0, 4, 8), 'sus2': (0, 2, 7),
    'sus4': (0, 5, 7), 'add9': (0, 2, 4, 7), 'dim7': (0, 3, 6, 9), '6': (0, 4, 7, 9),
    'm6': (0, 3, 7, 9), '9': (0, 2, 4, 7, 10), 'm9': (0, 2, 3, 7, 10),
}


@pytest.mark.parametrize("db,tuning", [
    (chordchart.GUITAR_CHORDS, (4, 9, 2, 7, 11, 4)),
    (chordchart.UKULELE_CHORDS, (7, 0, 4, 9))], ids=["guitar", "ukulele"])
def test_voicings_hold_only_chord_tones(db, tuning):
    for (root, suffix), voicings in db.items():
        r = NOTES.index(root)
        allowed = {(r + i) % 12 for i in CHORD_TONES[suffix]}
        optional = {r, (r + 7) % 12}      # root and fifth are often left out
        assert voicings
        for frets, _fingers, base, _barres in voicings:
            heard = {(t + (f + base - 1 if f > 0 else 0)) % 12
                     for t, f in zip(tuning, frets) if f >= 0}
            assert heard <= allowed, (root, suffix, frets)
            assert allowed - optional <= heard, (root, suffix, frets)


def test_minor_labels_cannot_be_read_as_major():
    labels = chordchart.SUFFIX_DISPLAY
    drawn = [labels[s].upper() for s in chordchart.SUFFIXES]
    assert len(set(drawn)) == len(drawn)
    for suffix in ('minor', 'm7', 'm6', 'm9'):
        assert labels[suffix].upper().startswith('MIN')


# ── SCALES ───────────────────────────────────────────────────────────

def scale(name):
    return next(s for s in scales.SCALES if s['name'] == name)


def test_raised_fourths_are_called_raised():
    for name in ('LYDIAN', 'HUNGARIAN', 'WHOLE TONE'):
        assert scales.degree_label(scale(name), 6) == '#4'
    for name in ('BLUES', 'LOCRIAN'):
        assert scales.degree_label(scale(name), 6) == 'b5'


def test_scale_spelling():
    assert scales.spell_scale(6, scale('MAJOR')) == ['F#', 'G#', 'A#', 'B', 'C#', 'D#', 'E#']
    assert scales.spell_scale(1, scale('MAJOR')) == ['Db', 'Eb', 'F', 'Gb', 'Ab', 'Bb', 'C']
    shift = {'': 0, '#': 1, 'b': -1, 'x': 2, 'bb': -2}
    for s in scales.SCALES:
        for root in range(12):
            names = scales.spell_scale(root, s)
            for name, iv in zip(names, s['intervals']):
                pc = NOTES.index(name[0]) + shift[name[1:]]
                assert (pc - root - iv) % 12 == 0, (s['name'], root, names)
                assert len(name) <= 2
            if len(names) == 7:
                assert len({n[0] for n in names}) == 7


# ── ASTROLABE / ANTIKYTHERA / ORRERY ─────────────────────────────────

def test_star_map_is_stereographic():
    deg = math.radians
    x, y = astrolabe.project(0, deg(90))
    assert math.hypot(x, y) < 1e-9                       # pole at the centre
    cap = math.hypot(*astrolabe.project(1, -astrolabe.OBLIQUITY))
    can = math.hypot(*astrolabe.project(1, astrolabe.OBLIQUITY))
    assert cap == pytest.approx(astrolabe.RETE_RADIUS)   # rim is Capricorn
    assert cap * can == pytest.approx(astrolabe.EQUATOR_RADIUS ** 2)
    # Altitude circles come out as true circles centred on the meridian
    pts = [astrolabe.project(*astrolabe.horizon_to_equator(deg(30), deg(a)))
           for a in range(0, 360, 15)]
    phi, alt = astrolabe.LATITUDE, deg(30)
    k = astrolabe.EQUATOR_RADIUS / (math.sin(phi) + math.sin(alt))
    for x, y in pts:
        assert math.hypot(x, y + k * math.cos(phi)) == pytest.approx(k * math.cos(alt))


def test_rete_star_distances_from_the_pole():
    stars = {s['name']: s for s in astrolabe.RETE_STARS}
    # Far-northern stars sit nearest the pole, Sirius nearest the rim
    r = {n: math.hypot(*astrolabe.project(0, math.radians(s['dec']))) for n, s in stars.items()}
    assert min(r, key=r.get) == 'Capella' and max(r, key=r.get) == 'Sirius'
    assert max(r.values()) < astrolabe.RETE_RADIUS
    # The rete turns clockwise, so a star goes from the meridian to the right
    assert astrolabe.project(0.1, 0.0)[0] > 0


def test_antikythera_moon_is_sidereal():
    v = next(c for c in vars(antikythera).values()
             if isinstance(c, type) and getattr(c, 'name', '') == 'ANTIKYTHERA')
    a = make(v)
    s0, m0 = a.zodiac_angle, a.moon_angle
    run(a, 2)
    assert (a.moon_angle - m0) * 19 == pytest.approx((a.zodiac_angle - s0) * 254, rel=1e-6)
    assert antikythera.MOON_RATIO == pytest.approx(64 / 38 * 48 / 24 * 127 / 32)


def test_orrery_gears_mesh():
    v = make(orrery.Orrery)
    for _ in range(5):
        run(v, 0.3)
        for i in range(len(orrery.GEARS) - 1):
            n0, n1 = orrery.GEARS[i]['teeth'], orrery.GEARS[i + 1]['teeth']
            here = -v.gear_angles[i] * n0 / (2 * math.pi)
            there = (math.pi - v.gear_angles[i + 1]) * n1 / (2 * math.pi)
            off = (here + there) % 1.0      # 0: a tooth faces a gap
            assert min(off, 1 - off) < 1e-6


# ── MACHINES ─────────────────────────────────────────────────────────

def test_jacquard_reads_one_card_per_row():
    assert all(len(card) == jacquard.HOLES_PER_CARD for card in jacquard.CARDS)
    v = make(jacquard.Jacquard)
    rate = jacquard.SPEED_RPS[v.speed_level - 1]
    seen = []
    for _ in range(len(jacquard.CARDS)):
        seen.append(jacquard.CARDS[v.card_idx])
        run(v, 1 / rate, dt=1 / rate / 50)
    assert seen == jacquard.CARDS
    assert v.cards_read in (len(seen) - 1, len(seen))


def test_curta_adds_the_set_number_each_turn():
    v = make(curta.Curta)
    v.crank_angle = 2 * math.pi * 5 + 1e-6
    v.update(0)
    assert v.counter_value == 5 * curta.SETTING
    # Each digit gear picks up as many teeth per turn as its slider shows
    for i in range(curta.NUM_DIGITS):
        v.crank_angle = 40.0
        before = v._gear_steps(i)
        v.crank_angle += 2 * math.pi
        assert v._gear_steps(i) - before == pytest.approx(curta.SETTING // 10 ** i % 10)


def test_gyroscope_readout_follows_the_real_rate():
    v = make(gyroscope.Gyroscope)
    slow = v._precession_rate()
    v.spin_rate *= 2
    assert v._precession_rate() == pytest.approx(slow / 2)
    before = v.precession_angle
    v.update(0.5)
    assert v.precession_angle - before == pytest.approx(slow / 4)


def test_watch_minute_hand_rides_the_center_wheel():
    v = make(watchgears.WatchGears)
    r0, e0 = v.rotations[1], v.rotations[4]
    run(v, 1)
    assert v.minute_angle > 0
    assert v.minute_angle == pytest.approx(v.rotations[1] - r0)
    assert v.hour_angle == pytest.approx(v.minute_angle / 12)
    teeth = abs(v.rotations[4] - e0) / (2 * math.pi) * watchgears.GEARS[4]['teeth']
    assert v.balance_phase / (2 * math.pi) == pytest.approx(teeth)


def test_escape_wheel_moves_one_tooth_per_full_swing():
    v = make(grandfather.GrandfatherClock)
    run(v, 60)
    assert v.total_ticks >= 25
    teeth = v.escape_target / (2 * math.pi) * v.ESCAPE_TEETH
    assert teeth == pytest.approx(v.total_ticks / 2)


def test_sewing_hook_turns_twice_and_catches_once_per_stitch():
    v = make(singer.Singer)
    v.speed_level = 1
    dt = 1 / 240
    turned, catches, last = 0.0, 0, v.last_catch
    prev = None
    while v.stitch_count < 3:
        v.update(dt)
        if prev is not None:
            turned += (v.hook_angle - prev) % (2 * math.pi)
        prev = v.hook_angle
        if v.last_catch != last:
            catches, last = catches + 1, v.last_catch
            rising = v._get_needle_tip_y()[0]
            v.theta += 0.01
            assert v._get_needle_tip_y()[0] < rising
            v.theta -= 0.01
    assert catches == 3
    assert turned / (2 * math.pi) == pytest.approx(6, abs=0.1)


def test_theremin_is_quieter_near_the_loop():
    v = make(theremin.Theremin)
    v.user_mode = True
    v.volume_hand_y = 30.0
    v.volume_hand_x = 12.0
    near = v._get_amplitude()
    v.volume_hand_x = 24.0
    assert near < v._get_amplitude()


def test_record_speeds():
    assert 78 in gramophone.RPM_OPTIONS
    assert min(gramophone.RPM_OPTIONS) >= 70        # no microgroove speeds
    v = make(turntable.Turntable)
    v.update(1.8)                                   # one turn at 33 1/3
    assert math.cos(v.angle) == pytest.approx(1.0)


def test_press_type_is_in_view_while_it_is_inked():
    assert gutenberg.BED_HOME_X + gutenberg.BED_WIDTH > 8


# ── ROADS ────────────────────────────────────────────────────────────

def test_highway_cars_change_lanes_without_sharing_a_cell():
    random.seed(4)
    v = make(highway.Highway)
    drifts = 0
    for _ in range(200):
        v._step()
        for lanes in vars(v).values():
            if (isinstance(lanes, list) and lanes and isinstance(lanes[0], list)
                    and lanes[0] and isinstance(lanes[0][0], list)):
                for lane in lanes:
                    cells = [car[0] for car in lane]
                    assert len(cells) == len(set(cells))
                    drifts += sum(1 for car in lane if car[2])
    assert drifts > 0


def interchange_of(kind):
    v = make(interchange.Interchange)
    v.type_index = kind
    v._build()
    return v


@pytest.mark.parametrize("kind", [0, 1, 2])
def test_interchange_paths_run_from_edge_to_edge(kind):
    v = interchange_of(kind)
    ends = {'NB': (1, -1), 'SB': (1, 1), 'EB': (0, 1), 'WB': (0, -1)}
    size = 64
    assert len(v.paths) == 12       # four throughs, four rights, four lefts
    for key, path in v.paths.items():
        a, b = key.split('_')
        for name, (x, y), entering in ((a, path[0], True),
                                       (a if b == 'thru' else b, path[-1], False)):
            axis, sign = ends[name]
            coord = (x, y)[axis]
            at_far_edge = (sign > 0) != entering
            assert coord >= size - 1 if at_far_edge else coord <= 0, (key, name)
        gaps = [math.dist(p, q) for p, q in zip(path, path[1:])]
        assert max(gaps) < 3, key


def test_diamond_ramps_wait_at_signals_but_the_highway_does_not():
    v = interchange_of(1)
    assert not v.stops['NB_thru'] and not v.stops['SB_thru']
    for key in ('NB_WB', 'NB_EB', 'SB_EB', 'SB_WB', 'EB_thru', 'WB_thru'):
        assert v.stops[key], key
    line, wants = v.stops['NB_WB'][0]
    car = {'key': 'NB_WB', 'progress': line + 0.5}
    held = []
    for i, phase in enumerate(v.SIGNAL_PHASES):
        v.time = (i + 0.5) * v.SIGNAL_TIME
        held.append(v._at_red(car))
        assert held[-1] == (phase != wants)
    assert not interchange_of(0).stops and not interchange_of(2).stops


def test_turbine_left_turns_sweep_round_the_centre():
    v = interchange_of(2)
    for key in ('NB_WB', 'EB_NB', 'SB_EB', 'WB_SB'):
        near = [(x - 32, y - 32) for x, y in v.paths[key] if math.hypot(x - 32, y - 32) < 25]
        turn = 0.0
        for (x0, y0), (x1, y1) in zip(near, near[1:]):
            turn += math.atan2(x0 * y1 - y0 * x1, x0 * x1 + y0 * y1)
        assert turn < -math.pi / 2, key           # always the same way round
        assert min(math.hypot(x, y) for x, y in near) > 5, key


def test_protected_lefts_have_their_own_phase():
    random.seed(2)
    v = make(intersection.Intersection)
    plain = len(v.phases)
    v.protected_lefts = True
    v._build_phases()
    assert len(v.phases) > plain
    t = 0.0
    while t < v.total_cycle:
        v.phase_timer = t
        n = v._get_signal(intersection.DIR_N)
        nl = v._get_signal(intersection.DIR_N, left=True)
        e = v._get_signal(intersection.DIR_E)
        el = v._get_signal(intersection.DIR_E, left=True)
        moving = [s for s in (n, nl, e, el) if s != intersection.SIG_RED]
        assert len(moving) <= 1
        t += 0.05
    v.phase_timer = 0.0
    turned = 0
    for _ in range(60 * 40):
        waiting = [c for c in v.cars if c['left']]
        v.update(1 / 60)
        turned += sum(1 for c in waiting if not c['left'])
    assert turned > 10
    assert len(v.cars) < 60


# ── SIGNS ────────────────────────────────────────────────────────────

def test_sign_count_and_labels():
    stems = [stem for _, _, stem in signs.SIGN_MANIFEST]
    assert 'et_stop' not in stems and 'kr_yield' not in stems
    assert len(stems) == len(set(stems))
    count = int(re.search(r"(\d+) signs", signs.Signs.GUIDE['desc']).group(1))
    assert count == len(stems)
    from assets.signs.manifest import SIGN_MANIFEST as built
    assert sorted(map(tuple, built)) == sorted(map(tuple, signs.SIGN_MANIFEST))


def test_accents_follow_the_pas_sheet():
    """Read off the notation at pas.org: which strokes carry an accent."""
    from visuals.rudiments import ACCENTS
    for name, hits in {'SINGLE STROKE FOUR': set(), 'SINGLE STROKE SEVEN': set(),
                       'PATAFLAFLA': {0, 3, 4, 7}, 'SWISS ARMY TRIPLET': {0, 3}}.items():
        notes = notes_of(rudiment(name))
        assert {i for i, n in enumerate(notes) if n[1] in ACCENTS} == hits, name


def test_drum_patterns_follow_their_printed_sources():
    from visuals import drummachine as dm, latingrooves as lg
    on = lambda row: [i for i, x in enumerate(row) if x]
    P = dm.PATTERNS
    assert on(P['Punk'][0]) == [0, 4, 5, 8, 12, 13] and on(P['Punk'][1]) == [2, 6, 10, 14]
    assert on(P['Funk'][0]) == [0, 2, 10] and on(P['Boom Bap'][0]) == [0, 6, 10]
    # Llamador on every offbeat; low drum on 1 and 9
    assert on(lg.PATTERNS['Cumbia'][2]) == [2, 6, 10, 14] and on(lg.PATTERNS['Cumbia'][6]) == [0, 8]
    # Havana style: middle drum answers the clave, low drum opens on beat 4
    assert on(lg.PATTERNS['Guaguanco'][2]) == [8, 11] and on(lg.PATTERNS['Guaguanco'][3]) == [6, 14]


def test_scale_subtitles_fit_the_screen():
    from visuals import scales
    assert all(len(s.get('subtitle', '')) <= 15 for s in scales.SCALES)
