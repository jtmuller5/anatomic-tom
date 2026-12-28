"""Movements written as key poses: they come out as written, and a bad one is refused in words.

    uv run --with numpy --with pytest pytest -q human
"""
import copy
import pathlib
import re
import subprocess
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from human import curve, movement, posture, view  # noqa: E402
from human.skeleton import J  # noqa: E402

EXAMPLES = sorted((HERE / "examples").glob("*.toml"))
STAND = {"pose": [{"at": 0.0}, {"at": 1.0}]}


def test_every_example_passes(tmp_path):
    got = subprocess.run([sys.executable, "-m", "human", *map(str, EXAMPLES), "--out", str(tmp_path)],
                         cwd=HERE.parent, capture_output=True, text=True)
    assert got.returncode == 0, got.stdout + got.stderr
    assert len(list(tmp_path.glob("*.html"))) == len(EXAMPLES)


def test_standing_still_needs_nothing_said():
    r = movement.build(STAND)
    assert r.fails == [] and len(r.motion["pos"]) == 31


def test_a_curve_goes_through_its_keys_and_never_past_them():
    t, v = np.array([0, 1, 2, 3.0]), np.array([[0], [1], [1], [0.2]])
    got = curve.sample(t, v, np.linspace(0, 3, 301))[:, 0]
    assert np.allclose(got[[0, 100, 200, 300]], v[:, 0]) and got.max() <= 1 + 1e-12 and np.allclose(got[100:201], 1)
    loop = curve.sample(t, v, np.array([0.0, 4.0, 8.0]), period=4.0)[:, 0]
    assert np.allclose(loop, 0)


def test_what_is_not_said_carries_over():
    r = movement.build({"pose": [{"at": 0, "lean": 20}, {"at": 1, "left_arm": {"raise": 90}}]})
    assert np.allclose(posture.trunk_lean(r.motion), 20, atol=0.1)


def test_a_walk_gets_somewhere_on_alternate_feet_that_stay_put():
    r = movement.load(HERE / "examples" / "walk.toml")
    pos = r.motion["pos"]
    assert pos[-1, J["pelvis"], 2] - pos[0, J["pelvis"], 2] == pytest.approx(8 * 0.62, abs=0.01)
    step = int(0.6 * movement.FPS)
    left, right = pos[:, J["l_toe"]], pos[:, J["r_toe"]]
    assert np.ptp(left[4:step + 1], axis=0).max() < 1e-6       # the left foot carries the first step
    assert np.ptp(right[step + 4:2 * step + 1], axis=0).max() < 1e-6  # and the right one the second
    second, third = pos[step:2 * step], pos[2 * step:3 * step]
    assert np.allclose(second[:, J["r_knee"]] * [-1, 1, 1] + [0, 0, 0.62], third[:, J["l_knee"]])


def test_a_loop_joins_up():
    r = movement.load(HERE / "examples" / "wave.toml")
    pos = r.motion["pos"]
    assert np.linalg.norm(pos[0] - pos[-1], axis=1).max() < 0.03 and len(pos) == 27


def test_a_turned_arm_held_out_points_the_forearm_up():
    r = movement.build({"pose": [{"at": 0, "arms": {"out": 90, "turn": 90, "elbow": 90}}, {"at": 1}]})
    for s in "lr":
        fore = r.motion["pos"][0, J[f"{s}_wrist"]] - r.motion["pos"][0, J[f"{s}_elbow"]]
        assert fore[1] > 0.99 * np.linalg.norm(fore)
    assert r.fails == []


def test_a_hand_goes_where_it_is_sent():
    r = movement.build({"pose": [{"at": 0}, {"at": 1.8, "right_arm": {"reach": [0.2, 1.3, 0.4]}}]})
    assert np.allclose(posture.grips(r.motion)[-1, 1], [-0.2, 1.3, 0.4], atol=0.005) and r.fails == []


BROKEN = {
    "short of its place": {"pose": [{"at": 0}, {"at": 1, "right_arm": {"reach": [0.2, 1.3, 1.4]}}]},
    "left foot is": {"pose": [{"at": 0}, {"at": 1, "hips": {"forward": 0.6}}]},
    "it would fall": {"pose": [{"at": 0}, {"at": 1, "hips": {"forward": -0.25, "down": 0.1}, "balanced": True}]},
    "arm is turned out": {"pose": [{"at": 0}, {"at": 1, "arms": {"turn": 130}}]},
    "pops": {"pose": [{"at": 0}, {"at": 0.15, "arms": {"raise": 120}}]},
    "hip flexion": {"pose": [{"at": 0, "arms": {"raise": 90}}, {"at": 2, "lean": 100, "hips": {"down": 0.35, "forward": -0.2}}]},
    "into the wall": {"box": [{"name": "wall", "centre": [0, 1, 0.5], "size": [2, 2, 0.2]}],
                      "pose": [{"at": 0}, {"at": 1, "arms": {"raise": 90}}]},
    "should rest on the seat": {"box": [{"name": "seat", "centre": [0, 0.2, -0.5], "size": [0.4, 0.4, 0.4]}],
                                "pose": [{"at": 0, "rests": {"seat": "thighs"}}, {"at": 1}]},
}


@pytest.mark.parametrize("words", BROKEN)
def test_a_bad_movement_is_refused_in_words(words):
    fails = movement.build(copy.deepcopy(BROKEN[words])).fails
    assert any(words in f for f in fails), fails


@pytest.mark.parametrize("spec, words", [
    ({"pose": [{"at": 0}, {"at": 1, "leen": 3}]}, "leen"),
    ({"pose": [{"at": 0}, {"at": 1, "left_arm": {"rase": 3}}]}, "rase"),
    ({"pose": [{"at": 0}, {"at": 0}]}, "later"),
    ({"pose": [{"at": 0}, {}]}, "at"),
    ({"pose": [{"at": 0}]}, "two poses"),
    ({"loop": True, "pose": [{"at": 0}]}, "seconds"),
    ({"pose": [{"at": 0, "hips": {"on": "sofa"}}, {"at": 1}]}, "sofa"),
    ({"speed": 2, **STAND}, "speed")])
def test_a_slip_of_the_pen_is_named(spec, words):
    with pytest.raises(ValueError, match=words):
        movement.build(spec)


def test_the_page_needs_nothing_else():
    page = view.page(movement.build({"name": "</script><b>", **STAND}))
    assert not re.search(r"(src|href)=|https?://|@import|fetch\(", page)
    assert "</script><b>" not in page and "__DATA__" not in page
