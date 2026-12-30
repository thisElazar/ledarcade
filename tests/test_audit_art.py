"""Captions must belong to the pictures they are drawn over."""
import hashlib
import json
import os
import re

from arcade import Display
from visuals import gallery3d
from visuals.painting import PAINTING_META

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name):
    with open(os.path.join(ROOT, "tools", name), encoding="utf-8") as f:
        return json.load(f)


def _titles(name):
    return {p["id"]: p["title"] for p in _load(name)}


def test_audubon_titles_match_their_plate_files():
    """From plate 362 on, titles once sat one plate behind their images."""
    for p in _load("audubon_plates.json"):
        slug = re.search(r"/plate-\d+-(.+)\.jpg$", p["url"]).group(1)
        assert slug == p["id"]
        title = re.sub(r"[^a-z]+", "-", p["title"].lower().replace("'", ""))
        words = [w for w in slug.split("-") if len(w) > 3]
        assert any(w in title for w in words), (p["id"], p["title"])


def test_gould_titles_follow_the_plate_numbers():
    """Plate names from the BHL part list of Gould's Monograph (title 51056)."""
    t = _titles("gould_plates.json")
    known = {42: "Eupetomena hirundinacea", 67: "Topaza pyra",
             101: "Thalurania furcata", 105: "Thalurania venusta",
             117: "Lophornis ornatus", 178: "Pterophanes temmincki",
             205: "Orthorhynchus cristatus", 234: "Eugenia imperatrix",
             326: "Chrysuronia josephinae", 359: "Smaragdochrysis iridescens"}
    for n, name in known.items():
        assert t[f"plate_{n:03d}"] == name
    assert len(set(t.values())) == len(t)


def test_merian_titles_name_the_plant_in_the_1705_text():
    t = _titles("merian_plates.json")
    known = {22: "Lilies", 34: "Grapes", 40: "Papaya", 46: "Jasmine",
             51: "Bean", 52: "Orange", 56: "Frogs", 59: "Toad", 60: "Butterfly"}
    for n, word in known.items():
        assert word in t[f"plate_{n:02d}"]
    assert "Snake" not in t["plate_52"]
    assert "Caiman" not in t["plate_60"]


def test_no_plate_image_is_shown_twice():
    for name in ("haeckel", "audubon", "merian", "redoute", "gould"):
        seen = {}
        for p in _load(f"{name}_plates.json"):
            path = os.path.join(ROOT, "assets", name, p["id"] + ".png")
            with open(path, "rb") as f:
                h = hashlib.md5(f.read()).hexdigest()
            assert h not in seen, (name, p["id"], seen[h])
            seen[h] = p["id"]


def test_painting_captions_match_the_manifest():
    man = {k: (v["title"], v["artist"], v["year"])
           for k, v in _load("paintings.json").items()}
    assert man == PAINTING_META


def test_museum_paintings_hang_in_their_own_wing():
    man = _load("paintings.json")
    assert {p["movement"] for p in man.values()} <= set(gallery3d.MOVEMENT_TO_WING)
    m = gallery3d.GalleryMuseum(Display())
    cells = {c: (x, y) for y, row in enumerate(m.MAP) for x, c in enumerate(row)}
    hung = set()
    for cid, (_, path) in m.PAINTINGS.items():
        pid = os.path.basename(path)[:-4]
        hung.add(pid)
        wing = gallery3d.MOVEMENT_TO_WING[man[pid]["movement"]]
        assert m._get_wall_color(cells[cid][0]) == gallery3d.WING_COLORS[wing], pid
    assert hung == set(PAINTING_META)
    assert max(x_end for _, x_end, _ in m._wing_boundaries) == m.MAP_W


def test_museum_walk_stays_clear_of_walls():
    m = gallery3d.GalleryMuseum(Display())
    for x, y, _, _ in m.WAYPOINTS:
        assert m.MAP[int(y)][int(x)] == 0


def test_painting_captions_match_the_manifest_and_their_sources():
    """Captions corrected against Wikidata, Commons and Wikipedia."""
    manifest = _load("paintings.json")
    assert {k: (v["title"], v["artist"], v["year"]) for k, v in manifest.items()} == PAINTING_META
    years = {"arcimboldo_summer": 1572, "rouen_cathedral": 1892, "cimabue_maesta": 1290,
             "piero_flagellation": 1459, "lindisfarne_gospels": 715}
    for pid, year in years.items():
        assert PAINTING_META[pid][2] == year
    assert PAINTING_META["akbar_court"][1] == "Basawan"
    assert PAINTING_META["radha_krishna"][1] == "Nihal Chand"
