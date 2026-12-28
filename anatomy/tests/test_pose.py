"""The traps in turning positions into rotations: sides, signs and straight limbs."""

import pytest

np = pytest.importorskip("numpy", reason="needs `uv run --group mesh`")
pytest.importorskip("scipy")

from scipy.spatial.transform import Rotation  # noqa: E402

from atlas import pose  # noqa: E402

J = pose.J


def body():
    """A made-up symmetrical character."""
    out = {"spine1": (0, 0.1, 0), "spine2": (0, 0.12, 0), "spine3": (0, 0.09, 0), "neck": (0, 0.2, 0),
           "head": (0, 0.1, 0.02)}
    for s, x in (("l", 1), ("r", -1)):
        out |= {f"{s}_hip": (0.08 * x, -0.09, 0), f"{s}_knee": (0, -0.4, 0), f"{s}_ankle": (0, -0.4, 0),
                f"{s}_toe": (0, -0.08, 0.14), f"{s}_collar": (0.05 * x, 0.12, 0),
                f"{s}_shoulder": (0.11 * x, -0.02, 0), f"{s}_elbow": (0, -0.27, 0), f"{s}_wrist": (0, -0.27, 0)}
    return out


def posed(local: dict, frames: int = 1):
    quats = np.tile([0.0, 0, 0, 1], (frames, 22, 1))
    for name, rotvecs in local.items():
        quats[:, J[name]] = Rotation.from_rotvec(np.radians(rotvecs)).as_quat()
    return pose.forward(body(), np.zeros((frames, 3)) + [0, 1, 0], quats)


def test_neutral_is_nothing():
    _, quats = pose.solve(body(), posed({}))
    assert np.allclose(np.abs(quats[0] @ [0, 0, 0, 1]), 1)


@pytest.mark.parametrize("side", "lr")
def test_elbows_bend_forward_and_knees_back(side):
    p = posed({f"{side}_elbow": [-90, 0, 0], f"{side}_knee": [90, 0, 0]})[0]
    assert p[J[f"{side}_wrist"], 2] > p[J[f"{side}_elbow"], 2] + 0.2
    assert p[J[f"{side}_ankle"], 2] < p[J[f"{side}_knee"], 2] - 0.3


def mirrored(quats):
    """The same pose seen in a mirror: swap sides, and turn the rotations over."""
    out = quats.copy()
    for name in pose.NAMES:
        other = {"l_": "r_", "r_": "l_"}.get(name[:2])
        out[:, J[name]] = quats[:, J[other + name[2:] if other else name]] * [1, -1, -1, 1]
    return out


def test_left_and_right_solve_as_mirror_images():
    p = posed({"l_shoulder": [-40, 30, 20], "l_elbow": [-70, 0, 0], "l_hip": [-50, 10, 15], "l_knee": [60, 0, 0]})
    flipped = p * [-1, 1, 1]
    for name in pose.NAMES:
        if name.startswith("l_"):
            left, right = J[name], J["r_" + name[2:]]
            flipped[:, [left, right]] = flipped[:, [right, left]]
    _, straight = pose.solve(body(), p)
    _, other = pose.solve(body(), flipped)
    assert np.allclose(np.abs(np.sum(mirrored(straight) * other, axis=2)), 1, atol=1e-6)


def test_the_twist_of_a_bent_arm_comes_from_its_bend_plane():
    twist = Rotation.from_rotvec(np.radians([0, 60, 0]))
    p = posed({"l_shoulder": [0, 60, 0], "l_elbow": [-90, 0, 0]})
    _, quats = pose.solve(body(), p)
    found = Rotation.from_quat(quats[0, J["l_shoulder"]])
    assert np.degrees((found * twist.inv()).magnitude()) < 1e-3


@pytest.mark.parametrize("limb, joint, bend", [("arm", "shoulder", "elbow"), ("leg", "hip", "knee")])
def test_a_limb_that_straightens_does_not_jump(limb, joint, bend):
    """Twisted 60 degrees, bent, straight for a while, bent again: millimetre noise throughout."""
    angles = np.r_[np.linspace(60, 0, 20), np.zeros(20), np.linspace(0, 60, 20)]
    frames = len(angles)
    sign = -1 if bend == "elbow" else 1
    quats = np.tile([0.0, 0, 0, 1], (frames, 22, 1))
    quats[:, J[f"l_{joint}"]] = Rotation.from_rotvec(np.radians([0, 60, 0])).as_quat()
    quats[:, J[f"l_{bend}"]] = Rotation.from_rotvec(np.radians(np.c_[sign * angles, 0 * angles, 0 * angles])).as_quat()
    p = pose.forward(body(), np.zeros((frames, 3)), quats)
    noisy = np.round(p + np.random.default_rng(1).uniform(-0.0004, 0.0004, p.shape), 3)
    root, solved = pose.solve(body(), noisy, loop=False)
    assert pose.steps(solved, loop=False).max() < 8
    assert np.linalg.norm(pose.forward(body(), root, solved) - noisy, axis=2).max() < 0.002
    middle = Rotation.from_quat(solved[30, J[f"l_{joint}"]])
    assert np.degrees((middle * Rotation.from_rotvec(np.radians([0, -60, 0]))).magnitude()) < 8


def test_an_arm_straight_all_the_way_has_no_twist_of_its_own():
    _, quats = pose.solve(body(), posed({"l_shoulder": [-90, 0, 0]}, 3))
    found = Rotation.from_quat(quats[0, J["l_shoulder"]])
    assert np.degrees((found * Rotation.from_rotvec(np.radians([90, 0, 0]))).magnitude()) < 1e-3


def test_an_arm_passing_overhead_does_not_jump():
    """Straight down to straight up, where the smallest turn from hanging is not defined."""
    lift = np.linspace(0, 360, 181)[:-1]
    quats = np.tile([0.0, 0, 0, 1], (len(lift), 22, 1))
    swing = Rotation.from_rotvec(np.radians(np.c_[-lift, 0 * lift, 0 * lift]))
    quats[:, J["l_shoulder"]] = swing.as_quat()
    bend = 40 * np.clip(np.cos(np.radians(lift)), 0, 1)     # bent low down, straight overhead
    quats[:, J["l_elbow"]] = Rotation.from_rotvec(np.radians(np.c_[-bend, 0 * bend, 0 * bend])).as_quat()
    p = pose.forward(body(), np.zeros((len(lift), 3)), quats)
    _, solved = pose.solve(body(), p)
    assert pose.steps(solved).max() < 6
