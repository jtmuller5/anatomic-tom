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

from human import curve, movement, posture, skeleton as sk, view  # noqa: E402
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


PLANK = {"plank": 74, "feet": {"forward": -0.90, "pitch": 60}, "hands": {"forward": 0.40, "out": 0.28}}
FLOOR = {
    "hand is": {"pose": [{"at": 0, **PLANK}, {"at": 2, "plank": 60}]},
    "body is": {"pose": [{"at": 0, "knees": {}}, {"at": 2, "hips": {"forward": 1.2}}]},
    "into the floor": {"pose": [{"at": 0, **PLANK}, {"at": 2, "plank": 99}]},
    "knee slides": {"pose": [{"at": 0, "left_knee": {"forward": 0}, "right_knee": {"forward": 0}}, {"at": 2, "hips": {"forward": 0.45}}]},
    "outside the knees": {"pose": [{"at": 0, "knees": {}}, {"at": 2, "lean": 70, "balanced": True}]},
    "outside the feet and hands": {"pose": [{"at": 0, **PLANK, "balanced": True}, {"at": 2, "left_hand": {"up": 0.1}, "right_hand": {"forward": -0.1},
                                             "balanced": True}]},
}


@pytest.mark.parametrize("words", FLOOR)
def test_what_a_body_could_not_do_on_the_floor_is_refused(words):
    fails = movement.build(copy.deepcopy(FLOOR[words])).fails
    assert any(words in f for f in fails), fails


def test_a_knee_goes_down_behind_toes_that_stay_and_the_next_beside_it():
    r = movement.build({"pose": [{"at": 0, "right_foot": {"pitch": 40}}, {"at": 1.5, "right_knee": {}}, {"at": 3, "left_knee": {}}]})
    pos = r.motion["pos"]
    assert np.abs(pos[:, sk.J["r_toe"]] - pos[0, sk.J["r_toe"]]).max() < 1e-6
    assert np.allclose(pos[-1, sk.J["l_knee"]], pos[-1, sk.J["r_knee"]] * [-1, 1, 1])
    assert np.allclose(pos[45:, sk.J["r_knee"]], pos[-1, sk.J["r_knee"]])
    thighs = pos[-1, sk.J["l_hip"]] - pos[-1, sk.J["l_knee"]]
    assert np.isclose(np.linalg.norm(thighs), sk.THIGH) and thighs[1] > 0.99 * np.linalg.norm(thighs[1:])


def test_the_hips_only_go_down_on_the_way_to_a_knee():
    r = movement.build({"pose": [{"at": 0, "hips": {"down": 0.1}, "right_foot": {"pitch": 40}}, {"at": 1.5, "right_knee": {}}]})
    assert np.diff(r.motion["pos"][:, sk.J["pelvis"], 1]).max() < 1e-6


def test_a_plank_is_one_straight_line_and_the_hands_stay():
    r = movement.build({"pose": [{"at": 0, **PLANK, "balanced": True}, {"at": 2, "plank": 84, "balanced": True}]})
    assert r.fails == []
    for frame in r.motion["pos"][[0, 30, 60]]:
        ankle, hip, chest = ((frame[sk.J[f"l_{n}"]] + frame[sk.J[f"r_{n}"]]) / 2 for n in ("ankle", "hip", "shoulder"))
        assert sk.angle(frame[sk.J["spine3"]] - frame[sk.J["pelvis"]], hip - ankle) < 1
    assert np.abs(np.diff(r.motion["pos"][:, sk.J["l_wrist"]], axis=0)).max() < 1e-6


def test_hands_can_lean_on_a_box():
    top = {"box": [{"name": "bench", "centre": [0, 0.2, 0.55], "size": [1.0, 0.4, 0.3]}]}
    r = movement.build({**top, "pose": [{"at": 0, "plank": 62, "feet": {"forward": -0.7, "pitch": 40},
                                         "hands": {"on": "bench", "forward": 0.45, "out": 0.28}}, {"at": 2}]})
    assert np.allclose(r.motion["pos"][:, sk.J["l_wrist"], 1], 0.4 + 0.035)
    assert not any("slides" in f or "into the bench" in f for f in r.fails), r.fails


def leaning(z=0.55, x=0.0, tilt=0.0, poses=({"at": 2},), **bench):
    """What is said of a figure that leans its hands on a bench at this place, at 0.45 forward and 0.28 out."""
    box = {"name": "bench", "centre": [x, 0.2, z], "size": [1.0, 0.4, 0.3], "tilt": tilt, **bench}
    first = {"at": 0, "plank": 62, "feet": {"forward": -0.7, "pitch": 40}, "hands": {"on": "bench", "forward": 0.45, "out": 0.28}}
    return [f for f in movement.build({"box": [box], "pose": [first, *poses]}).fails if "past its edge" in f]


@pytest.mark.parametrize("tilt", [0, 20, -20])
def test_a_hand_on_a_box_is_over_it(tilt):
    half = 0.15 * np.cos(np.radians(tilt)), 0.2 * np.sin(np.radians(tilt))   # the top of a tilted box moves forward with it
    for way in (1, -1):
        edge = 0.45 + way * half[0] - half[1]   # with the box here the hands are on its edge
        assert leaning(edge - way * 0.005, tilt=tilt) == [] and leaning(edge, tilt=tilt) == []
        assert len(leaning(edge + way * 0.005, tilt=tilt)) == 2
    assert len(leaning(3.45, tilt=tilt)) == 2 and len(leaning(-2.55, tilt=tilt)) == 2
    for way, side in ((1, "right"), (-1, "left")):   # one hand past the end of it
        assert leaning(0.45 - half[1], x=way * 0.215, tilt=tilt) == []
        assert [f.split()[1] for f in leaning(0.45 - half[1], x=way * 0.225, tilt=tilt)] == [side]


def test_a_hand_that_leaves_the_box_later_is_caught_when_it_does():
    (left, right) = leaning(poses=({"at": 1}, {"at": 2, "name": "off", "hands": {"forward": 0.72}}))
    assert "20 mm past its edge at 2.00 s (near pose off)" in left and right.startswith("the right hand")
    assert leaning(poses=({"at": 1, "hands": {"up": 0.1}}, {"at": 2, "hands": {"forward": 0.72, "up": 0.1}})) == []


def test_a_knee_and_a_seat_are_on_their_box_too():
    def fails(z, **pose):
        box = {"name": "bench", "centre": [0, 0.2, z], "size": [1.0, 0.4, 0.4]}
        return movement.build({"box": [box], "pose": [{"at": 0, **pose}, {"at": 1}]}).fails
    knees = {"knees": {"on": "bench", "forward": 0.0}}
    assert not any("past its edge" in f for f in fails(0.0, **knees))
    assert sum("knee should be on the bench, 2800 mm past its edge" in f for f in fails(3.0, **knees)) == 2
    assert any("thighs should rest on the bench" in f for f in fails(3.0, hips={"on": "bench", "forward": -0.4}))


@pytest.mark.parametrize("spec, words", [
    ({"pose": [{"at": 0}, {"at": 1, "leen": 3}]}, "leen"),
    ({"pose": [{"at": 0}, {"at": 1, "left_arm": {"rase": 3}}]}, "rase"),
    ({"pose": [{"at": 0}, {"at": 0}]}, "later"),
    ({"pose": [{"at": 0}, {}]}, "at"),
    ({"pose": [{"at": 0}]}, "two poses"),
    ({"loop": True, "pose": [{"at": 0}]}, "seconds"),
    ({"pose": [{"at": 0, "hips": {"on": "sofa"}}, {"at": 1}]}, "sofa"),
    ({"pose": [{"at": 0, "hands": {"on": "sofa"}}, {"at": 1}]}, "sofa"),
    ({"pose": [{"at": 0, "left_knee": {"forwards": 1}}, {"at": 1}]}, "forwards"),
    ({"speed": 2, **STAND}, "speed")])
def test_a_slip_of_the_pen_is_named(spec, words):
    with pytest.raises(ValueError, match=words):
        movement.build(spec)


def test_the_page_needs_nothing_else():
    page = view.page(movement.build({"name": "</script><b>", **STAND}))
    assert not re.search(r"(src|href)=|https?://|@import|fetch\(", page)
    assert "</script><b>" not in page and "__DATA__" not in page
