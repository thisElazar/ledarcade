"""The picture tool's judgements, and one real run of it."""
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "tools", "snapshots.py")
_spec = importlib.util.spec_from_file_location("snapshots", PATH)
snapshots = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(snapshots)


def flags(lit, peak, **more):
    return snapshots.judge({"kind": "visual", "lit": lit, "peak": peak, "ending_frames": 60, **more})


def test_flags():
    assert flags([.3, .3, .3, .3], [255] * 4) == []
    assert flags([.3], [255], error="ValueError: x") == ["ERROR"]
    assert flags([0, 0, 0, 0], [0] * 4) == ["BLACK"]
    assert flags([.1, .1, .1, .1], [60] * 4) == ["DIM"]
    # STARWARS as measured before it was fixed; a sparse sky is not dying.
    assert flags([.564, .157, .034, .013], [255] * 4) == ["DYING"]
    assert flags([.013, .013, .014, .013], [255] * 4) == []
    assert flags([.5] * 4, [255] * 4, ending_frames=1) == ["STILL"]
    assert flags([.5] * 2, [255] * 2, ending_frames=1, kind="game") == []


def test_difference_is_the_worst_moment():
    black, one = bytes(12288), bytes([9]) + bytes(12287)
    assert snapshots.difference([black], [black]) == 0
    assert snapshots.difference([black, one], [black, black]) == 1 / 4096


def test_real_run(tmp_path):
    before = os.path.exists(os.path.join(ROOT, "user_settings.json"))
    out = subprocess.run([sys.executable, PATH, "--only", "WEAVING,PLASMA", "--jobs", "1",
                          "--limit", "1", "--out", str(tmp_path)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    report = json.loads((tmp_path / "report.json").read_text())
    assert {r["name"] for r in report} == {"WEAVING", "PLASMA"}
    assert (tmp_path / "index.html").exists() and list(tmp_path.glob("*.png"))
    assert os.path.exists(os.path.join(ROOT, "user_settings.json")) == before
