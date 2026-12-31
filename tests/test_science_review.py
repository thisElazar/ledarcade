"""Facts settled in the science review, so they do not drift back."""
from visuals import ALL_VISUALS, constellations, molecule, peptides, spectroscope
import json,sys
sys.path.insert(0,'.')
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _chirality(mol, center, ranked):
    """'R' or 'S' at an atom, from its neighbours in falling priority."""
    at = [mol['atoms'][i][1:] for i in ranked[:3]]
    c = mol['atoms'][center][1:]
    a, b, d = ([p[k] - c[k] for k in range(3)] for p in at)
    cross = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    return 'S' if sum(x * y for x, y in zip(cross, d)) > 0 else 'R'


def _next_to(mol, i):
    return [b if a == i else a for a, b, _ in mol['bonds'] if i in (a, b)]


def _oxygens(mol, i):
    return sum(mol['atoms'][j][0] == 'O' for j in _next_to(mol, i))


def test_kitchen_salts_are_the_natural_mirror_image():
    by = {m['name']: m for m in molecule.MOLECULES}
    for name, top, want in (('MSG', 'N', 'S'), ('CREAM OF TARTAR', 'O', 'R'), ('ALANINE', 'N', 'S')):
        mol = by[name]
        found = []
        for i, atom in enumerate(mol['atoms']):
            near = _next_to(mol, i)
            kinds = sorted(mol['atoms'][j][0] for j in near)
            if atom[0] != 'C' or kinds != sorted(['C', 'C', 'H', top]):
                continue
            heavy = [j for j in near if mol['atoms'][j][0] == top]
            carbons = sorted((j for j in near if mol['atoms'][j][0] == 'C'), key=lambda j: -_oxygens(mol, j))
            found.append(_chirality(mol, i, heavy + carbons))
        assert found and set(found) == {want}, (name, found)


def test_hepcidin_uses_the_corrected_bridges():
    p = next(p for p in peptides.PEPTIDES if p['name'] == 'HEPCIDIN')
    assert p['disulfide'] == [(6, 22), (9, 12), (10, 18), (13, 21)]
    for a, b in p['disulfide']:
        assert sum((x - y) ** 2 for x, y in zip(p['coords'][a], p['coords'][b])) < 7.5 ** 2


def test_constellation_labels():
    by = {c['name']: c for c in constellations.CONSTELLATIONS}
    assert by['ARA']['bright_star'] == 'BETA ARAE'
    assert by['MICROSCOPIUM']['bright_star'] == 'GAMMA MICROSCOPII'
    assert {by[n]['season'] for n in ('CEPHEUS', 'LACERTA', 'EQUULEUS')} == {'AUTUMN'}


def test_corrected_spectral_lines():
    lines = {e[0]: [w for w, _ in e[3]] for e in spectroscope.ELEMENTS}
    assert 597.6 in lines['Xe'] and 568.0 in lines['N']


def test_every_science_visual_has_a_checked_source():
    with open(os.path.join(ROOT, 'tools', 'sources_ledger.json')) as f:
        entries = json.load(f)['entries']
    for c in ALL_VISUALS:
        if c.category.startswith('science'):
            claims = entries[f"visuals/{c.__module__.split('.')[-1]}.py::{c.__name__}"]['claims']
            assert claims and all(x['verdict'] for x in claims), c.__name__
