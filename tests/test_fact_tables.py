"""A visual that ships a table of facts must say where the facts come from.

Names, dates, origins and measurements typed into a module look equally sure
whether they were looked up or made up. So a visible visual with a table of
words needs an entry in tools/sources_ledger.json, even one marked unreviewed,
or a reason here why its table states no outside fact.
"""
import json
import os
import sys

from visuals import ALL_VISUALS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_ROWS = 8

_G = 'visuals/gallery3d.py::'
NOT_FACTS = {
    'visuals/weather.py::Weather': 'names of the scenes it draws',
    'visuals/aquarium.py::Aquarium': 'an imagined tank; species names are never drawn',
    _G + 'GallerySalon': 'sorts paintings into wings; the art is on record elsewhere',
    _G + 'GalleryMuseum': 'sorts paintings into wings; the art is on record elsewhere',
    'visuals/credits.py::Credits': 'generated from the ledger itself',
    'visuals/idlemix.py::IdleMix': 'menu categories',
    'visuals/slideshow.py::AllVisuals': 'menu categories',
    'visuals/paint.py::Paint': 'tool names',
    'visuals/paint_gif.py::PaintGif': 'tool names',
    'visuals/orbits.py::OrbitsMulti': 'the planet table belongs to OrbitsSolar, which has an entry',
    'visuals/oscilloscope.py::Oscilloscope': 'names of its own modes',
    'visuals/colortheory.py::ColorTheory': 'page titles',
    'visuals/wondercabinet.py::WonderN64': 'pixel shapes',
    'visuals/walk.py::Walk': 'hand-drawn poses named for what they show',
}


def _has_words(value):
    if isinstance(value, str):
        return len(value) > 3
    if isinstance(value, dict):
        return any(map(_has_words, value.values())) or any(map(_has_words, value))
    if isinstance(value, (list, tuple)):
        return any(map(_has_words, value))
    return False


def _word_tables(cls):
    """Upper-case tables of MIN_ROWS or more rows with words in them."""
    for owner in (vars(sys.modules[cls.__module__]), vars(cls)):
        for name, value in owner.items():
            if (name.isupper() and not name.endswith(('PALETTES', 'COLORS'))
                    and isinstance(value, (list, tuple, dict))
                    and len(value) >= MIN_ROWS and _has_words(value)):
                yield name


def _key(cls):
    return f"{cls.__module__.replace('.', '/')}.py::{cls.__name__}"


def _unsourced():
    with open(os.path.join(ROOT, 'tools', 'sources_ledger.json')) as f:
        entries = json.load(f)['entries']
    return {_key(c): sorted(set(_word_tables(c))) for c in ALL_VISUALS
            if not getattr(c, 'dev_only', False) and _key(c) not in entries
            and any(_word_tables(c))}


def test_every_table_of_facts_has_a_source_entry():
    missing = {k: t for k, t in _unsourced().items() if k not in NOT_FACTS}
    assert not missing, (
        'add these to tools/sources_ledger.json (verdict null if unchecked), '
        f'or to NOT_FACTS with a reason: {missing}')


def test_exceptions_are_still_needed():
    assert set(NOT_FACTS) <= set(_unsourced())


def test_flags_keep_their_real_colors():
    """Small details used to be merged into the field: Libya's crescent went green."""
    from PIL import Image
    want = {'ly': (255, 255, 255), 'sa': (255, 255, 255), 'sb': (255, 255, 255), 'ws': (255, 255, 255),
            'gy': (0, 0, 0), 'gh': (0, 0, 0), 've': (255, 255, 255)}
    for code, color in want.items():
        img = Image.open(os.path.join(ROOT, 'assets', 'flags', code + '.png')).convert('RGB')
        near = [c for _, c in img.getcolors(9999) if sum(abs(a - b) for a, b in zip(c, color)) < 60]
        assert near, f'{code} lost {color}'


def test_typewriter_quotes_shakespeare_correctly():
    from visuals.typewriter import TYPE_TEXT
    assert 'WITH OUR ENGLISH DEAD' in TYPE_TEXT and 'PIECE OF WORK IS A MAN' in TYPE_TEXT
