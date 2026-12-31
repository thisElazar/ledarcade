"""The hand-written docs must agree with the code they describe."""
import json
import os
import re

import cabinet_config

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README_ROWS = {
    'Arcade': ['arcade'], 'Modern': ['modern'], 'Retro': ['retro'], '2-Player': ['2_player'],
    'Toys': ['toys'], 'Bar': ['bar'], 'Unique': ['unique'],
    'Art': ['art'], 'Titles': ['titles'], 'Demos': ['demos'], 'Automata': ['automata'],
    'Mechanics': ['mechanics'], 'Digital': ['digital'],
    'Science (micro/macro/bench)': ['science_micro', 'science_macro', 'science_bench'],
}
GAME_KEYS = {'arcade', 'modern', 'retro', '2_player', 'toys', 'bar', 'unique'}


def _read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


def _counts():
    return {c['key']: len(c['items']) for c in json.loads(_read('site', 'catalog.json'))['categories']}


def test_readme_category_counts():
    counts, readme = _counts(), _read('README.md')
    for label, keys in README_ROWS.items():
        row = re.search(r'^\| %s +\| *(\d+)' % re.escape(label), readme, re.M)
        assert row, f'README has no row for {label}'
        assert int(row.group(1)) == sum(counts[k] for k in keys), label


def test_readme_totals_are_rounded_down_by_less_than_ten():
    counts, readme = _counts(), _read('README.md')
    games = sum(counts[k] for k in GAME_KEYS)
    visual_keys = set(counts) - GAME_KEYS - {'game_mix'}
    visuals = sum(counts[k] for k in visual_keys)
    for shown in re.findall(r'(\d+)\+ (?:visual )?scenes|(\d+)\+ visual scenes', readme):
        assert 0 <= visuals - int(shown[0] or shown[1]) < 10, visuals
    for shown in re.findall(r'(\d+)\+ (?:playable games|game implementations|across 7)', readme):
        assert 0 <= games - int(shown) < 10, games
    assert f'scenes across {len(visual_keys)} categories' in readme


def _provisioned_pins():
    config = re.search(r'<<EOF\n(\{.*?\n\})\nEOF', _read('provision.sh'), re.S).group(1)
    return json.loads(config)['button_pins']


def test_hardware_guide_lists_the_button_pins_in_use():
    guide = _read('HARDWARE.md')
    names = {'UP': 'up', 'DOWN': 'down', 'LEFT': 'left', 'RIGHT': 'right',
             'BTN_L': 'action_l', 'BTN_R': 'action_r'}
    standard, custom = _provisioned_pins(), cabinet_config._DEFAULTS['button_pins']
    for label, key in names.items():
        row = re.search(r'^\| %s \|.*GPIO (\d+) .*GPIO (\d+) ' % label, guide, re.M)
        assert row, f'HARDWARE.md has no row for {label}'
        assert (int(row.group(1)), int(row.group(2))) == (standard[key], custom[key]), label


def test_doc_links_lead_somewhere():
    docs = [f for f in os.listdir(ROOT) if f.endswith('.md')] + ['docs/archive/README.md', 'docs/CONTROLS.md']
    for doc in docs:
        for link in re.findall(r'\]\((?!https?:|#|mailto:)([^)#]+)', _read(doc)):
            target = os.path.normpath(os.path.join(ROOT, os.path.dirname(doc), link))
            assert os.path.exists(target), f'{doc} links to {link}'
