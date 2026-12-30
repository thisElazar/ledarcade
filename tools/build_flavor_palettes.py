"""Measure the flavor palette of each cuisine for visuals/flavors.py.

    python3 tools/build_flavor_palettes.py /path/to/CulinaryDB.zip

CulinaryDB (CoSyLab, IIIT-Delhi, https://cosylab.iiitd.edu.in/culinarydb/,
CC BY-NC-SA 3.0) labels about 45,000 recipes with a cuisine. The recipes are not
kept in this repository: only the percentages worked out here are.

Palette and trio use the "authenticity" measure of Ahn et al. 2011, Flavor
network and the principles of food pairing (doi:10.1038/srep00196): how often a
cuisine's recipes use a flavor, minus the average of the other cuisines.

Ingredients are read from the original wording of each recipe line, because
CulinaryDB's own short names file curry paste under tomato paste, for example.
Plain carriers (flour, egg, rice, meat, neutral oil, salt, sugar as such) are not
flavors here and are left out of the palette; sugar still counts as sweet.
"""

import collections
import csv
import io
import itertools
import os
import re
import sys
import zipfile

# name on screen (12 characters at most), pattern in the recipe line, profile families
FLAVORS = [
    ('SOY SAUCE', r'\bsoy sauce|\bsoya sauce|\bshoyu|\btamari\b', 'U'),
    ('FISH SAUCE', r'\bfish sauce|\bnam pla|\bnuoc mam', 'U'),
    ('OYSTER SAUCE', r'\boyster sauce', 'U'),
    ('HOISIN', r'\bhoisin', 'SU'),
    ('MISO', r'\bmiso\b', 'U'),
    ('DASHI', r'\bdashi|\bbonito|\bkombu|\bkonbu', 'U'),
    ('NORI', r'\bnori\b', 'U'),
    ('MIRIN', r'\bmirin', 'S'),
    ('SAKE', r'\bsake\b', ''),
    ('RICE WINE', r'\brice wine(?! vin)|\bshaoxing', ''),
    ('RICE VINEGAR', r'\brice(?: wine)? vinegar', 'O'),
    ('SESAME', r'\bsesame', ''),
    ('TAHINI', r'\btahini', ''),
    ('STAR ANISE', r'\bstar anise', 'P'),
    ('FIVE-SPICE', r'\b(?:five|5)[- ]spice', 'P'),
    ('CHILI PASTE', r'\bgochujang|\bch[iı]l[ei]s? paste|\bchilli paste|\bsambal|\bhot (?:red )?pepper paste|\bchil[ei] garlic sauce|\bsriracha', 'H'),
    ('CURRY PASTE', r'\bcurry paste', 'HP'),
    ('KIMCHI', r'\bkimchi', 'HO'),
    ('WASABI', r'\bwasabi', 'H'),
    ('GINGER', r'\bginger\b(?! ale| beer|snap)', 'P'),
    ('GARLIC', r'\bgarlic', ''),
    ('SCALLION', r'\bscallion|\bgreen onion|\bspring onion', ''),
    ('SHALLOT', r'\bshallot', ''),
    ('ONION', r'(?<!green )(?<!spring )\bonion', ''),
    ('LEMONGRASS', r'\blemon ?grass', 'R'),
    ('LIME LEAF', r'\bkaffir|\bmakrut|\blime lea', 'R'),
    ('LIME', r'\blimes?\b(?! lea)', 'O'),
    ('LEMON', r'\blemons?\b(?! ?grass)', 'O'),
    ('ORANGE', r'\boranges?\b', 'SO'),
    ('TAMARIND', r'\btamarind', 'O'),
    ('SUMAC', r'\bsumac', 'O'),
    ('POMEGRANATE', r'\bpomegranate', 'SO'),
    ('YOGURT', r'\byogh?urt|\bcurds?\b', 'O'),
    ('BUTTERMILK', r'\bbuttermilk', 'O'),
    ('SOUR CREAM', r'\bsour cream|\bcreme fraiche', 'O'),
    ('CREAM', r'(?<!sour )(?<!ice )\bcream\b(?! of| cheese)', ''),
    ('BUTTER', r'(?<!peanut )(?<!almond )\bbutter\b(?! ?milk| lettuce| bean)', ''),
    ('GHEE', r'\bghee\b', ''),
    ('OLIVE OIL', r'\bolive oil', ''),
    ('OLIVES', r'\bolives\b', ''),
    ('MUSTARD OIL', r'\bmustard oil', 'H'),
    ('MUSTARD', r'\bmustard\b(?! oil| seed| green)', 'H'),
    ('MUSTARD SEED', r'\bmustard seed', 'P'),
    ('COCONUT', r'\bcoconut', ''),
    ('PEANUT', r'\bpeanuts?\b(?! oil)', ''),
    ('ALMOND', r'\balmond', ''),
    ('CUMIN', r'\bcumin|\bjeera', 'P'),
    ('CORIANDER', r'\bcoriander (?:seed|powder)|\bground coriander|\bcoriander-cumin', 'P'),
    ('CILANTRO', r'\bcilantro|\b(?:fresh|chopped) coriander|\bcoriander lea', 'R'),
    ('TURMERIC', r'\bturmeric', 'P'),
    ('CARDAMOM', r'\bcardamom', 'P'),
    ('CINNAMON', r'\bcinnamon', 'P'),
    ('CLOVE', r'(?<!garlic )\b(?:whole|ground) cloves?\b|^cloves?\b', 'P'),
    ('NUTMEG', r'\bnutmeg|\bmace\b', 'P'),
    ('ALLSPICE', r'\ballspice', 'P'),
    ('SAFFRON', r'\bsaffron', 'P'),
    ('PAPRIKA', r'\bpaprika|\bpiment[oó]n', 'P'),
    ('FENUGREEK', r'\bfenugreek|\bmethi\b', 'P'),
    ('ASAFOETIDA', r'\basafo?etida|\bhing\b', 'P'),
    ('GARAM MASALA', r'\bgaram masala', 'P'),
    ('CURRY POWDER', r'\bcurry powder', 'P'),
    ('CURRY LEAF', r'\bcurry lea', 'R'),
    ('CARAWAY', r'\bcaraway', 'P'),
    ('FENNEL', r'\bfennel', 'P'),
    ('CAYENNE', r'\bcayenne|\bred chil?li powder|\bchil?li powder|\bred pepper flakes|\bchil[ei] flakes', 'H'),
    ('GREEN CHILE', r'\bgreen chil[eil]+|\bjalape|\bserrano (?:chil|pepper)|\bpoblano|\bthai chil', 'H'),
    ('RED CHILE', r'\b(?:dried|fresh|whole)? ?red chil[eil]+(?! powder)|\bancho|\bchipotle|\bguajillo', 'H'),
    ('HABANERO', r'\bhabanero|\bscotch bonnet', 'H'),
    ('HARISSA', r'\bharissa', 'H'),
    ('HOT SAUCE', r'\bhot (?:pepper )?sauce|\btabasco', 'H'),
    ('HORSERADISH', r'\bhorseradish', 'H'),
    ('BASIL', r'\bbasil\b', 'R'),
    ('OREGANO', r'\boregano', 'R'),
    ('THYME', r'\bthyme', 'R'),
    ('ROSEMARY', r'\brosemary', 'R'),
    ('SAGE', r'\bsage\b', 'R'),
    ('TARRAGON', r'\btarragon', 'R'),
    ('PARSLEY', r'\bparsley', 'R'),
    ('DILL', r'\bdill\b(?! pickle)', 'R'),
    ('MINT', r'\bmint\b', 'R'),
    ('BAY LEAF', r'\bbay lea', 'R'),
    ('CHIVE', r'\bchives?\b', 'R'),
    ('TOMATO', r'\btomato', 'U'),
    ('MUSHROOM', r'\bmushroom|\bshiitake|\bporcini', 'U'),
    ('PARMESAN', r'\bparmesan|\bparmigiano|\bpecorino', 'U'),
    ('FETA', r'\bfeta\b', ''),
    ('CHEDDAR', r'\bcheddar', ''),
    ('ANCHOVY', r'\banchov', 'U'),
    ('BACON', r'\bbacon|\bpancetta', 'U'),
    ('WORCESTER', r'\bworcestershire', 'U'),
    ('CAPERS', r'\bcapers?\b', ''),
    ('WINE', r'(?<!rice )\bwine\b(?! vinegar)', 'O'),
    ('SHERRY', r'\bsherry\b(?! vinegar)', ''),
    ('RUM', r'\brum\b', ''),
    ('VINEGAR', r'(?<!rice )(?<!rice wine )\bvinegar', 'O'),
    ('SAUERKRAUT', r'\bsauerkraut', 'O'),
    ('VANILLA', r'\bvanilla', ''),
    ('CHOCOLATE', r'\bchocolate|\bcocoa', ''),
    ('HONEY', r'\bhoney\b(?!dew)', 'S'),
    ('MAPLE', r'\bmaple syrup', 'S'),
    ('MANGO', r'\bmango', 'S'),
    ('PINEAPPLE', r'\bpineapple', 'S'),
    ('AVOCADO', r'\bavocado', ''),
    ('CORN', r'\bcorn\b(?! ?starch| syrup| oil| flour)|\bcorn tortilla|\bmasa\b', ''),
]
SWEETENERS = re.compile(r'\bsugar|\bjaggery|\bmolasses|\bsyrup|\bcondensed milk')
FAMILIES = 'SOHURP'      # sweet, sour, hot, umami, herb, spice

# CulinaryDB's name, name on screen, region
CUISINES = [
    ('Japan', 'JAPANESE', 0), ('China', 'CHINESE', 0), ('Korea', 'KOREAN', 0),
    ('Thailand', 'THAI', 1), ('South East Asia', 'SE ASIAN', 1),
    ('Indian Subcontinent', 'INDIAN', 2),
    ('Mexico', 'MEXICAN', 3), ('Caribbean', 'CARIBBEAN', 3),
    ('South America', 'S. AMERICAN', 3), ('USA', 'AMERICAN', 3),
    ('France', 'FRENCH', 4), ('Italy', 'ITALIAN', 4), ('Spain', 'SPANISH', 4),
    ('Greece', 'GREEK', 4), ('DACH Countries', 'CENTRAL EUR.', 4),
    ('Scandinavia', 'NORDIC', 4), ('Eastern Europe', 'E. EUROPEAN', 4),
    ('British Isles', 'BRITISH', 4),
    ('Middle East', 'MIDDLE EAST', 5), ('Africa', 'AFRICAN', 5),
]
PALETTE = 5


def read(zip_path):
    """{cuisine: [(flavors, families), ...]}, one pair for each recipe."""
    z = zipfile.ZipFile(zip_path)

    def rows(start):
        name = next(n for n in z.namelist() if os.path.basename(n).startswith(start))
        return csv.DictReader(io.TextIOWrapper(z.open(name), 'utf8', errors='replace'))

    cuisine = {r['Recipe ID']: r['Cuisine'].strip() for r in rows('01')}
    rules = [(n, re.compile(p), f) for n, p, f in FLAVORS]
    seen = {}
    found = collections.defaultdict(lambda: (set(), set()))
    for r in rows('04'):
        line = re.sub(r'\s+', ' ', r['Original Ingredient Name'].strip().lower())
        if line not in seen:
            hits = [(n, f) for n, p, f in rules if p.search(line)]
            fams = set(''.join(f for _, f in hits))
            if SWEETENERS.search(line):
                fams.add('S')
            seen[line] = ({n for n, _ in hits}, fams)
        names, fams = found[r['Recipe ID']]
        names |= seen[line][0]
        fams |= seen[line][1]
    out = collections.defaultdict(list)
    for rid, pair in found.items():
        out[cuisine.get(rid)].append(pair)
    return out


def measure(recipes):
    keys = [k for k, _, _ in CUISINES]
    share = {}
    for k in keys:
        count = collections.Counter()
        for names, _ in recipes[k]:
            for size in (1, 3):
                count.update(itertools.combinations(sorted(names), size))
        share[k] = {i: n / len(recipes[k]) for i, n in count.items()}

    def ranked(k, size):
        rest = [x for x in keys if x != k]
        scored = [(v - sum(share[x].get(i, 0) for x in rest) / len(rest), v, i)
                  for i, v in share[k].items() if len(i) == size]
        return sorted(scored, reverse=True)

    out = []
    for k, name, region in CUISINES:
        n = len(recipes[k])
        out.append({
            'name': name, 'region': region, 'recipes': n,
            'palette': [(i[0], round(v * 100)) for _, v, i in ranked(k, 1)[:PALETTE]],
            'profile': [round(100 * sum(f in fams for _, fams in recipes[k]) / n)
                        for f in FAMILIES],
            'trio': ranked(k, 3)[0][2],
            'trio_share': round(ranked(k, 3)[0][1] * 100),
        })
    return out


def main():
    data = measure(read(sys.argv[1]))
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        'visuals', 'flavor_data.py')
    with open(path, 'w') as f:
        f.write('"""Generated by tools/build_flavor_palettes.py; do not edit by hand.\n\n'
                'Percentages of recipes in CulinaryDB (CoSyLab, IIIT-Delhi, CC BY-NC-SA 3.0).\n"""\n\n')
        f.write('CUISINES = [\n')
        for c in data:
            f.write('    {\n' + ''.join(f'        {k!r}: {v!r},\n' for k, v in c.items()) + '    },\n')
        f.write(']\n')
    print('wrote', path)
    for c in data:
        print(c['name'], c['recipes'], c['palette'], c['profile'], c['trio'], c['trio_share'])


if __name__ == '__main__':
    main()
