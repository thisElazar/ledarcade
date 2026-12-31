"""
Checks that the science_micro and science_bench visuals agree with the science
they show: crystal cells, molecule formulas, protein and peptide chains, decay
chains, spectra, orbitals, and labels against what the code does.
"""

import itertools
import math
import random
import re
from collections import Counter

import pytest

from tests._harness import get_sim_display
from visuals import chladni, electrons, molecule, optics, orbitals, proteins
from visuals import radioactive, spectroscope
from visuals.cell import Cell
from visuals.convection import Convection
from visuals.dna import CODON_TABLE, DNA, _SCENARIOS as DNA_SCENARIOS
from visuals.emfield import Coulomb, _SCENARIOS as COULOMB_SCENARIOS
from visuals.lattice import Lattice, _cell_vectors
from visuals.lattice_data import CRYSTALS
from visuals.matter import MatterPhases
from visuals.neurons import FAST_SPIKING, Neurons, SCENARIOS as NEURON_SCENARIOS
from visuals.peptides import PEPTIDES
from visuals.periodic import ELEMENTS, PREDICTED_FROM, Periodic
from visuals.wavetank import WaveTank


@pytest.fixture
def display():
    return get_sim_display()


def lit(display):
    return sum(1 for y in range(64) for x in range(64)
               if sum(display.get_pixel(x, y)) > 30)


def spy_text(monkeypatch, display):
    texts = []
    real = display.draw_text_small
    monkeypatch.setattr(display, 'draw_text_small',
                        lambda x, y, t, c, *a, **k: (texts.append(t),
                                                     real(x, y, t, c, *a, **k)))
    return texts


def composition(formula):
    """Atom counts of a formula, with one level of brackets."""
    formula = re.sub(r'\(([^)]*)\)(\d*)',
                     lambda m: m.group(1) * int(m.group(2) or 1), formula)
    out = Counter()
    for el, n in re.findall(r'([A-Z][a-z]?)(\d*)', formula):
        out[el] += int(n or 1)
    return out


# ── LATTICES ─────────────────────────────────────────────────────

MASS = {'H': 1.008, 'Be': 9.012, 'B': 10.81, 'C': 12.011, 'N': 14.007,
        'O': 15.999, 'F': 18.998, 'Na': 22.990, 'Mg': 24.305, 'Al': 26.982,
        'Si': 28.085, 'S': 32.06, 'Cl': 35.45, 'Ca': 40.078, 'Ti': 47.867,
        'Cr': 51.996, 'Fe': 55.845, 'Ni': 58.693, 'Cu': 63.546, 'Zn': 65.38,
        'Zr': 91.224, 'Ag': 107.868, 'Sn': 118.71, 'W': 183.84, 'Au': 196.967,
        'Hg': 200.592, 'Pb': 207.2}

# g/cm3. Elements: periodictable package. Compounds: xraydb materials table,
# the Crystallography Open Database entries, and published mineral data. Boron
# nitride is the theoretical figure; hot-pressed parts are lighter.
DENSITY = {
    'GOLD': 19.3, 'SILVER': 10.5, 'COPPER': 8.96, 'IRON': 7.874,
    'ALUMINUM': 2.699, 'TITANIUM': 4.54, 'ZINC': 7.133, 'TUNGSTEN': 19.3,
    'SILICON': 2.33, 'TIN': 7.31, 'LEAD': 11.35,
    'BORON NITRIDE': 2.27, 'SAPPHIRE': 4.0, 'RUBY': 4.0, 'ALUMINA': 4.0,
    'FLUORITE': 3.18, 'SALT': 2.165, 'QUARTZ': 2.65, 'FLINT': 2.65,
    'GALENA': 7.60, 'DIAMOND': 3.52, 'GRAPHITE': 2.23, 'MAGNETITE': 5.20,
    'ICE': 0.92, 'MALACHITE': 4.05, 'LONSDALEITE': 3.51, 'CINNABAR': 8.20,
    'SPINEL': 3.578, 'TUNGSTEN CARBIDE': 15.63, 'SiC': 3.21, 'ZIRCONIA': 6.1,
    'GLASS': 2.20, 'OBSIDIAN': 2.20, 'PORCELAIN': 3.14,
}

BY_CRYSTAL = {c['name']: c for c in CRYSTALS}


def _periodic_points(crystal, reach=1):
    vecs = _cell_vectors(crystal)
    pts = []
    for el, *f in crystal['basis']:
        for shift in itertools.product(range(-reach, reach + 1), repeat=3):
            g = [f[i] + shift[i] for i in range(3)]
            pts.append((el, tuple(sum(g[i] * vecs[i][k] for i in range(3))
                                  for k in range(3)), shift == (0, 0, 0)))
    return pts


@pytest.mark.parametrize('name', sorted(BY_CRYSTAL))
def test_crystal_formula_matches_its_atoms(name):
    c = BY_CRYSTAL[name]
    if '-' in c['formula']:            # alloys give a list of elements, no ratio
        assert c.get('note')
        return
    want, have = composition(c['formula']), Counter(a[0] for a in c['basis'])
    if name == 'ICE' and 'H' not in have:
        del want['H']
    ratios = {have[el] / n for el, n in want.items()}
    assert set(want) == set(have) and max(ratios) - min(ratios) < 1e-9


@pytest.mark.parametrize('name', sorted(DENSITY))
def test_crystal_density(name):
    c = BY_CRYSTAL[name]
    (a, b, d) = _cell_vectors(c)
    vol = abs(a[0] * (b[1] * d[2] - b[2] * d[1]))
    mass = sum(MASS[at[0]] for at in c['basis'])
    if name == 'ICE' and not any(at[0] == 'H' for at in c['basis']):
        mass *= 18.015 / 15.999
    assert mass * 1.66054 / vol == pytest.approx(DENSITY[name], rel=0.05)


@pytest.mark.parametrize('name', sorted(BY_CRYSTAL))
def test_crystal_nearest_neighbours_are_a_bond_apart(name):
    pts = _periodic_points(BY_CRYSTAL[name])
    home = [p for p in pts if p[2]]
    for el, p, _ in home:
        near = min(math.dist(p, q) for _, q, _ in pts if q != p)
        hydrogen = 'H' in (el, *(e for e, q, _ in pts
                                 if q != p and math.dist(p, q) < near + 1e-6))
        assert (0.7 if hydrogen else 1.15) < near < 3.6, (el, near)


def test_fullerene_is_sixty_carbons():
    c = BY_CRYSTAL['FULLERENE']
    vecs = _cell_vectors(c)
    pts = [tuple(sum(f[i] * vecs[i][k] for i in range(3)) for k in range(3))
           for _, *f in c['basis']]
    assert len(pts) == 60
    for p in pts:
        d = sorted(math.dist(p, q) for q in pts if q is not p)
        assert all(1.35 < x < 1.50 for x in d[:3]) and d[3] > 2.0


def test_every_crystal_draws_and_names_its_source(display):
    v = Lattice(display)
    for c in CRYSTALS:
        assert c['source']
    v.reset()
    for i in range(len(CRYSTALS)):
        display.clear((0, 0, 0))
        v.draw()
        assert lit(display) > 30
        v.crystal_pos += 1
        v._prepare_crystal()


# ── PEPTIDES ─────────────────────────────────────────────────────

@pytest.mark.parametrize('pep', PEPTIDES, ids=lambda p: p['name'])
def test_peptide_chain_is_consistent(pep):
    seq = pep['sequence']
    assert len(seq) == len(pep['coords'])
    for i, j in pep['disulfide']:
        assert seq[i] == seq[j] == 'C'
        assert math.dist(pep['coords'][i], pep['coords'][j]) < 7.5
    used = [i for pair in pep['disulfide'] for i in pair]
    assert len(used) == len(set(used))


def test_only_backbone_rings_are_called_cyclic():
    by = {p['name']: p for p in PEPTIDES}
    for name in ('OXYTOCIN', 'VASOPRESSIN', 'SOMATOSTATIN'):
        assert not by[name]['cyclic']
    for p in PEPTIDES:
        if p['cyclic']:
            assert math.dist(p['coords'][0], p['coords'][-1]) < 5.0, p['name']


# ── MOLECULES ────────────────────────────────────────────────────

@pytest.mark.parametrize('mol', molecule.MOLECULES, ids=lambda m: m['name'])
def test_molecule_formula_matches_its_atoms(mol):
    assert composition(mol['formula']) == Counter(a[0] for a in mol['atoms'])
    assert {a[0] for a in mol['atoms']} <= set(molecule.CPK_COLORS)


@pytest.mark.parametrize('mol', molecule.MOLECULES, ids=lambda m: m['name'])
def test_carbon_and_hydrogen_never_over_bond(mol):
    total = Counter()
    for a, b, order in mol['bonds']:
        total[a] += order
        total[b] += order
    for i, atom in enumerate(mol['atoms']):
        if atom[0] in ('H', 'C'):
            assert total[i] <= {'H': 1, 'C': 4}[atom[0]], (i, atom)


def test_salts_hold_their_metal_and_stand_ins_say_so():
    by = {m['name']: m for m in molecule.MOLECULES}
    for name, metal in (('MSG', 'Na'), ('CREAM OF TARTAR', 'K'), ('SOAP', 'Na'),
                        ('BAKING SODA', 'Na'), ('SALT', 'Na'), ('CHALK', 'Ca')):
        assert metal in {a[0] for a in by[name]['atoms']}
    for m in molecule.MOLECULES:
        assert len(m.get('note', '')) <= 15
        # Whatever is not one PubChem molecule carries a note on screen
        if 'PubChem' not in m['source'] and m['name'] not in ('HYDROGEN', 'NITRIC OXIDE'):
            assert m.get('note'), m['name']
    for name in ('PLA', 'WOOD GLUE', 'SILICONE', 'OLIVE OIL'):
        assert by[name].get('note')


def test_molecule_note_is_drawn_within_one_visit(display, monkeypatch):
    v = molecule.Molecule(display)
    v.reset()
    v.group_idx = 0
    v.mol_pos = [m['name'] for m in molecule.MOLECULES].index('RUST')
    v._prepare_molecule()
    texts = spy_text(monkeypatch, display)
    t = 0.0
    while t < v.cycle_duration:
        v.label_timer = t
        v.draw()
        t += 0.5
    assert molecule.MOLECULES[v.mol_pos]['note'] in texts


# ── PROTEINS ─────────────────────────────────────────────────────

@pytest.mark.parametrize('p', proteins.PROTEINS, ids=lambda p: p['name'])
def test_protein_residue_count(p):
    assert p['residues'] == len(p['backbone'])


def test_insulin_and_collagen_show_all_their_chains():
    by = proteins.PROTEIN_BY_NAME
    assert by['INSULIN']['residues'] == 21 + 30
    assert len(by['COLLAGEN']['chain_starts']) == 3


def test_k_channel_is_not_an_animal_protein():
    animals = next(c for c in proteins.CATEGORIES if c[1] == 'ANIMALS')
    assert 'K CHANNEL' not in animals[0]


def test_protein_gaps_are_not_bridged(display, monkeypatch):
    v = proteins.Proteins(display)
    v.reset()
    p = proteins.PROTEIN_BY_NAME['RHODOPSIN']
    v.playlist, v.playlist_idx = [p], 0
    v._prepare_protein()
    drawn = []
    monkeypatch.setattr(v, '_draw_backbone_segment', lambda *a: drawn.append(a))
    v.draw()
    steps = [math.dist(a[:3], b[:3])
             for a, b in zip(p['backbone'], p['backbone'][1:])]
    assert max(steps) > 10
    assert len(drawn) == sum(1 for s in steps if s < 5.0)


# ── ORBITALS ─────────────────────────────────────────────────────

@pytest.mark.parametrize('idx', range(len(orbitals.SCENES)),
                         ids=lambda i: orbitals.SCENES[i]['name'])
def test_every_orbital_scene_shows_something(display, idx):
    v = orbitals.Orbitals(display)
    v.reset()
    group = orbitals.SCENES[idx]['groups'][0]
    v.group_idx = [g[0] for g in orbitals.GROUPS].index(group)
    v.scene_pos = v._current_scene_list().index(idx)
    v._prepare_scene()
    for _ in range(90):
        v.update(1 / 30)
    display.clear((0, 0, 0))
    v._draw_dots()
    assert lit(display) > 40
    display.clear((0, 0, 0))
    v._draw_heatmap()
    assert lit(display) > 200


def test_dots_follow_psi_squared(display):
    v = orbitals.Orbitals(display)
    v.reset()
    grid = [[0.0] * orbitals.DISP_W for _ in range(orbitals.DISP_H)]
    grid[5][5], grid[5][6] = 1.0, -0.5
    v._build_sampler_single(grid)
    first, total = v._sample_cum
    assert first / (total - first) == pytest.approx(4.0)


def test_hybrid_big_lobe_points_along_its_axis():
    for mix in ('sp', 'sp2', 'sp3', 'sp3d', 'sp3d_axial', 'sp3d2'):
        ahead = behind = 0.0
        for i in range(400):
            r = (i + 0.5) * 0.1
            ahead += (orbitals._psi_hybrid(mix, r, 1.0) * r) ** 2
            behind += (orbitals._psi_hybrid(mix, r, -1.0) * r) ** 2
        assert ahead > 1.5 * behind, mix


# ── SPECTROSCOPE ─────────────────────────────────────────────────

def test_every_spectral_line_is_visible():
    for sym, _, _, lines in spectroscope.ELEMENTS:
        for nm, strength in lines:
            assert spectroscope.WL_MIN <= nm <= spectroscope.WL_MAX
            rgb = spectroscope._wavelength_to_rgb(nm)
            assert max(rgb) * strength > 8, (sym, nm)


def test_potassium_doublet_is_on_screen(display):
    v = spectroscope.Spectroscope(display)
    v.reset()
    v.elem_pos = [e[0] for e in spectroscope.ELEMENTS].index('K')
    v.draw()
    x = int((769.9 - 380) / 400 * 63)
    assert display.get_pixel(x, 50)[0] > 80


def test_lithium_orange_line_and_no_molecular_nitrogen_band():
    lines = {e[0]: [w for w, _ in e[3]] for e in spectroscope.ELEMENTS}
    assert 610.4 in lines['Li']
    assert 391.4 not in lines['N']


# ── RADIOACTIVE ──────────────────────────────────────────────────

def test_decay_chains_conserve_and_name_isomers():
    step = {'A': (-2, -4), 'B': (1, 0), 'G': (0, 0)}
    for name, chain in radioactive._CHAINS:
        for (_, z, a, _, mode, _), (_, z2, a2, *_) in zip(chain, chain[1:]):
            dz, da = step[mode]
            assert (z2, a2) == (z + dz, a + da), name
        assert chain[-1][4] is None
    labels = {n: [radioactive._isotope_label(i) for i in c]
              for n, c in radioactive._CHAINS}
    assert labels['URANIUM-238'][2] == 'Pa-234M'
    assert labels['CESIUM-137'] == ['Cs-137', 'Ba-137M', 'Ba-137']


def test_decay_map_rows_fit():
    for _, chain in radioactive._CHAINS:
        for iso in chain:
            assert len(radioactive._isotope_label(iso)) <= 7
            assert len(iso[3].replace(' ', '')) <= 7


# ── ELECTRONS ────────────────────────────────────────────────────

def _electron_scene(display, name):
    v = electrons.Electrons(display)
    v.reset()
    for g, (key, *_) in enumerate(electrons.GROUPS):
        for pos, i in enumerate(v.group_indices[key]):
            if electrons.SCENES[i]['name'] == name:
                v.group_idx, v.scene_pos = g, pos
                v._prepare_scene()
                return v, electrons.SCENES[i]
    raise AssertionError(name)


@pytest.mark.parametrize('sc', [s for s in electrons.SCENES if 'transitions' in s],
                         ids=lambda s: s['name'])
def test_photon_wavelength_matches_the_energy_gap(sc):
    levels = sc['levels']
    energy = dict(zip(levels, sc.get('level_energies')
                      or [13.6 - 13.6 / n ** 2 for n in levels]))
    for hi, lo, nm in sc['transitions']:
        gap = abs(energy[hi] - energy[lo])
        assert 1239.84 / gap == pytest.approx(nm, rel=0.35)


def test_magnesium_and_oxygen_end_doubly_charged(display, monkeypatch):
    v, _ = _electron_scene(display, 'MG + O')
    texts = spy_text(monkeypatch, display)
    v.scene_time = 3.5
    v.draw()
    assert 'Mg2+' in texts and 'O2-' in texts


def test_led_n_side_bands_sit_below_p_side(display):
    v, _ = _electron_scene(display, 'LED')
    v.scene_time = 0.2
    display.clear((0, 0, 0))
    v._draw_led_emit({})
    band = {x: next(y for y in range(10, 60)
                    if display.get_pixel(x, y) == electrons.CONDUCT)
            for x in (28, 58)}
    assert band[28] > band[58]


# ── MATTER ───────────────────────────────────────────────────────

def test_solid_keeps_its_lattice(display):
    random.seed(1)
    v = MatterPhases(display)
    v.reset()
    start = [tuple(p[:2]) for p in v.particles]
    for _ in range(300):
        v.update(1 / 30)      # the cabinet's rate
    assert max(math.dist(p[:2], q) for p, q in zip(v.particles, start)) < 2.0
    for p in v.particles:
        near = min(math.dist(p[:2], q[:2]) for q in v.particles if q is not p)
        assert 3.5 < near < 4.5


def test_liquid_pools_and_gas_fills(display):
    random.seed(1)
    spread = {}
    for temp in (0.45, 0.95):
        v = MatterPhases(display)
        v.reset()
        v.temp = temp
        for _ in range(450):
            v.update(1 / 30)      # the cabinet's rate
        spread[temp] = sum(p[1] for p in v.particles) / len(v.particles)
    assert spread[0.45] > 48 and spread[0.95] < 45


# ── BENCH ────────────────────────────────────────────────────────

def test_circular_plate_modes_solve_the_free_edge():
    """Zero bending moment and zero shear at the rim, and the right node count."""
    nu, h = 1 / 3, 1e-3
    bessel = chladni.Chladni._bessel
    for (m, circles), (k, c, _) in chladni.Chladni.CIRCLE_MODES.items():
        w = lambda r: bessel(m, k * r, -1) + c * bessel(m, k * r, 1)
        lap = lambda r: k * k * (c * bessel(m, k * r, 1) - bessel(m, k * r, -1))
        d1 = (w(1 + h) - w(1 - h)) / (2 * h)
        d2 = (w(1 + h) - 2 * w(1) + w(1 - h)) / (h * h)
        moment = d2 + nu * (d1 - m * m * w(1))
        shear = ((lap(1 + h) - lap(1 - h)) / (2 * h)
                 - (1 - nu) * m * m * (d1 - w(1)))
        peak = max(abs(w(i / 200)) for i in range(201))
        assert abs(moment) < 0.01 * k ** 2 * peak, (m, circles)
        assert abs(shear) < 0.01 * k ** 3 * peak, (m, circles)
        signs = [w(i / 400) > 0 for i in range(4, 401)]
        assert sum(a != b for a, b in zip(signs, signs[1:])) == circles


def test_plate_shows_no_made_up_frequency(display, monkeypatch):
    v = chladni.Chladni(display)
    v.reset()
    texts = spy_text(monkeypatch, display)
    v.draw()
    assert not any('HZ' in t for t in texts)


def test_prism_indices_follow_f2_glass():
    b = (1.34533359, 0.209073176, 0.937357162)
    c = (0.00997743871, 0.0470450767, 111.886764)
    for s in optics.SPECTRUM:
        l2 = (s['wavelength'] / 1000) ** 2
        n = math.sqrt(1 + sum(bi * l2 / (l2 - ci) for bi, ci in zip(b, c)))
        assert s['n'] == pytest.approx(n, abs=2e-4)


def test_current_is_the_same_all_round_the_circuit(display):
    v = Coulomb(display)
    v.reset()
    v.scenario_idx = COULOMB_SCENARIOS.index('CIRCUIT')
    v._setup_scenario()
    before = list(v.dot_phases)
    v.update(1 / 30)
    steps = [(b - a) % 1.0 for a, b in zip(before, v.dot_phases)]
    assert max(steps) - min(steps) < 1e-9


def test_guide_texts_match_what_exists():
    assert 'kaleidoscope' not in optics.Optics.GUIDE['desc'].lower()
    assert 'crispr' in DNA.GUIDE['desc'].lower() and len(DNA_SCENARIOS) == 7
    assert 'made-up' in Convection.GUIDE['legend']['RAYLEIGH #']
    assert Cell.dev_only


def test_codon_note_counts_the_table(display):
    v = DNA(display)
    v.reset()
    v.scenario_idx = DNA_SCENARIOS.index('CODONS')
    coding = sum(1 for a in CODON_TABLE.values() if a != '*')
    assert any(str(coding) in t and 'CODONS' in t for t, _ in v._get_notes())


def test_inhibitory_neurons_are_fast_spiking(display):
    v = Neurons(display)
    v.reset()
    for i, sc in enumerate(NEURON_SCENARIOS):
        v.scenario_idx = i
        v._init_network()
        for n in v.neurons:
            want = sc['type'][1:] if n.is_excitatory else FAST_SPIKING
            assert (n.a, n.b, n.c, n.d) == tuple(want)


def test_superheavy_elements_say_predicted(display, monkeypatch):
    v = Periodic(display)
    v.reset()
    texts = spy_text(monkeypatch, display)
    for z in (79, PREDICTED_FROM, 118):
        assert ELEMENTS[z - 1][2] == z
        v.elem_pos = z - 1
        v._prepare_element()
        texts.clear()
        t = 0.0
        while t < v.cycle_duration:
            v.label_timer = t
            v.draw()
            t += 0.5
        assert ('PREDICTED' in texts) == (z >= PREDICTED_FROM)


def test_wave_tank_edges_reflect(display):
    v = WaveTank(display)
    v.reset()
    v._step_wave()
    assert not v.u[0, :].any() and not v.u[:, -1].any()
