"""The figure's 22 joints and how to place them.

y is up, the figure faces +z, its left is +x. Metres and degrees. How long the bones are is in
proportions.toml; how far the trunk goes is in limits.toml.
"""
import numpy as np

from . import limits, proportions

NAMES = ["pelvis", "l_hip", "r_hip", "spine1", "l_knee", "r_knee", "spine2", "l_ankle", "r_ankle",
         "spine3", "l_toe", "r_toe", "neck", "l_collar", "r_collar", "head", "l_shoulder",
         "r_shoulder", "l_elbow", "r_elbow", "l_wrist", "r_wrist"]
J = {n: i for i, n in enumerate(NAMES)}
PARENT = [-1, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 12, 13, 14, 16, 17, 18, 19]
SIDES = (("l", 1.0), ("r", -1.0))

_P = proportions.load()
HIP, HEAD, COLLAR, CLAVICLE, FOOT = (np.array(_P[k]) for k in ("hip", "head", "collar", "clavicle", "foot"))
SPINE = tuple(_P["spine"])
NECK, THIGH, SHANK, UPPER, FORE, GRIP = (_P[k] for k in ("neck", "thigh", "shank", "upper_arm", "forearm", "grip"))
ANKLE_Y = -_P["foot"][1]                     # ankle height over a flat foot; the toe joint is at 0
RADIUS = _P["radius"]                        # rough capsules, for the quick collision checks
HIP_RADIUS = _P["hip_radius"]                # the side of the hip, what a figure lying on its side rests on
CHEST_TURN, SIDE_BEND, ROLL = (limits.TRUNK[k] for k in ("chest_turn", "side_bend", "roll"))


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0])


def rx(deg):
    """Turn about the left-right axis; positive tips "up" forward."""
    a = np.radians(deg)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


def ry(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


def rz(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def angle(a, b):
    return float(np.degrees(np.arccos(np.clip(np.dot(unit(a), unit(b)), -1, 1))))


def two_bone(root, target, l1, l2, pole):
    """The middle joint and end of a two-bone limb reaching for target, bent towards pole.

    The bones keep their lengths: a target out of reach is approached, not reached.
    """
    d = target - root
    dist = np.linalg.norm(d)
    reach = min(max(dist, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-6)
    u = unit(d)
    side = pole - u * np.dot(pole, u)
    side = unit(side if np.linalg.norm(side) > 1e-6 else np.cross(u, [1.0, 0.0, 0.0]))
    along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
    out = np.sqrt(max(l1 * l1 - along * along, 0.0))
    mid = root + u * along + side * out
    end = root + u * reach
    return mid, end


def turned(chest_turn, side_bend, share):
    """This share of the chest's side bend, then of its turn, both positive to the figure's left."""
    return rz(-side_bend * share) @ ry(chest_turn * share)


def torso(pos, pelvis, lean, spine=0.0, neck=0.0, shrug=0.0, protract=0.0, twist=0.0, chest_turn=0.0, side_bend=0.0, roll=0.0):
    """Place pelvis, spine, neck, head, collars, shoulders and hips into pos.

    lean tips the pelvis forward; spine adds forward bend over the three spine
    bones (negative arches); neck bends the neck and head from the chest; shrug
    and protract raise and bring forward the shoulders, in degrees at the collar.
    chest_turn and side_bend move the chest against the pelvis, a third more at
    each spine joint; the pelvis and the bone above it stay with the hips.
    An angle past the spine's range raises ValueError.
    Returns the pelvis and chest rotations.
    """
    for name, got, most in (("chest_turn", chest_turn, CHEST_TURN), ("side_bend", side_bend, SIDE_BEND)):
        if abs(got) > most + 1e-6:
            raise ValueError(f"{name} {got:.1f} degrees is past what a spine does: {most:.0f} either way")
    if abs(roll) > ROLL + 1e-6:
        raise ValueError(f"roll {roll:.1f} degrees is past lying on a side: {ROLL:.0f} either way")
    moved = chest_turn != 0 or side_bend != 0
    base = ry(twist) @ rx(lean)
    if roll:
        base = base @ ry(roll)
    pos[J["pelvis"]] = pelvis
    for name, sign in SIDES:
        pos[J[f"{name}_hip"]] = pelvis + base @ (HIP * [sign, 1, 1])
    at, turn = pelvis, base
    for i, (joint, length) in enumerate(zip(("spine1", "spine2", "spine3"), SPINE)):
        if i:
            turn = base @ rx(spine * i / 2)
            if moved:
                turn = turn @ turned(chest_turn, side_bend, i / 3)
        at = at + turn @ np.array([0, length, 0])
        pos[J[joint]] = at
    chest = base @ rx(spine)
    if moved:
        chest = chest @ turned(chest_turn, side_bend, 1.0)
    pos[J["neck"]] = at + chest @ np.array([0, NECK, 0])
    pos[J["head"]] = pos[J["neck"]] + chest @ rx(neck) @ HEAD
    for name, sign in SIDES:
        collar = at + chest @ (COLLAR * [sign, 1, 1])
        girdle = ry(-sign * protract) @ rz(sign * shrug)
        pos[J[f"{name}_collar"]] = collar
        pos[J[f"{name}_shoulder"]] = collar + chest @ girdle @ (CLAVICLE * [sign, 1, 1])
    return base, chest
