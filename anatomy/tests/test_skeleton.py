"""The skeleton definition: mirrored sides, the sign of every axis, and the views of it."""

import csv
import json
import subprocess
import sys

import pytest

np = pytest.importorskip("numpy", reason="needs `uv run --group mesh`")
pytest.importorskip("trimesh")

from scipy.spatial.transform import Rotation  # noqa: E402

from atlas import pose, skeleton  # noqa: E402
from atlas.paths import ATLAS, ROOT  # noqa: E402

S = skeleton.load()
JOINTS = S["joints"]
FLIP = np.array([-1, 1, 1])

# What a positive turn does to the end of the link, written here apart from the generator.
# "out" is away from the body's middle. (joint, movement, direction of the end's motion)
SIGNS = [("glenohumeral", "flexion", "front"), ("glenohumeral", "abduction", "out"), ("elbow", "flexion", "front"),
         ("wrist", "flexion", "front"), ("wrist", "radial_deviation", "out"), ("mcp_2", "flexion", "front"),
         ("hip", "flexion", "front"), ("hip", "abduction", "out"), ("knee", "flexion", "back"),
         ("ankle", "dorsiflexion", "up"), ("mtp_2", "extension", "up"), ("sternoclavicular", "elevation", "up"),
         ("sternoclavicular", "protraction", "front"), ("acromioclavicular", "upward_rotation", None)]


def test_joints_hang_together():
    seen = {"root"}
    for jid, joint in JOINTS.items():
        assert joint["parent"] in seen, jid
        assert joint["length"] > 0.003, jid
        for axis in joint["axes"]:
            assert abs(np.linalg.norm(axis["axis"]) - 1) < 1e-4
        seen.add(jid)
    assert set(S["links"]) == {"pelvis"} | {j["link"] for j in JOINTS.values()}


def test_left_and_right_are_mirror_images():
    lefts = [j for j in JOINTS if j.startswith("left_")]
    assert len(lefts) * 2 == sum(j.startswith(("left_", "right_")) for j in JOINTS)
    for jid in lefts:
        left, right = JOINTS[jid], JOINTS["right_" + jid[5:]]
        assert np.linalg.norm(np.array(left["position"]) * FLIP - right["position"]) < 0.007, jid    # the bones differ, SC by 6 mm
        for a, b in zip(left["axes"], right["axes"], strict=True):
            for movement in (a["positive"], a["negative"]):
                one = skeleton.turn(S, jid, movement, 10)[jid]
                other = skeleton.turn(S, "right_" + jid[5:], movement, 10)["right_" + jid[5:]]
                # A mirrored rotation: the axis keeps x and turns over y and z.
                assert np.degrees((Rotation.from_quat(one * np.array([1, -1, -1, 1]))
                                   * Rotation.from_quat(other).inv()).magnitude()) < 1.5, (jid, movement, b["positive"])


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("name, movement, direction", [s for s in SIGNS if s[2]])
def test_the_sign_of_an_axis(side, name, movement, direction):
    jid = f"{side}_{name}"
    point = f"{side}_mtp_2" if name == "ankle" else f"{jid}.end"      # the toes, not the heel behind the ankle
    moved = (skeleton.positions(S, skeleton.turn(S, jid, movement, 10))[point]
             - skeleton.positions(S, {})[point])
    out = 1 if side == "left" else -1
    wanted = {"front": (0, 0, 1), "back": (0, 0, -1), "up": (0, 1, 0), "out": (out, 0, 0)}[direction]
    assert moved @ wanted > 0.002, moved


def test_the_axes_agree_with_the_movement_table():
    """data/rig/movements.csv gives a rough direction per side: the second witness for the signs."""
    with open(ROOT / "data" / "rig" / "movements.csv", newline="") as f:
        table = {(r["joint"], r["movement"]): r for r in csv.DictReader(f)}
    checked = 0
    for jid, joint in JOINTS.items():
        for axis in joint["axes"]:
            for name in (axis["positive"], axis["negative"]):
                row = table.get((joint["type"], name))
                if not row or not row["axis_left"] or jid.endswith(("mcp_1", "ip_1")):    # the thumb bends across
                    continue
                side = "right" if jid.startswith("right_") else "left"
                nominal = pose.unit([float(x) for x in row[f"axis_{side}"].split()])
                sign = 1 if name == axis["positive"] else -1
                assert sign * np.array(axis["axis"]) @ nominal > 0.6, (jid, name)
                checked += 1
    assert checked > 100


def test_the_t_pose():
    at = skeleton.positions(S, S["t_pose"]["rotations"])
    g = skeleton.world(S, S["t_pose"]["rotations"])
    for side, out in (("left", 1), ("right", -1)):
        arm = at[f"{side}_wrist"] - at[f"{side}_glenohumeral"]
        assert arm[0] * out > 0.5 and np.abs(arm[1:]).max() < 0.02
        leg = at[f"{side}_ankle"] - at[f"{side}_hip"]
        assert leg[1] < -0.75 and np.abs(leg[[0, 2]]).max() < 0.02
        w, m2, m5 = (np.array(JOINTS[f"{side}_{n}"]["position"]) for n in ("wrist", "mcp_2", "mcp_5"))
        palm = pose.unit(np.cross(m5 - w, m2 - w)) * out
        assert palm @ [0, 0, 1] > 0.3          # at rest the palm faces forward, more or less
        assert g[f"{side}_wrist"].apply(palm)[1] < -0.9


def random_frame(seed):
    rng = np.random.default_rng(seed)
    quats = Rotation.random(22, rng=rng).as_quat()
    small = Rotation.from_rotvec(rng.uniform(-0.3, 0.3, (22, 3))).as_quat()
    trunk = [pose.J[n] for n in ("pelvis", "spine1", "spine2", "spine3")]
    quats[trunk] = small[trunk]
    return quats


def test_to_the_full_skeleton_and_back_keeps_the_22_points():
    quats = random_frame(3)
    back = skeleton.reduce(S, skeleton.expand(S, quats))
    assert np.allclose(np.abs(np.sum(back * quats, axis=1)), 1, atol=1e-9)


def test_the_full_skeleton_has_the_figures_points_where_the_figure_has_them():
    """Positions, not only rotations there and back: the atlas man posed both ways. The character is the
    mean of left and right, the skeleton is not: they differ by that much."""
    offsets, root = skeleton.character("atlas_man"), np.array(S["root"]["position"])
    for seed in range(4):
        quats = random_frame(seed)
        figure = pose.forward(offsets, root[None], quats[None])[0]
        full = skeleton.points(S, skeleton.expand(S, quats), root)
        assert np.linalg.norm(figure - full, axis=1).max() < 0.007


def test_joint_centres_are_those_of_the_rig():
    """One source: where rig.json turns a bone about a point, the skeleton's joint is that point."""
    rig = json.loads((ATLAS / "rig.json").read_text())
    centres = {tuple(np.round(step["pivot"]["value"][side], 4))
               for m in rig["movements"] for step in m["steps"] if "pivot" in step for side in ("left", "right")}
    ours = ("sternoclavicular", "acromioclavicular", "glenohumeral", "elbow", "radioulnar", "wrist",
            "thumb_carpometacarpal", "metacarpophalangeal", "hip", "knee", "patellofemoral", "ankle", "subtalar",
            "metatarsophalangeal", "lumbar_spine", "thoracic_spine", "cervical_spine", "atlanto_occipital",
            "temporomandibular")
    for jid, joint in JOINTS.items():
        if joint["type"] in ours:
            assert tuple(np.round(joint["position"], 4)) in centres, jid


def test_every_bone_shape_is_on_exactly_one_link():
    shapes = [m for b in json.loads((ATLAS / "skeleton.json").read_text()) for m in b["mesh"]["value"].values()]
    on = [m for link in S["links"].values() for m in link["meshes"]]
    assert sorted(on) == sorted(shapes)


def test_the_neutral_figure_is_straight():
    at = skeleton.positions(S, skeleton.expand(S, np.tile([0.0, 0, 0, 1], (22, 1))))
    for side in ("left", "right"):
        for a, b, c in (("glenohumeral", "elbow", "wrist"), ("hip", "knee", "ankle")):
            upper = at[f"{side}_{b}"] - at[f"{side}_{a}"]
            lower = at[f"{side}_{c}"] - at[f"{side}_{b}"]
            assert pose.unit(upper) @ [0, -1, 0] > 0.999999 and pose.unit(lower) @ [0, -1, 0] > 0.999999


def test_both_characters_round_trip():
    """Another character is other lengths: the same rotations give its points, and are found again."""
    quats = np.tile([0.0, 0, 0, 1], (1, 22, 1))
    for name, turned in {"shoulder": [-60, 20, 30], "hip": [-70, 0, 10], "elbow": [-80, 0, 0],
                         "knee": [90, 0, 0]}.items():
        for side in "lr":
            quats[0, pose.J[f"{side}_{name}"]] = Rotation.from_rotvec(np.radians(turned)).as_quat()
    for name in sorted(p.stem for p in (skeleton.FOLDER / "characters").glob("*.json")):
        offsets = skeleton.character(name)
        points = pose.forward(offsets, np.zeros((1, 3)), quats)
        root, solved = pose.solve(offsets, points, loop=False)
        assert np.linalg.norm(pose.forward(offsets, root, solved) - points, axis=2).max() < 0.001, name


def test_every_muscle_bone_is_on_a_link_or_listed():
    bones = {b for link in S["links"].values() for b in link["bones"]}
    for group in ("ilium", "ischium", "pubis", "ribs", "cervical_vertebrae", "thoracic_vertebrae", "lumbar_vertebrae"):
        assert group not in S["muscle_bones_without_a_link"]
    assert "humerus" in bones and "biceps_brachii" in str(S["links"]["left_radius"]["muscles"])
    assert ATLAS.is_dir()


def test_committed_files_are_what_the_generator_makes():
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "make_skeleton.py"), "--check"], cwd=ROOT,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
