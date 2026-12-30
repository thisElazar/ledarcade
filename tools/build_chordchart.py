#!/usr/bin/env python3
"""Refresh the chord tables in visuals/chordchart.py from extracted data.

Only the GUITAR_CHORDS and UKULELE_CHORDS blocks are replaced; the drawing code
is edited in visuals/chordchart.py itself. A shape whose notes do not spell the
chord it is filed under is left out.

Usage:
  1. Run extract_chords.py first to generate /tmp/chord_data_v2.py
  2. python3 tools/build_chordchart.py [data file]
"""

import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, 'visuals', 'chordchart.py')

ROOTS = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
# Semitones above the root
TONES = {
    'major': (0, 4, 7), 'minor': (0, 3, 7), '7': (0, 4, 7, 10),
    'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'dim': (0, 3, 6),
    'aug': (0, 4, 8), 'sus2': (0, 2, 7), 'sus4': (0, 5, 7),
    'add9': (0, 2, 4, 7), 'dim7': (0, 3, 6, 9), '6': (0, 4, 7, 9),
    'm6': (0, 3, 7, 9), '9': (0, 2, 4, 7, 10), 'm9': (0, 2, 3, 7, 10),
}
# The perfect fifth may be left out of a shape, and so may the root of a ninth
OPTIONAL = {'9': {0, 7}, 'm9': {0, 7}}
TUNING = {'GUITAR_CHORDS': (4, 9, 2, 7, 11, 4), 'UKULELE_CHORDS': (7, 0, 4, 9)}


def spells_chord(root, suffix, voicing, tuning):
    """True if the shape sounds only chord tones and misses none that matter."""
    frets, _fingers, base, _barres = voicing
    heard = {(string + (fret + base - 1 if fret > 0 else 0) - ROOTS.index(root)) % 12
             for string, fret in zip(tuning, frets) if fret >= 0}
    tones = set(TONES[suffix])
    return heard <= tones and tones - heard <= OPTIONAL.get(suffix, {7})


def clean(table, tuning):
    return {(root, suffix): [v for v in voicings
                             if spells_chord(root, suffix, v, tuning)]
            for (root, suffix), voicings in table.items()}


def load(path):
    """The two chord tables as literals, without running the file."""
    tables = {}
    for node in ast.parse(open(path).read()).body:
        if isinstance(node, ast.Assign) and node.targets[0].id in TUNING:
            tables[node.targets[0].id] = ast.literal_eval(node.value)
    return tables


def main(data_path):
    source = open(TARGET).read()
    for name, table in load(data_path).items():
        kept = clean(table, TUNING[name])
        block = '%s = {\n%s}\n' % (
            name, ''.join('    %r: %r,\n' % item for item in kept.items()))
        source, n = re.subn(r'^%s = \{\n.*?^\}\n' % name, lambda _: block,
                            source, flags=re.M | re.S)
        assert n == 1, name
        dropped = sum(map(len, table.values())) - sum(map(len, kept.values()))
        print(f'{name}: {sum(map(len, kept.values()))} shapes, {dropped} left out')
    with open(TARGET, 'w') as f:
        f.write(source)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/chord_data_v2.py')
