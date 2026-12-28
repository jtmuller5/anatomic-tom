"""The skeleton definition (data/skeleton/skeleton.json): pose it, and go to and from the 22 points.

A pose is {joint id: quaternion x y z w, relative to the parent}; a joint left out is at rest.
The pelvis link's own rotation goes under "root".
"""

import json

import numpy as np
from scipy.spatial.transform import Rotation

from . import pose
from .paths import ROOT

FOLDER = ROOT / "data" / "skeleton"
SIDES = {"l": "left", "r": "right"}
TRUNK = ("pelvis", "spine1", "spine2", "spine3")
# Joints that turn with one figure segment: joint name without side -> figure point without side.
SEGMENT = {"sternoclavicular": "collar", "acromioclavicular": "collar", "glenohumeral": "shoulder",
           "elbow": "elbow", "radioulnar": "elbow", "wrist": "wrist", "thumb_carpometacarpal": "wrist",
           "carpometacarpal_5": "wrist", "mcp": "wrist", "ip": "wrist", "pip": "wrist", "dip": "wrist",
           "hip": "hip", "patellofemoral": "hip", "knee": "knee", "ankle": "ankle", "subtalar": "ankle",
           "mtp": "toe", "toe_ip": "toe", "toe_pip": "toe", "toe_dip": "toe"}


def load(folder=FOLDER) -> dict:
    return json.loads((folder / "skeleton.json").read_text())


def character(name: str, folder=FOLDER) -> dict:
    return json.loads((folder / "characters" / f"{name}.json").read_text())["offsets"]


def spine_levels(skeleton: dict) -> list[str]:
    return [j for j, d in skeleton["joints"].items() if d["type"].endswith("_spine")]


def rotation(local: dict, jid: str) -> Rotation:
    return Rotation.from_quat(local[jid]) if jid in local else Rotation.identity()


def world(skeleton: dict, local: dict) -> dict:
    """World rotation of every joint's link, and of "root"."""
    out = {"root": rotation(local, "root")}
    for jid, joint in skeleton["joints"].items():       # parents come first
        out[jid] = out[joint["parent"]] * rotation(local, jid)
    return out


def positions(skeleton: dict, local: dict, root=None) -> dict:
    """Where every joint is, plus "<joint>.end" for the far end of its link."""
    g = world(skeleton, local)
    base = np.array(skeleton["root"]["position"])
    at = {"root": base if root is None else np.array(root, float)}
    rest = {"root": base}
    for jid, joint in skeleton["joints"].items():
        parent = joint["parent"]
        rest[jid] = np.array(joint["position"])
        at[jid] = at[parent] + g[parent].apply(rest[jid] - rest[parent])
    for jid, joint in skeleton["joints"].items():
        at[f"{jid}.end"] = at[jid] + g[jid].apply(np.array(joint["end"]) - rest[jid])
    return at


def turn(skeleton: dict, jid: str, movement: str, degrees: float) -> dict:
    """The pose with one joint turned by a named movement from rest."""
    for axis in skeleton["joints"][jid]["axes"]:
        for sign, name in ((1, axis["positive"]), (-1, axis["negative"])):
            if name == movement:
                return {jid: Rotation.from_rotvec(sign * np.radians(degrees) * np.array(axis["axis"])).as_quat()}
    raise KeyError(f"{jid} has no movement {movement}")


def segment(skeleton: dict, jid: str) -> str:
    """The figure point whose rotation a joint follows (not for spine levels)."""
    kind = skeleton["joints"][jid]["type"]
    if kind == "cervical_spine":
        return "neck"
    if kind == "atlanto_occipital" or kind == "temporomandibular":
        return "head"
    side, rest = jid.split("_", 1)
    rest = rest.rstrip("_12345") if rest != "carpometacarpal_5" else rest
    return f"{side[0]}_{SEGMENT[rest]}"


def expand(skeleton: dict, quats: np.ndarray) -> dict:
    """One frame of the figure's 22 local quaternions to a pose of the full skeleton."""
    g22 = [None] * 22
    for j, parent in enumerate(pose.PARENT):
        local = Rotation.from_quat(quats[j])
        g22[j] = local if parent < 0 else g22[parent] * local
    neutral = world(skeleton, skeleton["figure_neutral"]["rotations"])
    levels = spine_levels(skeleton)
    # The level each trunk point sits at: from there up to the next point, the spine turns as one.
    starts = [levels.index(skeleton["points"][n]) for n in TRUNK]
    full = {"root": g22[0]}
    for jid, joint in skeleton["joints"].items():
        if joint["type"] in ("lumbar_spine", "thoracic_spine"):
            level = levels.index(jid)
            turned = g22[pose.J[TRUNK[sum(level >= s for s in starts) - 1]]]
        else:
            turned = g22[pose.J[segment(skeleton, jid)]]
        full[jid] = turned * neutral[jid]
    return {jid: (full[joint["parent"]].inv() * full[jid]).as_quat()
            for jid, joint in skeleton["joints"].items()} | {"root": full["root"].as_quat()}


def points(skeleton: dict, local: dict, root=None) -> np.ndarray:
    """Where the figure's 22 points are on the posed skeleton."""
    at = positions(skeleton, local, root)
    return np.array([at[skeleton["points"][n]] for n in pose.NAMES])


def reduce(skeleton: dict, local: dict) -> np.ndarray:
    """A pose of the full skeleton to the figure's 22 local quaternions.

    Lost: the spine's curve between the four trunk points, the blade on the collarbone, the
    forearm's turn, fingers and thumb, the subtalar joint, toes other than the second, and
    the jaw. See docs/SKELETON.md.
    """
    g = world(skeleton, local)
    neutral = world(skeleton, skeleton["figure_neutral"]["rotations"])
    source = dict(skeleton["points"]) | {"pelvis": "root"}
    g22 = [g[source[n]] * neutral.get(source[n], Rotation.identity()).inv() for n in pose.NAMES]
    return np.array([(g22[p].inv() * g22[j] if p >= 0 else g22[j]).as_quat() for j, p in enumerate(pose.PARENT)])
