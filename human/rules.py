"""What any movement of a body has to keep to, whatever it is for.

    fails = rules.run(motion, planted={"l_toe": [[0, 1]], "r_toe": [[0, 1]]})

A motion is {"pos": (frames, 22, 3), "hands": (frames, 2, 3)} at 30 frames a second. `at` turns a frame
into words for a message; `allow` raises a limit by name, for a movement that means to pass it.
"""
import numpy as np

from . import body
from . import limits as lim
from . import posture as m
from . import skeleton as sk
from .skeleton import J

BONE_MM = 2.0                     # a bone's length may be off by this much
SLIDE_MM = 3.0                    # a planted part may drift this far
FLOOR_MM = 5.0                    # a planted foot is this near the floor
KNEE_BACK, ELBOW_BACK = 5.0, 5.0  # degrees past straight that rounding may show
BALANCE_MM = 20.0                 # the weight stays this far inside heel and toe
DEEP_MM = 5.0                     # further into each other than this is through, not touching
ACCEL_MOST = 12.0                 # mm per frame per frame, about 11 m/s2: a joint that pops
FEET_APART = 0.06                 # legs whose ankles are nearer than this, or past each other, cross


def frame_name(f):
    return f"frame {f}"


def side(name):
    """"l_toe" -> "left toe"."""
    return {"l_": "left ", "r_": "right "}.get(name[:2], "") + name[2 if name[1] == "_" else 0:]


def window(start, end, count):
    """The frames of a window given in fractions of the movement."""
    return np.arange(int(np.ceil(start * count)), min(int(np.floor(end * count)) + 1, count))


def track(r, name):
    if name.endswith("_grip"):
        return m.grips(r)[:, 0 if name[0] == "l" else 1]
    return r["pos"][:, J[name]]


# ---- the body itself

def bones(r):
    """How far each bone is off its length at worst, mm."""
    pos = r["pos"]
    want = {("pelvis", "spine1"): sk.SPINE[0], ("spine1", "spine2"): sk.SPINE[1], ("spine2", "spine3"): sk.SPINE[2],
            ("spine3", "neck"): sk.NECK, ("neck", "head"): np.linalg.norm(sk.HEAD)}
    for s in "lr":
        want |= {(f"{s}_hip", f"{s}_knee"): sk.THIGH, (f"{s}_knee", f"{s}_ankle"): sk.SHANK,
                 (f"{s}_ankle", f"{s}_toe"): np.linalg.norm(sk.FOOT),
                 ("spine3", f"{s}_collar"): np.linalg.norm(sk.COLLAR),
                 (f"{s}_collar", f"{s}_shoulder"): np.linalg.norm(sk.CLAVICLE),
                 (f"{s}_shoulder", f"{s}_elbow"): sk.UPPER, (f"{s}_elbow", f"{s}_wrist"): sk.FORE}
    return {f"{a}-{b}": float(np.abs(np.linalg.norm(pos[:, J[a]] - pos[:, J[b]], axis=1) - length).max() * 1000)
            for (a, b), length in want.items()}


def bone_fails(worst):
    return [f"bone length off by {worst:.1f} mm"] if worst > BONE_MM else []


def joints(r):
    """(measured most, limit, side, frame) for every joint limit."""
    out = {}
    for name, most in lim.MAX.items():
        both = np.array([getattr(m, name)(r, s) for s in "lr"])
        s, f = np.unravel_index(both.argmax(), both.shape)
        out[name] = (float(both.max()), most, ("left", "right")[s], int(f))
    return out


def joint_fails(found, allow, at=frame_name):
    return [f"{who} {k.replace('_', ' ')} {got:.0f} over {most:.0f} at {at(f)}"
            for k, (got, most, who, f) in found.items() if got > allow.get(k, most) + 0.5]


def backwards(r, at=frame_name, elbows=False):
    """Knees bent the wrong way; and elbows, where the upper arm hangs so that positions can tell."""
    fails = []
    for name, fn, most in [("knee", m.knee_signed, KNEE_BACK)] + [("elbow", m.elbow_signed, ELBOW_BACK)] * elbows:
        for s, label in (("l", "left"), ("r", "right")):
            values = fn(r, s)
            f = int(values.argmin())
            if values[f] < -most:
                fails.append(f"{label} {name} bends backwards {-values[f]:.0f} degrees at {at(f)}")
    return fails


def posture(r, allow, at=frame_name):
    """Wrists, shrug and neck: most over the movement, per side."""
    pos = r["pos"]
    chest = m.frames(r)["chest"]
    hands = m.grips(r)
    found = []
    head = sk.unit(sk.HEAD)
    rest = np.degrees(np.arcsin(sk.CLAVICLE[1] / np.linalg.norm(sk.CLAVICLE)))
    lean = lambda v: np.degrees(np.arctan2((v * chest[2]).sum(-1), (v * chest[1]).sum(-1)))  # noqa: E731
    neck = lean(pos[:, J["head"]] - pos[:, J["neck"]]) - np.degrees(np.arctan2(head[2], head[1]))
    found.append(("neck_bend", "", np.abs(neck)))
    for i, (s, label) in enumerate((("l", "left "), ("r", "right "))):
        hand = hands[:, i] - pos[:, J[f"{s}_wrist"]]
        fore = pos[:, J[f"{s}_wrist"]] - pos[:, J[f"{s}_elbow"]]
        found.append(("wrist_bend", label, np.array([sk.angle(a, b) for a, b in zip(hand, fore)])))
        clavicle = pos[:, J[f"{s}_shoulder"]] - pos[:, J[f"{s}_collar"]]
        up = (clavicle * chest[1]).sum(-1) / np.linalg.norm(sk.CLAVICLE)
        found.append(("shoulder_shrug", label, np.degrees(np.arcsin(np.clip(up, -1, 1))) - rest))
    fails = []
    for key, label, values in found:
        f, most = int(values.argmax()), allow.get(key, lim.POSTURE[key])
        if values[f] > most + 0.5:
            fails.append(f"{label}{key.replace('_', ' ')} at {at(f)}: {values[f]:.0f} degrees, "
                         f"{values[f] - most:.0f} over {most:.0f}")
    return fails


# ---- the body against itself and the floor

def segments(a0, a1, b0, b1, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p, q = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
    return p[:, None] - q[None]


def clear(a0, a1, b0, b1, radius, chest=None):
    """Gap between a capsule and a segment; the trunk is wider across than deep."""
    d = segments(a0, a1, b0, b1)
    if chest is not None:
        local = d @ np.stack(chest, axis=1)
        d = local * [0.10 / 0.15, 1.0, 1.0]
    return float(np.linalg.norm(d, axis=-1).min() - radius)


def self_overlaps(pos, chest, limbs):
    """(name, metres deep) of each part in one frame that may not go into another, or under the floor.

    pos: the 22 joints; chest: its left, up and front axes; limbs: name -> body.limb(pos, name).
    """
    P = {n: pos[i] for n, i in J.items()}
    spine = [(P["pelvis"], P["spine2"]), (P["spine2"], P["neck"])]
    for s, label in (("l", "left"), ("r", "right")):
        # the arm may lie against the side; only going into the trunk counts
        for part, a, b, rad in (("forearm", "elbow", "wrist", sk.RADIUS["forearm"]),
                                ("upper arm", "shoulder", "elbow", sk.RADIUS["upper_arm"])):
            lo = P[f"{s}_{a}"] if part == "forearm" else (P[f"{s}_shoulder"] + P[f"{s}_elbow"]) / 2
            for t0, t1 in spine:
                gap = clear(lo, P[f"{s}_{b}"], t0, t1, 0.0, chest) - sk.RADIUS["torso"] * 0.6 - rad * 0.5
                yield f"{label} {part} in trunk", -gap
        for arm in ("forearm", "upper arm"):
            for leg in ("thigh", "shin"):
                for other in ("left", "right"):
                    yield f"{label} {arm} in {other} {leg}", body.depth(*limbs[f"{label} {arm}"], *limbs[f"{other} {leg}"])
    for n, p in P.items():
        yield f"{side(n)} below the floor", -0.012 - p[1]


def overlaps(r):
    """Worst (depth in mm, frame) of each pair of self_overlaps."""
    chest, out = m.frames(r)["chest"], {}
    for f, pos in enumerate(r["pos"]):
        limbs = {name: body.limb(pos, name) for name in body.LIMBS}
        for name, deep in self_overlaps(pos, [axis[f] for axis in chest], limbs):
            if deep * 1000 > out.get(name, (0.0, 0))[0]:
                out[name] = (deep * 1000, f)
    return out


def overlap_fails(found, allow, at=frame_name):
    return [f"{k} by {v:.0f} mm at {at(f)}"
            for k, (v, f) in found.items() if v > allow.get(k.replace(" ", "_"), DEEP_MM)]


def legs_cross(r, at=frame_name):
    left = m.frames(r)["pelvis"][0]
    between = ((r["pos"][:, J["l_ankle"]] - r["pos"][:, J["r_ankle"]]) * left).sum(-1)
    f = int(between.argmin())
    if between[f] >= FEET_APART:
        return []
    return [f"the legs cross at {at(f)}: the left ankle is "
            f"{(FEET_APART - between[f]) * 1000:.0f} mm too far to the right"]


# ---- what is planted, and the weight over it

def slides(r, planted):
    """Largest movement in mm of each thing said to stay put, over its windows."""
    out = {}
    count = len(r["pos"])
    for name, windows in planted.items():
        worst = 0.0
        for start, end in windows:
            part = track(r, name)[window(start, end, count)]
            worst = max(worst, float(np.linalg.norm(part - part[0], axis=1).max() * 1000))
        out[name] = worst
    return out


def slide_fails(found):
    return [f"{side(k)} slides {v:.1f} mm" for k, v in found.items() if v > SLIDE_MM]


def floor(r, planted, heels_up=None, ground=0.0, at=frame_name):
    """A planted foot is on the ground, heel too, unless heels_up names those frames."""
    fails = []
    count = len(r["pos"])
    for s in "lr":
        down = np.zeros(count, bool)
        for start, end in planted.get(f"{s}_toe", []):
            down[window(start, end, count)] = True
        up = np.zeros(count, bool)
        for start, end in (heels_up or {}).get(s, []):
            up[window(start, end, count)] = True
        for part, joint, height, frames in (("toes", f"{s}_toe", 0.0, down),
                                            ("heel", f"{s}_ankle", sk.ANKLE_Y, down & ~up)):
            if not frames.any():
                continue
            off = np.where(frames, r["pos"][:, J[joint], 1] - height - ground, 0.0)
            f = int(np.abs(off).argmax())
            if abs(off[f]) > FLOOR_MM / 1000:
                fails.append(f"{side(s + '_' + part)} {abs(off[f]) * 1000:.0f} mm {'above' if off[f] > 0 else 'below'}"
                             f" the floor at {at(f)}")
    return fails


def balance(r, load=0.0):
    """(least margin in mm of the weight inside the feet, front to back; the nearer edge; frame).

    For a body that stands still on both feet and faces +z. load: bodyweights carried in the hands.
    """
    behind, ahead = body.balance(r["pos"], m.grips(r).mean(axis=1), load)
    f = int(np.minimum(behind, ahead).argmin())
    return float(min(behind[f], ahead[f]) * 1000), "heels" if behind[f] < ahead[f] else "toes", f


def balance_fails(found, at=frame_name):
    if not found or found[0] >= BALANCE_MM:
        return []
    margin, edge, f = found
    return [f"out of balance at {at(f)}: the weight is {margin:.0f} mm inside the {edge} (needs {BALANCE_MM:.0f})"]


# ---- how it moves

def seam(r):
    """The step from the last frame to the first, and the largest change of step, against the loop's own."""
    step = np.linalg.norm(np.diff(r["pos"], axis=0, append=r["pos"][:1]), axis=2).max(axis=1)
    jerk = np.abs(np.diff(step, append=step[:1]))
    return {"seam_mm": float(step[-1] * 1000), "largest_step_mm": float(step.max() * 1000),
            "largest_step_change_mm": float(jerk.max() * 1000)}


def seam_fails(loop):
    if loop["seam_mm"] > 1.2 * loop["largest_step_mm"] or loop["largest_step_change_mm"] > 25:
        return [f"the loop jumps: {loop}"]
    return []


def acceleration(r, loop=True):
    """mm per frame per frame, (frames, joints). The ends of a movement that is no loop have none."""
    pos = r["pos"]
    accel = np.linalg.norm(np.roll(pos, -1, 0) - 2 * pos + np.roll(pos, 1, 0), axis=2) * 1000
    if not loop:
        accel[[0, -1]] = 0.0
    return accel


def pops(accel, most=ACCEL_MOST, at=frame_name):
    """No joint pops from one frame to the next."""
    f, j = np.unravel_index(accel.argmax(), accel.shape)
    if accel[f, j] <= most:
        return []
    limb = sk.NAMES[j].replace("l_", "left ").replace("r_", "right ")
    where = f"{at(int(f))} (frame {f})" if at is not frame_name else at(int(f))
    return [f"the {limb} pops at {where}: {accel[f, j]:.0f} mm per frame per frame, over {most:.0f}"]


def run(r, planted=None, heels_up=None, ground=0.0, loop=True, standing=False, load=0.0, hanging_arms=False,
        allow=None, at=frame_name):
    """Every rule here on one motion: what fails, in words. Empty when a body could do it.

    planted: joint (or "l_grip") -> windows as fractions, [[0, 1]] for throughout. standing: hold the weight
    over the feet too. hanging_arms: the upper arms hang by the trunk, so a backwards elbow shows.
    """
    planted, allow = planted or {}, allow or {}
    fails = bone_fails(max(bones(r).values())) + slide_fails(slides(r, planted))
    fails += floor(r, planted, heels_up, ground, at) + backwards(r, at, hanging_arms)
    fails += joint_fails(joints(r), allow, at) + posture(r, allow, at)
    fails += overlap_fails(overlaps(r), allow, at)
    if not allow.get("legs_cross"):
        fails += legs_cross(r, at)
    if standing:
        fails += balance_fails(balance(r, load), at)
    if loop:
        fails += seam_fails(seam(r))
    return fails + pops(acceleration(r, loop), allow.get("acceleration", ACCEL_MOST), at)
