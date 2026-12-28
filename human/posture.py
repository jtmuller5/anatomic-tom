"""What the body is doing, read off its joints: one value per frame, degrees or metres.

`r` is a motion: {"pos": (frames, 22, 3), "hands": (frames, 2, 3)}, hands being which way each one points.
"""
import numpy as np

from . import skeleton as sk
from .skeleton import J


def _u(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _angle(a, b):
    return np.degrees(np.arccos(np.clip((_u(a) * _u(b)).sum(-1), -1, 1)))


def joint(r, name):
    return r["pos"][:, J[name]]


def frames(r):
    """Pelvis and chest frames: (left, up, front) axes per frame."""
    out = {}
    for key, low, high, a, b in (("pelvis", "pelvis", "spine1", "l_hip", "r_hip"),
                                 ("chest", "spine3", "neck", "l_collar", "r_collar")):
        up = _u(joint(r, high) - joint(r, low))
        left = joint(r, a) - joint(r, b)
        left = _u(left - up * (left * up).sum(-1, keepdims=True))
        out[key] = (left, up, np.cross(left, up))
    return out


def knee_flexion(r, s):
    return _angle(joint(r, f"{s}_knee") - joint(r, f"{s}_hip"), joint(r, f"{s}_ankle") - joint(r, f"{s}_knee"))


def elbow_flexion(r, s):
    return _angle(joint(r, f"{s}_elbow") - joint(r, f"{s}_shoulder"),
                  joint(r, f"{s}_wrist") - joint(r, f"{s}_elbow"))


def knee_signed(r, s):
    """Knee bend about the pelvis's left axis: the shin going back is positive, a backwards knee negative."""
    thigh = joint(r, f"{s}_knee") - joint(r, f"{s}_hip")
    shin = joint(r, f"{s}_ankle") - joint(r, f"{s}_knee")
    left = frames(r)["pelvis"][0]
    return np.degrees(np.arctan2((np.cross(thigh, shin) * left).sum(-1), (thigh * shin).sum(-1)))


def elbow_signed(r, s):
    """Elbow bend about the chest's left axis, forearm coming forward positive.

    Only meaningful where the upper arm hangs by the trunk: positions alone
    can't say which way a raised upper arm is turned.
    """
    upper = joint(r, f"{s}_elbow") - joint(r, f"{s}_shoulder")
    fore = joint(r, f"{s}_wrist") - joint(r, f"{s}_elbow")
    left = frames(r)["chest"][0]
    return np.degrees(np.arctan2(-(np.cross(upper, fore) * left).sum(-1), (upper * fore).sum(-1)))


def arm_from_vertical(r, s):
    """Shoulder to wrist against straight down, seen from the side (the grip may be wider than the shoulders)."""
    arm = joint(r, f"{s}_wrist") - joint(r, f"{s}_shoulder")
    return np.degrees(np.arctan2(np.abs(arm[:, 2]), -arm[:, 1]))


def hip_angle(r, s):
    """The thigh forward (+, flexion) or back of the pelvis's downward line, seen from the side."""
    left, up, front = frames(r)["pelvis"]
    thigh = joint(r, f"{s}_knee") - joint(r, f"{s}_hip")
    return np.degrees(np.arctan2((thigh * front).sum(-1), -(thigh * up).sum(-1)))


def hip_flexion(r, s):
    return np.maximum(hip_angle(r, s), 0)


def hip_extension(r, s):
    return np.maximum(-hip_angle(r, s), 0)


def _ahead(r):
    """Level and forward of the hips: it holds for a foot bent under, unlike the toes' own direction."""
    across = joint(r, "l_hip") - joint(r, "r_hip")
    return _u(np.cross(across, [0.0, 1.0, 0.0]))


def shank_lean(r, s):
    shank = joint(r, f"{s}_knee") - joint(r, f"{s}_ankle")
    return np.degrees(np.arctan2((shank * _ahead(r)).sum(-1), shank[:, 1]))


def heel_raise(r, s):
    """How far the foot has pitched from flat, toes down positive."""
    foot = joint(r, f"{s}_toe") - joint(r, f"{s}_ankle")
    flat = np.arctan2(sk.FOOT[1], sk.FOOT[2])
    toward = np.where((foot * _ahead(r)).sum(-1) < 0, -1, 1)  # past upright the toes point back
    return np.degrees(flat - np.arctan2(foot[:, 1], toward * np.linalg.norm(foot[:, [0, 2]], axis=1)))


FLAT_FOOT = float(np.degrees(np.arccos(sk.FOOT[1] / np.linalg.norm(sk.FOOT))))  # shin to foot, standing flat


def ankle(r, s):
    """Shin against foot, dorsiflexion positive: the shortest way round, so lying down is no different."""
    if r.get("rolled"):  # on its side the leg is in no upright plane: read the two bones against each other
        shin = joint(r, f"{s}_knee") - joint(r, f"{s}_ankle")
        return FLAT_FOOT - _angle(shin, joint(r, f"{s}_toe") - joint(r, f"{s}_ankle"))
    return (shank_lean(r, s) - heel_raise(r, s) + 180) % 360 - 180


def ankle_dorsiflexion(r, s):
    return np.maximum(ankle(r, s), 0)


def ankle_plantarflexion(r, s):
    return np.maximum(-ankle(r, s), 0)


def shoulder_elevation(r, s):
    """The upper arm from hanging by the trunk (0) to overhead (180)."""
    return _angle(joint(r, f"{s}_elbow") - joint(r, f"{s}_shoulder"), -frames(r)["chest"][1])


def shoulder_extension(r, s):
    arm = _u(joint(r, f"{s}_elbow") - joint(r, f"{s}_shoulder"))
    return np.degrees(np.arcsin(np.clip(-(arm * frames(r)["chest"][2]).sum(-1), 0, 1)))


def elbow_flare(r, s):
    """How far the upper arm points out sideways from the trunk, seen along the trunk: 0 tucked, 90 flared."""
    left, up, front = frames(r)["chest"]
    arm = joint(r, f"{s}_elbow") - joint(r, f"{s}_shoulder")
    out = (arm * left).sum(-1) * (1 if s == "l" else -1)
    down = -(arm * up).sum(-1)
    return np.degrees(np.arctan2(np.maximum(out, 0), np.abs(down)))


def trunk_bend(r):
    """Chest against pelvis, seen from the side: flexion positive."""
    pelvis, chest = frames(r)["pelvis"], frames(r)["chest"]
    return np.degrees(np.arctan2((chest[1] * pelvis[2]).sum(-1), (chest[1] * pelvis[1]).sum(-1)))


def trunk_flexion(r, s):
    return np.maximum(trunk_bend(r), 0)


def trunk_extension(r, s):
    return np.maximum(-trunk_bend(r), 0)


def mid(r, a, b):
    return (joint(r, a) + joint(r, b)) / 2


def trunk_lean(r):
    line = joint(r, "neck") - joint(r, "pelvis")
    return np.degrees(np.arctan2(line[:, 2], line[:, 1]))


def thigh_below_parallel(r):
    """Knee height over hip height, metres: positive once the hips are under the knees."""
    return mid(r, "l_knee", "r_knee")[:, 1] - mid(r, "l_hip", "r_hip")[:, 1]


def forearm_from_vertical(r, s):
    """The forearm against upright, seen from the front."""
    fore = joint(r, f"{s}_wrist") - joint(r, f"{s}_elbow")
    return np.degrees(np.arctan2(np.abs(fore[:, 0]), np.abs(fore[:, 1])))


def body_bend(r, s):
    """Shoulder, hip and ankle against a straight line, seen from the side."""
    trunk = joint(r, f"{s}_hip") - joint(r, f"{s}_shoulder")
    legs = joint(r, f"{s}_ankle") - joint(r, f"{s}_hip")
    across = np.array([1.0, 0.0, 0.0])  # the hips are narrower than the shoulders, which is not a bend
    if r.get("rolled"):  # lying on a side the figure's left is not the room's
        across = frames(r)["pelvis"][0]
    return _angle(trunk - across * (trunk * across).sum(-1, keepdims=True),
                  legs - across * (legs * across).sum(-1, keepdims=True))


def both(fn):
    return lambda r: (fn(r, "l") + fn(r, "r")) / 2


def _against_pelvis(r, v):
    """A direction per frame in the pelvis's own axes: (left, up, front)."""
    return np.stack([(v * axis).sum(-1) for axis in frames(r)["pelvis"]], axis=-1)


def chest_turn(r):
    """The chest turned against the pelvis, degrees, positive to the figure's left."""
    left, up, front = frames(r)["chest"]
    return np.degrees(np.arctan2(_against_pelvis(r, front)[:, 0], _against_pelvis(r, left)[:, 0]))


def side_bend(r):
    """The chest bent sideways against the pelvis, degrees, positive to the figure's left. A bend
    forward or back reads 0."""
    up = frames(r)["chest"][1]
    return np.degrees(np.arcsin(np.clip(_against_pelvis(r, up)[:, 0], -1, 1)))


def _roll(r, part):
    """How far the pelvis or chest is rolled about its own long axis against the floor, degrees: face up
    0, on the left side 90, on the right -90, face down 180 (or -180). One wrap for every frame, so a
    place reads the same however the figure got there: 270 is always -90. An upright part (within 30
    degrees of vertical) has no roll and reads 0: pelvis_turn and chest_turn are its measures."""
    _, up, front = frames(r)[part]
    above = np.array([0.0, 1.0, 0.0]) - up * up[:, 1:2]
    lying = np.abs(up[:, 1]) < np.cos(np.radians(30))
    above = _u(np.where(lying[:, None], above, [0.0, 1.0, 0.0]))
    got = np.degrees(np.arctan2((front * np.cross(up, above)).sum(-1), (front * above).sum(-1)))
    return np.where(lying, got, 0.0)


def _prone(r, part):
    """The same roll counted from face down, degrees: face down 0, turned to the figure's left positive. For a figure that lies on its front; 0 while the part is upright."""
    roll, up = _roll(r, part), frames(r)[part][1]
    lying = np.abs(up[:, 1]) < np.cos(np.radians(30))
    return np.where(lying, (roll % 360) - 180, 0.0)


def pelvis_prone(r):
    return _prone(r, "pelvis")


def chest_prone(r):
    return _prone(r, "chest")


def pelvis_roll(r):
    return _roll(r, "pelvis")


def chest_roll(r):
    return _roll(r, "chest")


def pelvis_turn(r):
    """How far the pelvis has turned about the upright since the first frame, degrees, left positive."""
    left = frames(r)["pelvis"][0]
    heading = np.degrees(np.arctan2(-left[:, 2], left[:, 0]))
    return (heading - heading[0] + 180) % 360 - 180


def pelvis_shift(r):
    """How far the pelvis is from where it starts, metres."""
    return np.linalg.norm(joint(r, "pelvis") - joint(r, "pelvis")[0], axis=1)


def toe_out(r, s):
    """The foot turned out from straight ahead, seen from above, degrees."""
    foot = joint(r, f"{s}_toe") - joint(r, f"{s}_ankle")
    return np.degrees(np.arctan2(foot[:, 0] * (1 if s == "l" else -1), foot[:, 2]))


def hip_abduction(r, s):
    """The thigh out of the pelvis's fore-and-aft plane, away from the other one positive."""
    left = frames(r)["pelvis"][0]
    thigh = _u(joint(r, f"{s}_knee") - joint(r, f"{s}_hip"))
    return np.degrees(np.arcsin(np.clip((thigh * left).sum(-1) * (1 if s == "l" else -1), -1, 1)))


def grips(r):
    """Where each closed hand's middle is, per frame: (frames, 2, 3), left then right."""
    wrists = r["pos"][:, [J["l_wrist"], J["r_wrist"]]]
    return wrists + r["hands"] * sk.GRIP
