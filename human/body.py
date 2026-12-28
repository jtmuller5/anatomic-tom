"""The figure as solids, for what passes through what and for where its weight is."""
import numpy as np

from . import skeleton as sk
from .skeleton import J

# (from, to, radius at each end): the capsules a figure is drawn with
LIMBS = {f"{side} {name}": (f"{s}_{a}", f"{s}_{b}", r0, r1)
         for s, side in (("l", "left"), ("r", "right"))
         for name, a, b, r0, r1 in (("upper arm", "shoulder", "elbow", 0.053, 0.040),
                                    ("forearm", "elbow", "wrist", 0.037, 0.029),
                                    ("thigh", "hip", "knee", 0.089, 0.060),
                                    ("shin", "knee", "ankle", 0.056, 0.040))}
# half depth of the trunk at these joints, front to back
TRUNK = (("pelvis", 0.105), ("spine1", 0.100), ("spine2", 0.097), ("spine3", 0.108), ("neck", 0.060))

# segment masses as fractions of the body and where each one's centre lies from its first joint
# towards its second (after de Leva 1996)
MASSES = [("pelvis", "spine1", .112, .5), ("spine1", "spine3", .163, .5), ("spine3", "neck", .160, .5),
          ("neck", "head", .069, 1.0)] + [
    (f"{s}_{a}", f"{s}_{b}", mass, at) for s in "lr" for a, b, mass, at in
    (("shoulder", "elbow", .027, .58), ("elbow", "wrist", .016, .46), ("wrist", "wrist", .006, 0.0),
     ("hip", "knee", .142, .41), ("knee", "ankle", .043, .45), ("ankle", "toe", .014, .5))]
HEEL_BEHIND_ANKLE, TOE_BEYOND_JOINT = 0.05, 0.07


def along(a, b, n=13):
    return a + (b - a) * np.linspace(0, 1, n)[:, None]


def limb(pos, name):
    """(points, radii) down one limb of one frame."""
    a, b, r0, r1 = LIMBS[name]
    return along(pos[J[a]], pos[J[b]]), np.linspace(r0, r1, 13)


def trunk(pos):
    """(points, half depths) down the trunk and the head of one frame."""
    pts, radii = [], []
    for (a, r0), (b, r1) in zip(TRUNK, TRUNK[1:]):
        pts.append(along(pos[J[a]], pos[J[b]], 6))
        radii.append(np.linspace(r0, r1, 6))
    return np.vstack(pts), np.hstack(radii)


def local(points, box):
    """Points from the box's centre, along its own axes."""
    out = points - np.array(box["centre"])
    return out @ sk.rx(box["tilt"]) if box.get("tilt") else out


def support(points, radii, box):
    """(clear, off): how far the nearest of these spheres that lies over a face is from the box, and,
    when none does, how far the nearest is past the face's edge (metres)."""
    out = np.abs(local(points, box)) - np.array(box["size"]) / 2
    past = np.sort(np.maximum(out, 0), axis=1)[:, 1]  # outside along two axes: beyond an edge
    over = past <= 1e-9
    if not over.any():
        return np.inf, float(past.min())
    return float((np.linalg.norm(np.maximum(out[over], 0), axis=1) - radii[over]).min()), 0.0


def box_depth(points, radii, box):
    """How far spheres along a line go into a box (negative: clear of it).

    A box may `tilt`, in degrees about the left-right axis through its centre (as skeleton.rx).
    """
    points, half = local(points, box), np.array(box["size"]) / 2
    outside = np.linalg.norm(points - np.clip(points, -half, half), axis=1)
    inside = (half - np.abs(points)).min(axis=1)
    return float(np.where(inside > 0, inside + radii, radii - outside).max())


SPHERES = {"pelvis": ("pelvis", 0.105), "chest": ("spine3", 0.108), "head": ("head", sk.RADIUS["head"])}


def parts(pos, name):
    """The solids a description may name as resting on something: [(points, radii), ...], each of which must."""
    if name.split()[-1] in ("shoulders", "shoulder"):
        which = {"left": "l", "right": "r"}.get(name.split()[0], "lr")
        return [(pos[J[f"{s}_shoulder"]][None], np.array([0.053])) for s in which]
    if name in SPHERES:
        joint, radius = SPHERES[name]
        return [(pos[J[joint]][None], np.array([radius]))]
    if name == "buttocks":  # they follow the hips: a sit-up rolls on them while the pelvis joint lifts
        return [(pos[J[f"{s}_hip"]][None], np.array([0.104])) for s in "lr"]
    if name.split()[-1] in ("hips", "hip"):  # the side of it: what a figure lying on its side rests on
        which = {"left": "l", "right": "r"}.get(name.split()[0], "lr")
        return [(pos[J[f"{s}_hip"]][None], np.array([sk.HIP_RADIUS])) for s in which]
    if name == "back":
        return [trunk(pos)]
    if name.split()[-1] in ("hands", "hand"):
        which = {"left": "l", "right": "r"}.get(name.split()[0], "lr")
        return [(pos[J[f"{s}_wrist"]][None], np.array([0.03])) for s in which]
    if name.split()[-1] in ("feet", "foot"):
        which = {"left": "l", "right": "r"}.get(name.split()[0], "lr")
        return [(along(pos[J[f"{s}_ankle"]] - [0, sk.ANKLE_Y - 0.03, 0], pos[J[f"{s}_toe"]], 5), np.full(5, 0.03))
                for s in which]
    kind = name.split()[-1].rstrip("s")  # "thighs", "left thigh", "shins", "forearms", "upper arms"
    kind = "upper arm" if kind == "arm" else kind
    sides = [name.split()[0]] if name.split()[0] in ("left", "right") else ["left", "right"]
    return [limb(pos, f"{side} {kind}") for side in sides]


def depth(a, ra, b, rb):
    """How far two strings of spheres go into each other."""
    gap = np.linalg.norm(a[:, None] - b[None], axis=2)
    return float((ra[:, None] + rb[None] - gap).max())


def balance(pos, hands_at, load):
    """Per frame, how far the weight (body plus `load` bodyweights at the hands) is inside the feet, front to back."""
    weight = sum(m for _, _, m, _ in MASSES)
    body = sum(m * (pos[:, J[a]] + (pos[:, J[b]] - pos[:, J[a]]) * at) for a, b, m, at in MASSES) / weight
    both = (body + load * hands_at) / (1 + load)
    heel = np.mean([pos[:, J[f"{s}_ankle"], 2] for s in "lr"], axis=0) - HEEL_BEHIND_ANKLE
    toe = np.mean([pos[:, J[f"{s}_toe"], 2] for s in "lr"], axis=0) + TOE_BEYOND_JOINT
    return both[:, 2] - heel, toe - both[:, 2]
