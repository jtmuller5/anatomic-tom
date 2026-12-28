"""The body on its own: every rule catches a movement made to break it, and it stands alone.

    uv run --with numpy --with pytest pytest -q human
"""
import ast
import os
import re
import pathlib
import subprocess
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from human import limits, proportions, rules, skeleton as sk  # noqa: E402
from human.skeleton import J  # noqa: E402

DOWN = np.array([0.0, -1.0, 0.0])
STILL = {f"{s}_{j}": [[0, 1]] for s in "lr" for j in ("toe", "ankle")}


def motion(frames=60, lean=2.0, ahead=lambda t: 0.0, lift=lambda t: 0.0):
    """A figure standing with soft knees, that may lean, glide forward and raise its arms, all by formula."""
    pos, hands = np.zeros((frames, 22, 3)), np.zeros((frames, 2, 3))
    for f in range(frames):
        t, p = f / frames, pos[f]
        at = np.array([0.0, 0.0, ahead(t)])
        hip = sk.ANKLE_Y + (sk.THIGH + sk.SHANK) * 0.99
        sk.torso(p, at + [0, hip - sk.HIP[1], 0.03], lean)
        for i, (s, sign) in enumerate(sk.SIDES):
            ankle = at + [sign * 0.09, sk.ANKLE_Y, 0.0]
            p[J[f"{s}_knee"]], p[J[f"{s}_ankle"]] = sk.two_bone(p[J[f"{s}_hip"]], ankle, sk.THIGH, sk.SHANK, np.array([0, 0, 1.0]))
            p[J[f"{s}_toe"]] = p[J[f"{s}_ankle"]] + sk.FOOT
            out = sk.rz(sign * 8.0)
            upper, fore = out @ sk.rx(-lift(t)) @ DOWN, out @ sk.rx(-lift(t) - 10) @ DOWN
            p[J[f"{s}_elbow"]] = p[J[f"{s}_shoulder"]] + sk.UPPER * upper
            p[J[f"{s}_wrist"]] = p[J[f"{s}_elbow"]] + sk.FORE * fore
            hands[f, i] = fore
    return {"pos": pos, "hands": hands}


def test_a_standing_body_passes():
    assert rules.run(motion(), planted=STILL, standing=True, hanging_arms=True) == []


def test_a_movement_that_goes_somewhere_and_is_no_loop():
    ease = lambda t: 3 * t**2 - 2 * t**3  # noqa: E731
    r = motion(90, ahead=lambda t: 0.6 * ease(t), lift=lambda t: 80 * ease(t))
    assert rules.run(r, loop=False) == []
    assert any("the loop jumps" in f or "pops" in f for f in rules.run(r))  # as a loop it would snap back


def shift(names, by, a=0, z=None):
    def change(r):
        for n in names:
            r["pos"][a:z, J[n]] += by
    return change


def mirror_joint(j, a, c):
    """Bend a middle joint the other way."""
    def change(r):
        p = r["pos"]
        ends, mid = p[:, J[a]] + (p[:, J[c]] - p[:, J[a]]) * 0.5, p[:, J[j]].copy()
        along = p[:, J[c]] - p[:, J[a]]
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        on = ends + ((mid - ends) * along).sum(-1, keepdims=True) * along
        p[:, J[j]] = 2 * on - mid
    return change


def bent_wrists(r):
    r["hands"] = np.roll(r["hands"], 1, axis=2) * [1, 0, 0] + [1.0, 0, 0]


UPPER_BODY = [n for n in sk.NAMES if not n.endswith(("ankle", "toe"))]
BROKEN = {
    "bone length": shift(["l_wrist"], [0, -0.05, 0]),
    "slides": shift(["r_ankle", "r_toe"], [0, 0, 0.03], 20, 40),
    "above the floor": shift(sk.NAMES, [0, 0.05, 0]),
    "below the floor": shift(sk.NAMES, [0, -0.05, 0]),
    "knee bends backwards": mirror_joint("l_knee", "l_hip", "l_ankle"),
    "elbow bends backwards": mirror_joint("r_elbow", "r_shoulder", "r_wrist"),
    "ankle dorsiflexion": shift(["l_toe"], [0, 0.16, -0.02]),
    "neck bend": shift(["head"], [0, -0.06, 0.12]),
    "wrist bend": bent_wrists,
    "shoulder shrug": shift(["l_shoulder"], [0, 0.08, 0]),
    "in trunk": shift(["l_elbow", "l_wrist"], [-0.25, 0, 0]),
    "in left thigh": lambda r: r["pos"].__setitem__((slice(None), J["l_wrist"]), r["pos"][:, J["l_knee"]]),
    "legs cross": shift(["l_ankle", "l_toe"], [-0.25, 0, 0]),
    "out of balance": shift(UPPER_BODY, [0, 0, 0.3]),
    "the loop jumps": shift(sk.NAMES, [0, 0, 0.2], 59),
    "pops": shift(sk.NAMES, [0, 0, 0.03], 30, 31),
}


@pytest.mark.parametrize("words", BROKEN)
def test_each_rule_catches_its_fault(words):
    r = motion()
    BROKEN[words](r)
    fails = rules.run(r, planted=STILL, standing=True, hanging_arms=True)
    assert any(words in f for f in fails), fails


@pytest.mark.parametrize("name, limit", limits.MAX.items())
def test_every_joint_limit_is_enforced(name, limit):
    found = {name: (limit + 1, limit, "left", 3)}
    assert rules.joint_fails(found, {}) == [f"left {name.replace('_', ' ')} {limit + 1:.0f} over {limit:.0f} at frame 3"]
    assert rules.joint_fails(found, {name: limit + 5}) == []
    assert set(rules.joints(motion())) == set(limits.MAX)


def test_the_body_stands_alone():
    """It imports only itself, numpy and the standard library, so it can be lifted out whole."""
    for path in HERE.glob("*.py"):
        if path.name.startswith("test_"):
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                assert node.level == 1, f"{path.name} imports from {node.module}"
            elif isinstance(node, ast.Import):
                for name in node.names:
                    top = name.name.split(".")[0]
                    assert top == "numpy" or top in sys.stdlib_module_names, f"{path.name} imports {name.name}"


def test_another_figure_is_only_another_file(tmp_path):
    """Other bone lengths need no code: the same standing body passes the same rules."""
    text = (HERE / "proportions.toml").read_text()
    for name, length in (("thigh", "0.4300"), ("upper_arm", "0.3000")):
        text = re.sub(rf"^{name} = .*", f"{name} = {length}", text, count=1, flags=re.MULTILINE)
    other = tmp_path / "tall.toml"
    other.write_text(text)
    assert proportions.load(other)["thigh"] == 0.43
    code = "from human import test_human as t, skeleton as sk; assert sk.THIGH == 0.43; t.test_a_standing_body_passes()"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=HERE.parent,
                   env={**os.environ, "HUMAN_PROPORTIONS": str(other)})
