"""
Vertex and edge data for 35 polyhedra across 4 families.
Each builder returns (verts, edges, nV, nE, nF).
"""

import math

PHI = (1 + math.sqrt(5)) / 2
IP = 1 / PHI  # 1/phi = phi - 1


def _normalize(verts):
    """Normalize vertices to lie on unit sphere."""
    result = []
    for v in verts:
        length = math.sqrt(sum(c * c for c in v))
        if length > 0:
            result.append(tuple(c / length for c in v))
        else:
            result.append(v)
    return result


def _scale_to_unit(verts):
    """Scale all vertices so max radius is 1 (preserves relative radii)."""
    max_r = max(math.sqrt(sum(c * c for c in v)) for v in verts)
    if max_r > 0:
        return [tuple(c / max_r for c in v) for v in verts]
    return verts


def _dedup(verts, tol=1e-6):
    """Remove duplicate vertices."""
    unique = []
    for v in verts:
        found = False
        for u in unique:
            if all(abs(a - b) < tol for a, b in zip(v, u)):
                found = True
                break
        if not found:
            unique.append(v)
    return unique


def _edges_by_dist(verts, threshold):
    """Build edges by connecting vertices within threshold distance."""
    edges = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if dist < threshold:
                edges.append((i, j))
    return edges


def _edges_by_count(verts, target):
    """Take the target shortest edges. Works for any vertex construction."""
    pairs = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            pairs.append((dist, i, j))
    pairs.sort()
    return [(i, j) for _, i, j in pairs[:target]]


def _all_sign_perms(base):
    """All sign permutations of (a,b,c): up to 8 variants."""
    results = set()
    a, b, c = base
    for sa in (1, -1):
        for sb in (1, -1):
            for sc in (1, -1):
                results.add((sa * a, sb * b, sc * c))
    return list(results)


def _all_coord_perms(base):
    """All coordinate permutations of (a,b,c): up to 6 variants."""
    a, b, c = base
    return list({(a, b, c), (a, c, b), (b, a, c), (b, c, a), (c, a, b), (c, b, a)})


def _all_perms(base):
    """All sign AND coordinate permutations: up to 48 variants."""
    results = set()
    for cp in _all_coord_perms(base):
        for sp in _all_sign_perms(cp):
            results.add(sp)
    return list(results)


def _even_perms(base):
    """Even (cyclic) permutations of coordinates with all sign changes."""
    a, b, c = base
    results = set()
    for perm in [(a, b, c), (b, c, a), (c, a, b)]:
        for sp in _all_sign_perms(perm):
            results.add(sp)
    return list(results)


def _even_sign_all_perms(base):
    """All coordinate permutations with even number of negative signs."""
    results = set()
    for perm in _all_coord_perms(base):
        a, b, c = perm
        for sa in (1, -1):
            for sb in (1, -1):
                for sc in (1, -1):
                    if (sa < 0) + (sb < 0) + (sc < 0) in (0, 2):
                        results.add((sa * a, sb * b, sc * c))
    return list(results)


def _icosa_verts():
    """12 icosahedron vertices (unnormalized)."""
    p = PHI
    verts = []
    for s1 in (-1, 1):
        for s2 in (-p, p):
            verts.append((0, s1, s2))
            verts.append((s1, s2, 0))
            verts.append((s2, 0, s1))
    return verts


def _dodeca_verts():
    """20 dodecahedron vertices (unnormalized)."""
    p, ip = PHI, IP
    verts = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                verts.append((x, y, z))
    for x in (-ip, ip):
        for z in (-p, p):
            verts.append((x, 0, z))
    for y in (-ip, ip):
        for x2 in (-p, p):
            verts.append((x2, y, 0))
    for z in (-ip, ip):
        for y2 in (-p, p):
            verts.append((0, y2, z))
    return verts


# ─── PLATONIC ──────────────────────────────────────────────────────────

def _tetrahedron():
    verts = [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]
    verts = _normalize(verts)
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    return verts, edges, 4, 6, 4


def _cube():
    verts = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    verts = _normalize(verts)
    edges = [
        (0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3),
        (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7),
    ]
    return verts, edges, 8, 12, 6


def _octahedron():
    verts = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    edges = [
        (0, 2), (0, 3), (0, 4), (0, 5),
        (1, 2), (1, 3), (1, 4), (1, 5),
        (2, 4), (2, 5), (3, 4), (3, 5),
    ]
    return verts, edges, 6, 12, 8


def _dodecahedron():
    verts = _normalize(_dodeca_verts())
    edges = _edges_by_dist(verts, 0.8)
    return verts, edges, 20, 30, 12


def _icosahedron():
    verts = _normalize(_icosa_verts())
    edges = _edges_by_dist(verts, 1.2)
    return verts, edges, 12, 30, 20


# ─── ARCHIMEDEAN ───────────────────────────────────────────────────────

def _truncated_tetrahedron():
    # All permutations of (3,1,1) with even number of negative signs
    verts = _dedup(_even_sign_all_perms((3, 1, 1)))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 18)
    return verts, edges, 12, 18, 8


def _cuboctahedron():
    verts = _dedup(_all_perms((0, 1, 1)))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 24)
    return verts, edges, 12, 24, 14


def _truncated_cube():
    xi = math.sqrt(2) - 1
    verts = _dedup(_all_perms((xi, 1, 1)))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 36)
    return verts, edges, 24, 36, 14


def _truncated_octahedron():
    verts = _dedup(_all_perms((0, 1, 2)))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 36)
    return verts, edges, 24, 36, 14


def _rhombicuboctahedron():
    verts = _dedup(_all_perms((1, 1, 1 + math.sqrt(2))))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 48)
    return verts, edges, 24, 48, 26


def _truncated_cuboctahedron():
    verts = _dedup(_all_perms((1, 1 + math.sqrt(2), 1 + 2 * math.sqrt(2))))
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 72)
    return verts, edges, 48, 72, 26


def _snub_cube():
    # Tribonacci constant: t^3 = t^2 + t + 1
    t = 1.8392867552141612
    # (±1, ±1/t, ±t): cyclic permutations with an even number of plus signs,
    # the other three permutations with an odd number. One chirality.
    a, b, c = 1.0, 1 / t, t
    verts = []
    for parity, perms in (
        (0, [(a, b, c), (b, c, a), (c, a, b)]),
        (1, [(a, c, b), (c, b, a), (b, a, c)]),
    ):
        for perm in perms:
            for v in _all_sign_perms(perm):
                if sum(x > 0 for x in v) % 2 == parity:
                    verts.append(v)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 60)
    return verts, edges, 24, 60, 38


def _icosidodecahedron():
    p = PHI
    verts = [(0, 0, p), (0, 0, -p), (0, p, 0), (0, -p, 0), (p, 0, 0), (-p, 0, 0)]
    hp = PHI / 2
    hp2 = PHI * PHI / 2
    verts += _even_perms((0.5, hp, hp2))
    verts = _dedup(verts)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 60)
    return verts, edges, 30, 60, 32


def _truncated_dodecahedron():
    p = PHI
    p2 = p * p
    bases = [(0, IP, 2 + p), (IP, p, 2 * p), (p, 2, p2)]
    verts = []
    for b in bases:
        verts += _even_perms(b)
    verts = _dedup(verts)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 90)
    return verts, edges, 60, 90, 32


def _truncated_icosahedron():
    p = PHI
    bases = [(0, 1, 3 * p), (2, 1 + 2 * p, p), (1, 2 + p, 2 * p)]
    verts = []
    for b in bases:
        verts += _even_perms(b)
    verts = _dedup(verts)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 90)
    return verts, edges, 60, 90, 32


def _rhombicosidodecahedron():
    p = PHI
    p2 = p * p
    p3 = p2 * p
    bases = [(1, 1, p3), (p2, p, 2 * p), (2 + p, 0, p2)]
    verts = []
    for b in bases:
        verts += _even_perms(b)
    verts = _dedup(verts)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 120)
    return verts, edges, 60, 120, 62


def _truncated_icosidodecahedron():
    p = PHI
    bases = [
        (IP, IP, 3 + p),
        (2 * IP, p, 1 + 2 * p),
        (IP, p * p, 3 * p - 1),
        (2 * p - 1, 2, 2 + p),
        (p, 3, 2 * p),
    ]
    verts = []
    for b in bases:
        verts += _even_perms(b)
    verts = _dedup(verts)
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 180)
    return verts, edges, 120, 180, 62


def _snub_dodecahedron():
    # The 60 icosahedral rotations of one seed point on the unit sphere.
    seed = _snub_dodecahedron_seed()
    verts = [tuple(sum(row[k] * seed[k] for k in range(3)) for row in rot)
             for rot in _icosahedral_rotations()]
    verts = _normalize(verts)
    edges = _edges_by_count(verts, 150)
    return verts, edges, 60, 150, 92


def _snub_dodecahedron_seed():
    """Point moved the same distance by neighbouring 5-, 3- and 2-fold turns.

    A turn by angle w about unit axis n moves p by 2 sin(w/2) sqrt(1 - (p.n)^2),
    so an edge length fixes the three dot products p.n and hence p. Bisect on
    the edge length until p lands on the unit sphere.
    """
    a5 = _normalize([(0, 1, PHI)])[0]
    a3 = _normalize([(PHI, 0, 1 + 2 * PHI)])[0]
    a2 = (0, 0, 1)

    def point(edge):
        d5, d3, d2 = (math.sqrt(1 - (edge / 2 / math.sin(math.pi / n)) ** 2)
                      for n in (5, 3, 2))
        # Solve p.a5 = d5, p.a3 = d3, p.a2 = d2 (a5 has no x, a3 no y)
        z = d2 / a2[2]
        return ((d3 - z * a3[2]) / a3[0], (d5 - z * a5[2]) / a5[1], z)

    lo, hi = 0.1, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if sum(c * c for c in point(mid)) > 1:
            lo = mid
        else:
            hi = mid
    return point(lo)


def _icosahedral_rotations():
    """Generate the 60 rotation matrices of icosahedral symmetry."""
    p = PHI
    # The 12 vertices of an icosahedron define the rotation axes
    # We build all 60 rotations from combinations of basic rotations

    def _mat_mult(a, b):
        return [
            [sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)
        ]

    def _rot_axis(axis, angle):
        """Rotation matrix around unit axis by angle."""
        x, y, z = axis
        c, s = math.cos(angle), math.sin(angle)
        t = 1 - c
        return [
            [t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c],
        ]

    identity = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]

    # Icosahedron vertices (normalized) as rotation axes
    verts = _normalize(_icosa_verts())

    # 5-fold axes through opposite vertex pairs (6 axes, 4 non-trivial rotations each = 24)
    # 3-fold axes through opposite face pairs (10 axes, 2 each = 20)
    # 2-fold axes through opposite edge midpoints (15 axes, 1 each = 15)
    # Plus identity = 60 total

    rots = [identity]
    seen = set()
    seen.add(_mat_key(identity))

    # 5-fold rotations (through vertices)
    pairs = set()
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            # Opposite vertices
            if abs(verts[i][0] + verts[j][0]) < 0.01 and \
               abs(verts[i][1] + verts[j][1]) < 0.01 and \
               abs(verts[i][2] + verts[j][2]) < 0.01:
                pairs.add((i, j))

    for i, j in pairs:
        axis = verts[i]
        for k in range(1, 5):
            rot = _rot_axis(axis, 2 * math.pi * k / 5)
            key = _mat_key(rot)
            if key not in seen:
                seen.add(key)
                rots.append(rot)

    # 3-fold rotations (through face centers)
    # Face centers of icosahedron = vertices of dodecahedron (normalized)
    dodeca = _normalize(_dodeca_verts())
    face_pairs = set()
    for i in range(len(dodeca)):
        for j in range(i + 1, len(dodeca)):
            if abs(dodeca[i][0] + dodeca[j][0]) < 0.01 and \
               abs(dodeca[i][1] + dodeca[j][1]) < 0.01 and \
               abs(dodeca[i][2] + dodeca[j][2]) < 0.01:
                face_pairs.add(i)

    for i in face_pairs:
        axis = dodeca[i]
        for k in range(1, 3):
            rot = _rot_axis(axis, 2 * math.pi * k / 3)
            key = _mat_key(rot)
            if key not in seen:
                seen.add(key)
                rots.append(rot)

    # 2-fold rotations (through edge midpoints)
    edges = _edges_by_dist(_normalize(_icosa_verts()), 1.2)
    nv = _normalize(_icosa_verts())
    for a, b in edges:
        mid_raw = tuple((nv[a][k] + nv[b][k]) / 2 for k in range(3))
        mid = _normalize([mid_raw])[0]
        # Check if we already have opposite
        rot = _rot_axis(mid, math.pi)
        key = _mat_key(rot)
        if key not in seen:
            seen.add(key)
            rots.append(rot)

    return rots


def _mat_key(m, prec=3):
    """Hashable key for a rotation matrix (rounded for dedup)."""
    return tuple(round(m[i][j], prec) for i in range(3) for j in range(3))


# ─── KEPLER-POINSOT ───────────────────────────────────────────────────

def _small_stellated_dodecahedron():
    """12 icosahedron vertices with pentagram (long-diagonal) edges."""
    verts = _normalize(_icosa_verts())
    # Connect non-adjacent vertices (2nd-nearest neighbors)
    # Each vertex should connect to 5 others at the longer distance
    # Icosahedron distances: 30 short + 30 long = C(12,2)=66 total pairs
    # Short: 30 edges (nearest), Long: 30 edges (2nd nearest), Antipodal: 6 pairs
    # The stellated dodecahedron uses the 30 long-diagonal edges
    edges = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if 1.55 < dist < 1.95:
                edges.append((i, j))
    return verts, edges, 12, 30, 12


def _great_dodecahedron():
    """12 icosahedron vertices with regular icosahedron edges (same topology)."""
    verts = _normalize(_icosa_verts())
    edges = _edges_by_dist(verts, 1.2)
    return verts, edges, 12, 30, 12


def _great_stellated_dodecahedron():
    """20 dodecahedron vertices with long-diagonal edges forming star pattern."""
    verts = _normalize(_dodeca_verts())
    # The star edges connect vertices at the 4th-nearest distance band (d≈1.868)
    # These form the characteristic intersecting star pattern
    edges = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if 1.8 < dist < 1.95:
                edges.append((i, j))
    return verts, edges, 20, 30, 12


def _great_icosahedron():
    """12 icosahedron vertices with long-diagonal edges (same as small stellated)."""
    verts = _normalize(_icosa_verts())
    edges = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if 1.55 < dist < 1.95:
                edges.append((i, j))
    return verts, edges, 12, 30, 20


# ─── CATALAN (duals of Archimedean) ───────────────────────────────────
# Catalans have vertices at multiple radii — use _scale_to_unit, not _normalize

def _polar_dual(solid):
    """Polar dual of a convex solid centred on the origin.

    Each face plane n.x = 1 becomes the vertex n; each edge becomes the edge
    joining the two faces that met along it.
    """
    verts, edges, nv, ne, nf = solid
    nbrs = [[] for _ in verts]
    for a, b in edges:
        nbrs[a].append(b)
        nbrs[b].append(a)

    faces = {}   # frozenset of vertex indices -> pole of the face plane
    for i, (x1, y1, z1) in enumerate(verts):
        for m, j in enumerate(nbrs[i]):
            for k in nbrs[i][m + 1:]:
                ux, uy, uz = verts[j][0] - x1, verts[j][1] - y1, verts[j][2] - z1
                wx, wy, wz = verts[k][0] - x1, verts[k][1] - y1, verts[k][2] - z1
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                h = nx * x1 + ny * y1 + nz * z1
                if abs(h) < 1e-9:
                    continue
                pole = (nx / h, ny / h, nz / h)
                dots = [pole[0] * x + pole[1] * y + pole[2] * z for x, y, z in verts]
                if max(dots) < 1 + 1e-6:
                    faces[frozenset(q for q, dot in enumerate(dots) if dot > 1 - 1e-6)] = pole

    face_sets = list(faces)
    dual_edges = []
    for a, b in edges:
        dual_edges.append(tuple(f for f, on in enumerate(face_sets) if a in on and b in on))
    return _scale_to_unit([faces[f] for f in face_sets]), dual_edges, nf, ne, nv


def _triakis_tetrahedron():
    return _polar_dual(_truncated_tetrahedron())


def _rhombic_dodecahedron():
    return _polar_dual(_cuboctahedron())


def _triakis_octahedron():
    return _polar_dual(_truncated_cube())


def _tetrakis_hexahedron():
    return _polar_dual(_truncated_octahedron())


def _deltoidal_icositetrahedron():
    return _polar_dual(_rhombicuboctahedron())


def _disdyakis_dodecahedron():
    return _polar_dual(_truncated_cuboctahedron())


def _pentagonal_icositetrahedron():
    return _polar_dual(_snub_cube())


def _rhombic_triacontahedron():
    return _polar_dual(_icosidodecahedron())


def _triakis_icosahedron():
    return _polar_dual(_truncated_dodecahedron())


def _pentakis_dodecahedron():
    return _polar_dual(_truncated_icosahedron())


def _deltoidal_hexecontahedron():
    return _polar_dual(_rhombicosidodecahedron())


def _disdyakis_triacontahedron():
    return _polar_dual(_truncated_icosidodecahedron())


def _pentagonal_hexecontahedron():
    return _polar_dual(_snub_dodecahedron())


# ─── FAMILY GROUPING ──────────────────────────────────────────────────

FAMILIES = [
    ('PLATONIC', [
        ('TETRA',       _tetrahedron),
        ('CUBE',        _cube),
        ('OCTA',        _octahedron),
        ('DODECA',      _dodecahedron),
        ('ICOSA',       _icosahedron),
    ]),
    ('ARCHIMEDEAN', [
        ('TRUNC TETRA', _truncated_tetrahedron),
        ('CUBOCTAHEDRN', _cuboctahedron),
        ('TRUNC CUBE',  _truncated_cube),
        ('TRUNC OCTA',  _truncated_octahedron),
        ('RHOMBICUBOCTA', _rhombicuboctahedron),
        ('TRUNC CUBOCTA', _truncated_cuboctahedron),
        ('SNUB CUBE',   _snub_cube),
        ('ICOSIDODECA', _icosidodecahedron),
        ('TRUNC DODECA', _truncated_dodecahedron),
        ('TRUNC ICOSA', _truncated_icosahedron),
        ('RHOMBICOSIDO', _rhombicosidodecahedron),
        ('TRUNC ICOSID', _truncated_icosidodecahedron),
        ('SNUB DODECA', _snub_dodecahedron),
    ]),
    ('KEPLER-POINSOT', [
        ('SM STEL DODEC', _small_stellated_dodecahedron),
        ('GREAT DODECA', _great_dodecahedron),
        ('GR STEL DODEC', _great_stellated_dodecahedron),
        ('GREAT ICOSA', _great_icosahedron),
    ]),
    ('CATALAN', [
        ('TRIAKIS TETRA', _triakis_tetrahedron),
        ('RHOMBIC DODEC', _rhombic_dodecahedron),
        ('TRIAKIS OCTA', _triakis_octahedron),
        ('TETRAKIS HEX', _tetrakis_hexahedron),
        ('DELTOID ICOSI', _deltoidal_icositetrahedron),
        ('DISDYAKIS DOD', _disdyakis_dodecahedron),
        ('PENT ICOSI',   _pentagonal_icositetrahedron),
        ('RHOMBIC TRIAC', _rhombic_triacontahedron),
        ('TRIAKIS ICOSA', _triakis_icosahedron),
        ('PENTAKIS DOD', _pentakis_dodecahedron),
        ('DELTOID HEXEC', _deltoidal_hexecontahedron),
        ('DISDYAKIS TRI', _disdyakis_triacontahedron),
        ('PENT HEXEC',   _pentagonal_hexecontahedron),
    ]),
]
