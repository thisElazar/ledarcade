"""Facts and invariants behind the maths, physics and sky visuals."""
import datetime
import math
import os
import random
import re
import statistics
import sys
from collections import Counter

import pytest

import _harness

sys.path.insert(0, os.path.join(_harness.ROOT, "tools"))

from visuals import clouds, constellations, dblpendulum, erosion, fractals  # noqa: E402
from visuals import moon, network, seismic, sorting, tessellations, weather  # noqa: E402
from visuals import solids_data  # noqa: E402


def make(cls):
    v = cls(_harness.get_sim_display())
    v.reset()
    return v


# ── SOLIDS ───────────────────────────────────────────────────────────

SOLIDS = {name: build for _, solids in solids_data.FAMILIES for name, build in solids}
FAMILY = {fam: [name for name, _ in solids] for fam, solids in solids_data.FAMILIES}
CONVEX = FAMILY["PLATONIC"] + FAMILY["ARCHIMEDEAN"] + FAMILY["CATALAN"]

# Vertex degree -> how many. The Catalan rows are the faces of the
# Archimedean solid each one is dual to.
DEGREES = {
    "SNUB CUBE": {5: 24}, "SNUB DODECA": {5: 60},
    "TRUNC ICOSA": {3: 60}, "RHOMBICUBOCTA": {4: 24},
    "TRIAKIS TETRA": {3: 4, 6: 4}, "RHOMBIC DODEC": {3: 8, 4: 6},
    "TRIAKIS OCTA": {3: 8, 8: 6}, "TETRAKIS HEX": {4: 6, 6: 8},
    "DELTOID ICOSI": {3: 8, 4: 18}, "DISDYAKIS DOD": {4: 12, 6: 8, 8: 6},
    "PENT ICOSI": {3: 32, 4: 6}, "RHOMBIC TRIAC": {3: 20, 5: 12},
    "TRIAKIS ICOSA": {3: 20, 10: 12}, "PENTAKIS DOD": {5: 12, 6: 20},
    "DELTOID HEXEC": {3: 20, 4: 30, 5: 12},
    "DISDYAKIS TRI": {4: 30, 6: 20, 10: 12}, "PENT HEXEC": {3: 80, 5: 12},
}


def degrees(verts, edges):
    deg = Counter(i for e in edges for i in e)
    return dict(Counter(deg[i] for i in range(len(verts))))


@pytest.mark.parametrize("name", list(SOLIDS))
def test_solid_counts_match_the_geometry(name):
    verts, edges, nv, ne, nf = SOLIDS[name]()
    assert (len(verts), len(set(map(frozenset, edges)))) == (nv, ne)
    if name in CONVEX:
        assert nv - ne + nf == 2


@pytest.mark.parametrize("name", list(DEGREES))
def test_solid_vertex_degrees(name):
    verts, edges, *_ = SOLIDS[name]()
    assert degrees(verts, edges) == DEGREES[name]


@pytest.mark.parametrize("name", FAMILY["PLATONIC"] + FAMILY["ARCHIMEDEAN"])
def test_uniform_solids_have_equal_edges(name):
    verts, edges, *_ = SOLIDS[name]()
    lengths = [math.dist(verts[a], verts[b]) for a, b in edges]
    assert max(lengths) - min(lengths) < 1e-6


@pytest.mark.parametrize("name", CONVEX)
def test_convex_solids_are_their_own_hull(name):
    """Every edge lies on the hull with exactly two flat faces beside it, and
    the faces number F. Holds only for a convex solid with no false edges."""
    verts, edges, nv, ne, nf = SOLIDS[name]()
    nbrs = {i: set() for i in range(nv)}
    for a, b in edges:
        nbrs[a].add(b)
        nbrs[b].add(a)
    faces = set()
    for i in range(nv):
        for j in nbrs[i]:
            for k in nbrs[i]:
                if j >= k:
                    continue
                u = [q - p for p, q in zip(verts[i], verts[j])]
                w = [q - p for p, q in zip(verts[i], verts[k])]
                n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                     u[0] * w[1] - u[1] * w[0])
                size = math.sqrt(sum(c * c for c in n))
                if size < 1e-9:
                    continue
                dots = [sum(c * p for c, p in zip(n, v)) / size for v in verts]
                h = dots[i]
                if h < 0:
                    dots, h = [-d for d in dots], -h
                if max(dots) < h + 1e-6:
                    faces.add(frozenset(m for m, d in enumerate(dots) if d > h - 1e-6))
    assert len(faces) == nf
    for a, b in edges:
        assert sum(a in f and b in f for f in faces) == 2
    assert sum(len(f) for f in faces) == 2 * ne


def test_no_two_convex_solids_are_the_same():
    def shape(name):
        verts, edges, *_ = SOLIDS[name]()
        radii = sorted(round(math.hypot(*v), 4) for v in verts)
        lengths = sorted(round(math.dist(verts[a], verts[b]), 4) for a, b in edges)
        return tuple(radii), tuple(lengths)
    assert len({shape(n) for n in CONVEX}) == len(CONVEX) == 31


# ── TESSELLATIONS ────────────────────────────────────────────────────

MODES = tessellations.MODE_NAMES


def tiling(mode):
    width, height, tiles = tessellations.BUILDERS[MODES.index(mode)]()
    owner = tessellations.rasterise(width, height, tiles, wrap=mode != "PENROSE")
    return width, height, tiles, owner


def sides(pts):
    return [math.dist(p, q) for p, q in zip(pts, pts[1:] + pts[:1])]


def angles(pts):
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        u, w = (a[0] - p[0], a[1] - p[1]), (b[0] - p[0], b[1] - p[1])
        out.append(math.degrees(math.acos((u[0] * w[0] + u[1] * w[1])
                                          / math.hypot(*u) / math.hypot(*w))))
    return out


def area(pts):
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))) / 2


@pytest.mark.parametrize("mode", MODES)
def test_tiling_covers_without_gaps_and_neighbours_differ(mode):
    width, height, tiles, owner = tiling(mode)
    assert all(t >= 0 for row in owner for t in row)
    if mode != "PENROSE":
        assert sum(area(p) for _, p in tiles) == pytest.approx(width * height)
        seen = Counter(t for row in owner for t in row)
        assert len(seen) == len(tiles)
        for t, n in seen.items():
            assert abs(n - area(tiles[t][1])) <= 8
    touching = Counter()
    for y in range(height - 1):
        for x in range(width - 1):
            for other in (owner[y][x + 1], owner[y + 1][x]):
                touching[frozenset((other, owner[y][x]))] += 1
    for pair, n in touching.items():
        # A pixel or two is only a shared corner
        if len(pair) == 2 and n > 2:
            a, b = pair
            assert tiles[a][0] != tiles[b][0]


def test_penrose_rhombs_meet_edge_to_edge():
    edges = {}
    for t, (_, pts) in enumerate(tessellations._penrose()[2]):
        for p, q in zip(pts, pts[1:] + pts[:1]):
            key = frozenset((round(x, 3), round(y, 3)) for x, y in (p, q))
            edges.setdefault(key, []).append(t)
    tiles = tessellations._penrose()[2]
    inner = [ts for ts in edges.values() if len(ts) > 1]
    assert len(inner) > 0.85 * len(edges)
    for ts in inner:
        assert len(ts) == 2
        assert tiles[ts[0]][0] != tiles[ts[1]][0]


@pytest.mark.parametrize("mode,n,angle", [("TRIANGLES", 3, 60), ("SQUARES", 4, 90), ("HEXAGONS", 6, 120)])
def test_regular_tilings_are_regular(mode, n, angle):
    for _, pts in tiling(mode)[2]:
        assert len(pts) == n
        assert max(sides(pts)) / min(sides(pts)) < 1.02
        assert all(abs(a - angle) < 1 for a in angles(pts))


def test_cairo_tiles_are_cairo_pentagons():
    for _, pts in tiling("CAIRO")[2]:
        assert len(pts) == 5
        got = sorted(angles(pts))
        assert all(abs(a - b) < 1.5 for a, b in zip(got, (90, 90, 120, 120, 120)))


def test_herringbone_bricks_run_both_ways():
    dirs = Counter()
    for _, pts in tiling("HERRINGBONE")[2]:
        w = max(x for x, _ in pts) - min(x for x, _ in pts)
        h = max(y for _, y in pts) - min(y for _, y in pts)
        assert sorted((w, h)) == [5, 15]
        dirs[w > h] += 1
    assert dirs[True] == dirs[False]


def test_penrose_rhombs():
    width, height, tiles, owner = tiling("PENROSE")
    assert sum(tessellations.PENROSE_GAMMA) == pytest.approx(0)
    seen = {t for row in owner for t in row}
    kinds = Counter()
    for t in seen:
        colour, pts = tiles[t]
        assert max(sides(pts)) - min(sides(pts)) < 1e-6
        small = round(min(angles(pts)))
        assert small in (36, 72)
        assert (colour < 3) == (small == 72)
        kinds[small] += 1
    # Thick to thin tends to the golden ratio
    assert abs(kinds[72] / kinds[36] - (1 + 5 ** 0.5) / 2) < 0.12
    # No shift maps the patch onto itself
    col = [[tiles[t][0] for t in row] for row in owner]
    for dx, dy in [(64, 0), (0, 64), (64, 64), (128, 0), (0, 128)]:
        same = sum(col[y][x] == col[y + dy][x + dx]
                   for y in range(height - dy) for x in range(width - dx))
        assert same < 0.9 * (height - dy) * (width - dx)


def test_penrose_view_stays_on_the_patch():
    v = make(tessellations.Tessellations)
    v.mode = MODES.index("PENROSE")
    for s in (-1000.0, -3.5, 0.0, 191.9, 192.0, 500.0, 12345.6):
        v.scroll_x = v.scroll_y = s
        v.draw()


# ── DBL PENDULUM ─────────────────────────────────────────────────────

def pendulum_energy(p):
    g = dblpendulum.G
    kinetic = 0.5 * p.m1 * (p.L1 * p.w1) ** 2 + 0.5 * p.m2 * (
        (p.L1 * p.w1) ** 2 + (p.L2 * p.w2) ** 2
        + 2 * p.L1 * p.L2 * p.w1 * p.w2 * math.cos(p.a1 - p.a2))
    potential = -(p.m1 + p.m2) * g * p.L1 * math.cos(p.a1) - p.m2 * g * p.L2 * math.cos(p.a2)
    return kinetic + potential


@pytest.mark.parametrize("a1,a2,m2", [(2.4, 1.6, 1.0), (1.0, 2.9, 1.0), (1.8, 0.4, 2.5)])
def test_double_pendulum_conserves_energy(a1, a2, m2):
    p = make(dblpendulum.DblPendulum)
    p.a1, p.a2, p.w1, p.w2, p.m2 = a1, a2, 0.0, 0.0, m2
    start = pendulum_energy(p)
    for _ in range(30 * 60):
        p.update(1 / 60)
        assert abs(pendulum_energy(p) - start) < 0.05


# ── FRACTALS ─────────────────────────────────────────────────────────

def test_koch_snowflake_grows_outward():
    f = make(fractals.Fractals)

    def koch_area(depth):
        corners = [(28 * math.cos(2 * math.pi * i / 3 - math.pi / 2),
                    28 * math.sin(2 * math.pi * i / 3 - math.pi / 2)) for i in range(3)]
        pts = []
        for i in range(3):
            pts += f._koch_segments(*corners[i], *corners[(i + 1) % 3], depth)[:-1]
        return area(pts)

    base = koch_area(0)
    for depth in range(1, 6):
        want = 8 / 5 - 3 / 5 * (4 / 9) ** depth
        assert koch_area(depth) / base == pytest.approx(want, rel=1e-6)


# ── EROSION ──────────────────────────────────────────────────────────

def roughness(h):
    """Mean height difference between next-door cells."""
    return statistics.fmean(abs(h[y][x] - h[y][x + 1]) for y in range(64) for x in range(63))


def test_droplets_speed_up_downhill(monkeypatch):
    v = make(erosion.Erosion)
    v.height = [[1.0 - x / 80 for x in range(64)] for _ in range(64)]
    speeds = []
    real = math.sqrt

    class Spy:
        def __getattr__(self, name):
            return getattr(math, name)

        def sqrt(self, x):
            speeds.append(x)
            return real(x)

    v._add_height = lambda *a: 0.0          # terrain held still
    monkeypatch.setattr(erosion, "math", Spy())
    v._erode_droplet(2, 32)
    # Per step: direction length, then speed squared
    squared = speeds[1::2]
    assert len(squared) > 5
    no_gravity = (1 - v.FRICTION) ** 2
    assert all(b > a * no_gravity for a, b in zip(squared, squared[1:]))


@pytest.mark.parametrize("preset", range(len(erosion.TERRAIN_PRESETS)))
@pytest.mark.parametrize("rock", [0, 2, 4])
def test_erosion_wears_terrain_down_and_stays_smooth(preset, rock):
    random.seed(7)
    v = make(erosion.Erosion)
    v.terrain_preset, v.rock_idx = preset, rock
    v._generate_terrain()
    before = [row[:] for row in v.height]
    v._run_erosion(6000)
    flat = [c for row in v.height for c in row]
    assert all(0.0 <= c <= 1.0 and math.isfinite(c) for c in flat)
    assert sum(flat) < sum(map(sum, before))          # sediment only leaves
    assert max(flat) <= max(map(max, before)) + 1e-9  # no spikes
    # Pits and spikes used to turn the whole map into a checkerboard
    assert roughness(v.height) < roughness(before) * 1.5


# ── CONSTELLATIONS ───────────────────────────────────────────────────

# Genitive endings are checked against the build tool's table; these are the
# proper names on the panel with the constellation each star lies in.
STAR_HOME = {
    "HAMAL": "ARIES", "ALDEBARAN": "TAURUS", "POLLUX": "GEMINI", "REGULUS": "LEO",
    "SPICA": "VIRGO", "ZUBENESCHAMALI": "LIBRA", "ANTARES": "SCORPIUS",
    "KAUS AUSTRALIS": "SAGITTARIUS", "DENEB ALGEDI": "CAPRICORNUS", "SADALSUUD": "AQUARIUS",
    "RIGEL": "ORION", "ALIOTH": "URSA MAJOR", "POLARIS": "URSA MINOR", "DENEB": "CYGNUS",
    "VEGA": "LYRA", "ALTAIR": "AQUILA", "SIRIUS": "CANIS MAJOR", "ENIF": "PEGASUS",
    "ALPHERATZ": "ANDROMEDA", "MIRFAK": "PERSEUS", "ELTANIN": "DRACO",
    "ALPHECCA": "CORONA BOREALIS", "GIENAH": "CORVUS", "ACRUX": "CRUX",
    "RIGIL KENTAURUS": "CENTAURUS", "PROCYON": "CANIS MINOR", "CAPELLA": "AURIGA",
    "ARNEB": "LEPUS", "PHACT": "COLUMBA", "CANOPUS": "CARINA", "NAOS": "PUPPIS",
    "ACHERNAR": "ERIDANUS", "ARCTURUS": "BOOTES", "ALPHARD": "HYDRA",
    "COR CAROLI": "CANES VENATICI", "KORNEPHOROS": "HERCULES", "RASALHAGUE": "OPHIUCHUS",
    "UNUKALHAI": "SERPENS", "ATRIA": "TRIANGULUM AUSTRALE", "ALDERAMIN": "CEPHEUS",
    "ROTANEV": "DELPHINUS", "KITALPHA": "EQUULEUS", "PEACOCK": "PAVO",
    "DENEB KAITOS": "CETUS", "FOMALHAUT": "PISCIS AUSTRINUS", "AL NAIR": "GRUS",
    "ANKAA": "PHOENIX",
}


def test_star_labels_belong_to_their_constellation():
    import build_constellations as build
    genitive = {build.META[a][0]: g for a, g in build.GENITIVE.items()}
    assert len(genitive) == len(constellations.CONSTELLATIONS) == 88
    labels = [c["bright_star"] for c in constellations.CONSTELLATIONS]
    assert len(set(labels)) == 88
    for c in constellations.CONSTELLATIONS:
        star = c["bright_star"]
        if star in STAR_HOME:
            assert STAR_HOME[star] == c["name"]
        else:
            assert re.fullmatch(r"([A-Z]+|\d+) " + genitive[c["name"]], star), star


def test_build_tool_skips_stars_borrowed_from_a_neighbour():
    import build_constellations as build
    fab = ("# comment\n   677|α_And\n   677|δ_Peg\n 107315|ε_Peg\n"
           " 53229|46_LMi\n 39953|γ2_Vel\n").encode()
    des = build.parse_designations(fab)
    stars = {677: (0, 0, 2.07), 107315: (0, 0, 2.38), 53229: (0, 0, 3.79), 39953: (0, 0, 1.75)}
    names = {677: "Alpheratz", 107315: "Enif", 39953: "Regor"}

    def label(abbrev, hips):
        return build.bright_star_label(abbrev, hips, stars, names, des)
    assert label("Peg", [677, 107315]) == "ENIF"
    assert label("And", [677]) == "ALPHERATZ"
    assert label("LMi", [53229]) == "46 LEONIS MINORIS"
    assert label("Vel", [39953]) == "GAMMA VELORUM"


# ── CLOUDS ───────────────────────────────────────────────────────────

def test_cloud_levels_and_abbreviations():
    by_abbr = {c["abbr"]: c for c in clouds.CLOUDS}
    assert set(by_abbr) == {"Ci", "Cc", "Cs", "Ac", "As", "Ns", "Sc", "St", "Cu", "Cb",
                            "len", "mam", "FG"}
    level = {"Ci": "HIGH", "Cc": "HIGH", "Cs": "HIGH", "Ac": "MID", "As": "MID", "Ns": "MID",
             "Sc": "LOW", "St": "LOW", "FG": "LOW", "Cu": "VERT", "Cb": "VERT"}
    feet = {"HIGH": "16500-45000 FT", "MID": "6500-23000 FT"}
    for abbr, band in level.items():
        cloud = by_abbr[abbr]
        assert clouds.BANDS[cloud["band"]] == band
        assert cloud["alt"] == feet.get(band, cloud["alt"])
    assert [c["num"] for c in clouds.CLOUDS] == list(range(1, 14))


# ── MOON PHASES ──────────────────────────────────────────────────────

@pytest.mark.parametrize("when,phase", [
    # Computed with PyEphem
    ("2025-01-06T23:56", 0.25), ("2025-01-13T22:26", 0.5), ("2025-01-21T20:30", 0.75),
    ("2025-01-29T12:35", 0.0), ("2029-10-14T11:08", 0.25), ("2029-10-22T09:27", 0.5),
    ("2029-10-30T11:32", 0.75), ("2029-11-06T04:24", 0.0),
])
def test_moon_phase_is_right_to_the_hour(when, phase):
    t = datetime.datetime.fromisoformat(when).replace(tzinfo=datetime.timezone.utc)
    turns = moon._phase_angle_at(t) / (2 * math.pi) - phase
    turns = (turns + 0.5) % 1 - 0.5
    assert abs(turns) * 29.53 * 24 < 1.0


# ── SEISMIC ──────────────────────────────────────────────────────────

def test_seismic_layers_are_to_scale():
    for px, km in ((seismic.R_ICB, 1221.5), (seismic.R_CMB, 3480.0), (seismic.R_670, 5701.0)):
        assert px / seismic.R_EARTH == pytest.approx(km / 6371.0, abs=0.01)


def test_s_shadow_matches_the_traced_rays():
    reach = 0.0
    for i in range(1200):
        a = math.pi / 2 + math.radians(-80 + 160 * i / 1199)
        x, y = seismic._trace_ray(32, 3, a, "S")[-1]
        if math.hypot(x - 32, y - 32) > 28.6:
            d = abs((math.degrees(math.atan2(y - 32, x - 32)) + 90 + 180) % 360 - 180)
            reach = max(reach, d)
    assert abs(reach - seismic.S_SHADOW_ONSET) < 3
    assert 100 < seismic.S_SHADOW_ONSET < 112     # about 103 in the real Earth


def test_s_shadow_is_one_arc_on_the_far_side():
    v = make(seismic.Seismic)
    v._trigger_quake()
    sx, sy = v._get_source_pos()
    for px, py in v._compute_shadow_zone():
        cos = ((sx - 32) * (px - 32) + (sy - 32) * (py - 32)) / (
            math.hypot(sx - 32, sy - 32) * math.hypot(px - 32, py - 32))
        assert math.degrees(math.acos(max(-1, min(1, cos)))) > seismic.S_SHADOW_ONSET - 3


# ── SORTING, NETWORK, WEATHER, PI ────────────────────────────────────

@pytest.mark.parametrize("name", [fn for _, fn in sorting.ALGORITHMS])
def test_every_comparison_is_reported(name):
    class Counted(int):
        seen = 0

        def _hit(op):
            def f(self, other):
                Counted.seen += 1
                return getattr(int, op)(self, other)
            return f
        __lt__, __gt__, __le__, __ge__ = map(_hit, ("__lt__", "__gt__", "__le__", "__ge__"))

    rng = random.Random(3)
    arr = [Counted(i) for i in range(64)]
    rng.shuffle(arr)
    Counted.seen = 0
    steps = Counter(s[0] for s in getattr(sorting, name)(arr))
    assert [int(a) for a in arr] == list(range(64))
    assert steps["compare"] == Counted.seen


def test_network_calls_only_full_rewiring_random():
    v = make(network.Network)
    drawn = []

    class Rec:
        def __getattr__(self, name):
            return lambda *a, **k: None

        def draw_text_small(self, x, y, text, color):
            drawn.append(text)

    v.display = Rec()

    def label(p):
        drawn.clear()
        v.rewire_p, v.overlay_timer = p, 2.0
        v.draw()
        return " ".join(drawn)
    assert "SMALL WORLD" in label(0.16)
    assert "RANDOM GRAPH" not in label(0.6)
    assert "RANDOM GRAPH" in label(1.0)


def test_rainbow_is_red_on_the_outside():
    v = make(weather.Weather)
    v.display.clear()
    v._draw_rainbow()
    column = [v.display.get_pixel(20, y) for y in range(64)]
    red = min(y for y, c in enumerate(column) if tuple(c) == (255, 0, 0))
    violet = min(y for y, c in enumerate(column) if tuple(c) == (148, 0, 211))
    assert red < violet
