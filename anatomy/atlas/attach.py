"""Where each muscle attaches, computed from the record (which bone) and the shapes (where on it).

The rules and the numbers in them are here; `tools/attach.py` runs them.
"""

import collections
import csv
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from . import attach_extent, attach_landmarks
from .attach_geom import Meshes, Muscle, patch, pieces
from .paths import ATLAS, CANONICAL, ROOT

TOUCH = 0.005           # a shape this close to the named bone touches it
BAND = (0.003, 0.0025, 0.006)   # patch: within max(3 mm, gap + 2.5 mm) of the muscle, never over 6 mm
CLOSE = 0.002           # a gap this small can give high confidence
SHORT = 0.030           # a shape ending this far short is carried on to the bone, as approximate
MIRROR = 0.015          # left and right patch points farther apart than this, mirrored, are doubtful
SMALL_AREA = 30         # mm2
ORIGIN_UP_TO, INSERTION_FROM = 0.8, 0.6   # position along the muscle, 0 origin end, 1 insertion end
# Attachments the record describes as a long strip of bone, where fibres near the muscle's other end
# attach too: the end rule is not applied to them. Added after the model comparison showed the upper
# half of adductor magnus's insertion missing.
STRIPS = ("linea aspera", "dorsal surface")
HIP_PARTS = ("ilium", "ischium", "pubis")
SOFT = ("skin", "fascia", "aponeurosis", "ligament", "tendon", "raphe", "mucosa", "muscle", "eyeball",
        "tarsal_plate", "interosseous_membrane", "joint_capsule", "organ")
# Tendons the shapes are known to lack, in words for the viewer (muscle id contains, bone, sentence).
MISSING_TENDONS = (
    (("gastrocnemius", "soleus"), "calcaneus",
     "The 3D shape has no Achilles tendon, so there is no mark on the heel bone"),
)
UNDIRECTED = "The record does not say which of the two neighbouring bones is the origin, so nothing is marked"
ROLES = (("origin", "origins"), ("insertion", "insertions"))


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, cwd=ROOT)


def load_records(refs: list[str], regions: list[str] | None = None):
    """Muscle records by id. Each region comes from whichever ref (or the working tree) has most of it;
    a ref named on the command line wins a tie."""
    found: dict[str, dict[str, dict[str, str]]] = collections.defaultdict(dict)
    for path in sorted((ATLAS / "muscles").rglob("*.json")):
        found[path.parent.name].setdefault("working tree", {})[path.stem] = path.read_text()
    for ref in refs:
        names = git("ls-tree", "-r", "--name-only", ref, "data/atlas/muscles").split()
        for name in names:
            _, _, _, region, file = name.split("/")
            found[region].setdefault(ref, {})[file[:-5]] = git("show", f"{ref}:{name}")
    records, origin = {}, {}
    for region, by_ref in sorted(found.items()):
        if regions and region not in regions:
            continue
        order = ["working tree", *refs]
        ref = max(by_ref, key=lambda r: (len(by_ref[r]), order.index(r)))
        commit = git("rev-parse", "--short", "HEAD" if ref == "working tree" else ref).strip()
        origin[region] = {"ref": ref, "commit": commit, "records": len(by_ref[ref])}
        for muscle_id, text in by_ref[ref].items():
            records[muscle_id] = json.loads(text)
    return records, origin


def links_ref(name: str) -> str | None:
    """The git ref the shape links came from, or None (the working tree) when it is gone or was not one."""
    if name == "working tree":
        return None
    found = subprocess.run(["git", "cat-file", "-e", f"{name}:data/atlas/shape-matches.json"], cwd=ROOT,
                           capture_output=True)
    return name if found.returncode == 0 else None


class Atlas:
    """The shapes, and which of them stand for a muscle or a bone."""

    def __init__(self, meshes: Meshes | None = None, shapes_ref: str | None = None):
        """shapes_ref: read the muscle-to-shape links from a git ref that has more of them."""
        self.meshes = meshes or Meshes()
        read = lambda name: json.loads((ATLAS / name).read_text())
        links = json.loads(git("show", f"{shapes_ref}:data/atlas/shape-matches.json")) if shapes_ref \
            else read("shape-matches.json")
        self.matches = links["matched"]
        self.shapes = {s["file"]: s for s in read("shapes.json")}
        self.groups = json.loads((ROOT / "vocab" / "bone_groups.json").read_text())
        self.bones: dict[tuple[str, str], list[str]] = collections.defaultdict(list)
        self.bone_of: dict[str, str] = {}
        for bone in read("skeleton.json"):
            for side, path in bone["mesh"]["value"].items():
                self.bone_of[path] = bone["bone"]
                self.bones[bone["bone"], side].append(path)
        with CANONICAL.open() as handle:
            self.children = collections.defaultdict(list)
            for row in csv.DictReader(handle):
                if row["parent"]:
                    self.children[row["parent"]].append(row["id"])
        self._muscles: dict[tuple, Muscle | None] = {}

    def files(self, muscle_id: str) -> list[str]:
        if muscle_id in self.matches:
            return self.matches[muscle_id]["files"]
        return [f for child in self.children[muscle_id] for f in self.files(child)]

    def muscle(self, muscle_id: str, side: str) -> Muscle | None:
        if (muscle_id, side) not in self._muscles:
            files = [f for f in self.files(muscle_id) if self.shapes[f]["side"] in (side, "mid")
                     or (side == "mid")]
            self._muscles[muscle_id, side] = Muscle(
                [self.meshes.load(self.shapes[f]["mesh"]) for f in files]) if files else None
        return self._muscles[muscle_id, side]

    def resolve(self, bone: str, side: str) -> list[str]:
        """Bone shapes a record's bone name stands for, on one side."""
        names = [bone]
        if bone in HIP_PARTS:
            names = ["hip_bone"]
        names += [single for single, group in self.groups.items() if group == bone]
        sides = ("left", "right", "mid") if side == "mid" else (side, "mid")
        return [path for name in names for s in sides for path in self.bones.get((name, s), [])]


def seeds(atlas: Atlas, muscle: Muscle, record: dict, side: str):
    """Points at the origin end and the insertion end, and whether the two are told apart."""
    bones = {role: {p for a in record[key] for p in atlas.resolve(a["bone"]["value"], side)}
             for role, key in ROLES}
    touching: dict[str, dict[str, np.ndarray]] = {}
    for role, paths in bones.items():
        near = {p: muscle.tree.query(atlas.meshes.fine(p).vertices) for p in sorted(paths)}
        touching[role] = {p: muscle.points[at[gap <= TOUCH]] for p, (gap, at) in near.items() if gap.min() <= TOUCH}
        closest = min((float(gap.min()) for gap, _ in near.values()), default=9.0)
        if not touching[role] and closest <= SHORT:    # a tendon not quite there still marks the end
            touching[role] = {p: muscle.points[at[gap <= closest + 0.003]]
                              for p, (gap, at) in near.items() if gap.min() <= closest + 0.003}

    def away(role: str, paths: set[str]) -> np.ndarray:
        """For each bone this end touches, the 2% of those points farthest from the other end's bones.

        Bone by bone, so that each tendon of a muscle with several gets an end of its own.
        """
        ends = []
        for path, points in touching[role].items():
            d = np.min([cKDTree(atlas.meshes.fine(p).vertices).query(points)[0] for p in paths], axis=0)
            ends.append(points[d >= np.quantile(d, 0.98)])
        return np.vstack(ends)

    o, i = bones["origin"], bones["insertion"]
    only_o, only_i = o - i, i - o
    seed_o = away("origin", only_i) if touching["origin"] and only_i else None
    seed_i = away("insertion", only_o) if touching["insertion"] and only_o else None
    if seed_o is None and seed_i is not None:
        seed_o = muscle.farthest_from(seed_i)
    if seed_i is None and seed_o is not None:
        seed_i = muscle.farthest_from(seed_o)
    if seed_o is not None:
        return seed_o, seed_i, True
    # Neither end can be told by its bones: take the two far ends, and say so.
    first, second = muscle.ends()
    reference = only_o or only_i
    if reference:
        near = [min(cKDTree(atlas.meshes.fine(p).vertices).query(e)[0].min() for p in reference)
                for e in (first, second)]
        if (near[1] < near[0]) == bool(only_o):
            first, second = second, first
        return first, second, True
    return first, second, False


def candidates(atlas: Atlas, muscle: Muscle, path: str, role: str, position, strip: bool = False):
    """What one bone shape offers one end of a muscle: how close, and which vertices."""
    bone = atlas.meshes.fine(path)
    gap, near = muscle.tree.query(bone.vertices)
    t = position(muscle.points[near])
    at_end = t <= ORIGIN_UP_TO if role == "origin" else t >= INSERTION_FROM
    if strip:
        at_end = np.ones_like(at_end)
    contact = float(gap.min())
    if contact <= TOUCH:
        low, extra, high = BAND
        keep = gap <= min(high, max(low, contact + extra))
        if (keep & at_end).any():
            return "contact", contact, keep & at_end, True
    # Short of the bone: only the last tenth of the muscle may be carried on to it.
    s = position(muscle.points)
    tip = muscle.points[s <= 0.1 if role == "origin" else s >= 0.9]
    if len(tip):
        reach = cKDTree(tip).query(bone.vertices)[0]
        if reach.min() <= SHORT:
            return "projected", float(reach.min()), reach <= reach.min() + 0.005, True
    if contact <= TOUCH:
        return "contact", contact, gap <= min(BAND[2], max(BAND[0], contact + BAND[1])), False
    return None, contact, None, False


def compute(atlas: Atlas, records: dict, log=lambda *_: None):
    """Every patch, every attachment that got none and why, and shape-against-record conflicts."""
    patches, none, conflicts = [], [], []
    for muscle_id in sorted(records, key=lambda i: (records[i]["region"]["value"], i)):
        record = records[muscle_id]
        region = record["region"]["value"]
        log(region, muscle_id)
        sides = ("left", "right") if record["paired"]["value"] else ("mid",)
        # A shape that is bigger than the muscle (one multifidus for the whole spine) has ends that are
        # not this muscle's, so position along it says nothing.
        wider = atlas.matches.get(muscle_id, {}).get("covers_more")
        parent = record.get("parent", {}).get("value")
        # Both ends on the same bones: only the record's words can say which way the muscle runs.
        ends_bones = [{a["bone"]["value"] for a in record[key]} - set(SOFT) for _, key in ROLES]
        twice = ends_bones[0] & ends_bones[1]
        identical = ends_bones[0] == ends_bones[1]
        upper_origin = attach_extent.upper_is_origin(record) if twice else None
        for side in sides:
            muscle = atlas.muscle(muscle_id, side)
            ends = seeds(atlas, muscle, record, side) if muscle else None
            position = muscle.position(ends[0], ends[1]) if muscle else None
            for role, key in ROLES:
                wanted: dict[str, list[int]] = {}
                grouped: dict[int, list[str]] = {}
                for index, entry in enumerate(record[key]):
                    bone = entry["bone"]["value"]
                    paths = atlas.resolve(bone, side)
                    there = bool(paths)
                    # Of a group, only the ribs or vertebrae the words name.
                    paths = [p for p in paths if attach_extent.named_member(atlas.bone_of[p], entry)]
                    base = {"muscle": muscle_id, "region": region, "side": side, "role": role,
                            "entry": index, "bone": bone}
                    if there and not paths:
                        none.append(base | {"reason": "the atlas has no shape for the ones the record names"})
                    elif not paths:
                        soft = bone in SOFT
                        none.append(base | {"reason": f"attaches to {bone.replace('_', ' ')}: "
                                            + ("no bone patch" if soft else "no shape for it in the atlas")})
                    elif muscle is None:
                        none.append(base | {"reason": "the atlas has no shape for this muscle on this side"})
                    else:
                        grouped[index] = paths
                        for path in paths:
                            wanted.setdefault(path, []).append(index)
                got: set[int] = set()
                closest: dict[int, float] = {}
                for path, entries in wanted.items():
                    # A shape or a bone that spans the midline gives each side only its own half.
                    half = np.ones(len(atlas.meshes.fine(path).vertices), dtype=bool)
                    if side != "mid":
                        half = atlas.meshes.fine(path).vertices[:, 0] * (1 if side == "left" else -1) > -0.003
                    strip = [w for i in entries for w in STRIPS
                             if w in ((record[key][i].get("landmark") or {}).get("value") or "").lower()]
                    method, gap, keep, at_end = candidates(atlas, muscle, path, role, position, bool(wider))
                    if wider and method == "projected":
                        method = None
                    if strip and method == "contact":    # add the whole strip, whatever its position
                        more = candidates(atlas, muscle, path, role, position, True)[2]
                        if "linea aspera" in strip:     # on the back of the femur (Gray's OCR line 20636)
                            v = atlas.meshes.fine(path).vertices
                            more = more & (v[:, 2] < np.median(v[:, 2]) + 0.005)
                        keep, at_end = (keep | more, True) if at_end else (more, True)
                    shared = False
                    if method != "contact" and parent and atlas.files(parent) != atlas.files(muscle_id):
                        whole = atlas.muscle(parent, side)
                        if whole is not None:
                            w_ends = seeds(atlas, whole, records.get(parent, record), side)
                            found = candidates(atlas, whole, path, role, whole.position(w_ends[0], w_ends[1]))
                            if found[0] == "contact" and found[3]:
                                method, gap_w, keep, at_end = found
                                shared = True
                    for index in entries:
                        closest[index] = min(closest.get(index, 9), gap)
                    if method is None:
                        continue
                    name_of_bone = record[key][entries[0]]["bone"]["value"]
                    # Different processes at the two ends already tell them apart.
                    named = [processes(record, k, name_of_bone) for _, k in ROLES]
                    directed = (upper_origin is not None or identical) and name_of_bone in twice \
                        and not (all(named) and named[0] != named[1])
                    if directed:
                        if upper_origin is None:
                            got.update(entries)
                            none.extend({"muscle": muscle_id, "region": region, "side": side, "role": role,
                                         "entry": i, "bone": record[key][i]["bone"]["value"],
                                         "reason": UNDIRECTED} for i in entries
                                        if not any(n["muscle"] == muscle_id and n["side"] == side
                                                   and n["role"] == role and n["entry"] == i for n in none))
                            continue
                        # On each bone the origin leaves downward when the upper bone is the origin.
                        half_of_bone = "lower" if upper_origin == (role == "origin") else "upper"
                        low, extra, high = BAND
                        near = muscle.tree.query(atlas.meshes.fine(path).vertices)[0]
                        keep = (near <= min(high, max(low, gap + extra))) & attach_extent.side_of(
                            np.asarray(atlas.meshes.fine(path).vertices), half_of_bone)
                        at_end = True
                    single = not any(record[key][i]["bone"]["value"] in atlas.groups.values() for i in entries)
                    # A group such as "ribs" keeps only the members the muscle touches.
                    if method == "projected" and not single:
                        continue
                    bone = atlas.meshes.fine(path)
                    name = atlas.bone_of[path]
                    split = None
                    for i in entries:
                        label = (record[key][i].get("landmark") or {}).get("value")
                        mask = attach_landmarks.process(np.asarray(bone.vertices), bone.centroid[0], name,
                                                        label) if label else None
                        if mask is not None:
                            split = mask if split is None else split | mask
                    if split is not None:
                        if (keep & split).any():
                            keep = keep & split
                        else:
                            continue
                    named_part, lost = attach_extent.inside(bone, name, [record[key][i] for i in entries])
                    cut = outside = False
                    if named_part is not None and (keep & half).any():
                        if (keep & half & named_part).any():
                            cut = bool((keep & half & ~named_part).any())
                            keep = keep & named_part
                        else:
                            outside = True
                    # One member of a group, met only away from this end, is one the muscle passes.
                    other = {x for a in record["insertions" if role == "origin" else "origins"]
                             for x in atlas.resolve(a["bone"]["value"], side)}
                    if method == "contact" and not at_end and (not single or path in other):
                        continue
                    faces = pieces(bone, keep & half)
                    labels = [((record[key][i].get("landmark") or {}).get("value") or "").lower() for i in entries]
                    if name == "scapula" and all(labels) and not any("coracoid" in w for w in labels):
                        faces = without(bone, faces, side, "coracoid process")
                    if not len(faces):
                        continue
                    made = patch(bone, faces)
                    names = {record[key][i]["bone"]["value"] for i in entries}
                    why = []
                    level = "high"
                    if method == "projected":
                        level, _ = "low", why.append(f"the shape stops {gap * 1000:.0f} mm short of the bone")
                    elif shared:
                        level = "low"
                        why.append("this head's shape stops short; taken from the whole muscle's shared tendon")
                    else:
                        if not at_end:
                            level = "low"
                            why.append("the shape touches this bone only away from the expected end")
                        if directed:
                            level = "low"
                            why.append("origin and insertion are told apart as the lower and upper side of each bone")
                        elif not ends[2]:
                            level = "low"
                            why.append("both ends are on the same bone and cannot be told apart")
                        if wider:
                            level = "low"
                            why.append(f"the shape covers {wider}, so only the record's bone limits the patch")
                        if split is not None:
                            level = "low"
                            why.append("origin and insertion are told apart by the vertebra's processes")
                        if level == "high":
                            if gap > CLOSE:
                                why.append(f"the shape comes no closer than {gap * 1000:.1f} mm")
                            if made["area_mm2"] < SMALL_AREA:
                                why.append("very small contact")
                            if names & set(HIP_PARTS):
                                why.append("the hip bone is one shape, so the part named is not checked")
                            if not single:
                                why.append("the record names a group of bones, not which one")
                            if muscle_id not in atlas.matches:
                                why.append("shape joined from the muscle's parts")
                            if why:
                                level = "medium"
                        if len(names & set(HIP_PARTS)) > 1:
                            level = "low"
                            why.append("two parts of the hip bone are named and the patch may cover only one")
                    if cut:
                        level = "medium" if level == "high" else level
                        why.append("cut to the part of the bone the record names")
                    if outside:
                        level = "low"
                        why.append("the shape meets the bone only outside the part the record names")
                    if lost:
                        level = "low"
                        why.append("the record names a part of a ridge or line that cannot be placed, "
                                   "so the mark may cover too much")
                    checks = []
                    for i in entries:
                        item = record[key][i]
                        label = (item.get("landmark") or {}).get("value")
                        found = attach_landmarks.region(np.asarray(bone.vertices), side,
                                                        item["bone"]["value"], label) if label else None
                        if found:
                            d = cKDTree(np.asarray(bone.submesh([faces], append=True).vertices)).query(found[0])[0]
                            checks.append({"landmark": label, "mm": round(float(d.min()) * 1000, 1),
                                           "rule": f"gray1918 OCR line {found[1]}"})
                    if checks and max(c["mm"] for c in checks) > attach_landmarks.FAR * 1000:
                        level = "low"
                        why.append("the patch is far from where the named landmark is on the bone")
                    got.update(entries)
                    patches.append({"muscle": muscle_id, "region": region, "side": side, "role": role,
                                    "bone": name, "bone_fma": Path(path).stem, "entries": sorted(set(entries)),
                                    "record_bones": sorted(names),
                                    "method": "shared_tendon" if shared else method, "confidence": level,
                                    "gap_mm": round(gap * 1000, 1), "why": "; ".join(why),
                                    "landmarks": checks} | made)
                for index in grouped:
                    if index not in got:
                        bone = record[key][index]["bone"]["value"]
                        name, gap = bone.replace("_", " "), closest[index]
                        reason = missing(muscle_id, bone, gap) or (
                            f"the shape touches the {name}, but not at that end or not on the part named"
                            if gap <= TOUCH else
                            f"The 3D shape stops {gap * 1000:.0f} mm short of the {name}, so there is no mark there")
                        none.append({"muscle": muscle_id, "region": region, "side": side, "role": role,
                                     "entry": index, "bone": bone, "reason": reason})
                        if gap > TOUCH and not wider:
                            conflicts += conflict(atlas, muscle, record, side, role, index, position, gap)
    patches, dropped = drop_overlaps(keep_nearest_projection(patches))
    check_mirror(patches)
    none += one_sided(atlas, patches, none)
    for p in dropped:
        none.extend({"muscle": p["muscle"], "region": p["region"], "side": p["side"], "role": p["role"],
                     "entry": i, "bone": p["bone"],
                     "reason": f"origin and insertion cannot be told apart on the {p['bone'].replace('_', ' ')}"}
                    for i in p["entries"])
    return patches, none, conflicts


def processes(record: dict, key: str, bone: str) -> set[str]:
    """The vertebra processes that one end of a record names on a bone."""
    words = " ".join((a.get("landmark") or {}).get("value") or "" for a in record[key]
                     if a["bone"]["value"] == bone).lower()
    return {p for p in attach_landmarks.PROCESSES if p in words}


def missing(muscle_id: str, bone: str, gap: float) -> str | None:
    """The sentence for a tendon the shapes are known to lack."""
    for muscles, where, sentence in MISSING_TENDONS:
        if bone == where and gap > SHORT and any(m in muscle_id for m in muscles):
            return sentence
    return None


def one_sided(atlas: Atlas, patches: list[dict], none: list[dict]) -> list[dict]:
    """A reason for the side that has no patch where the other side has one."""
    have = {(p["muscle"], p["side"], p["role"], p["bone"]) for p in patches}
    said = {(n["muscle"], n["side"], n["role"], n["entry"], n["bone"]) for n in none}
    out = []
    for p in patches:
        other = {"left": "right", "right": "left"}.get(p["side"])
        bone = re.sub(r"^(left|right)_", "", p["bone"])
        if not other or (p["muscle"], other, p["role"], p["bone"]) in have:
            continue
        muscle = atlas.muscle(p["muscle"], other)
        paths = atlas.resolve(p["bone"], other)
        if muscle is None:
            why = "the atlas has no shape for this muscle on this side"
        elif not paths:
            why = "the atlas has no shape for this bone on this side"
        else:
            gap = min(float(muscle.tree.query(atlas.meshes.fine(q).vertices)[0].min()) for q in paths) * 1000
            why = (f"this side's shape stops {gap:.1f} mm short of it" if gap > TOUCH * 1000 else
                   "this side's shape meets it only at the other end, outside the part named, "
                   "or too little to tell the two ends apart")
        for entry in p["entries"]:
            if (p["muscle"], other, p["role"], entry, bone) not in said:
                said.add((p["muscle"], other, p["role"], entry, bone))
                out.append({"muscle": p["muscle"], "region": p["region"], "side": other, "role": p["role"],
                            "entry": entry, "bone": bone,
                            "reason": f"Marked on the {p['side']} only: {why}"})
    return out


def keep_nearest_projection(patches: list[dict]) -> list[dict]:
    """Several shapes can share a bone name (costal cartilages, discs, sternum pieces). A short shape
    is carried on to the nearest of them only, and to none where another is actually touched."""
    named: dict[tuple, list[dict]] = collections.defaultdict(list)
    for p in patches:
        named[p["muscle"], p["side"], p["role"], p["bone"]].append(p)
    gone: set[int] = set()
    for group in named.values():
        short = sorted((p for p in group if p["method"] == "projected"), key=lambda p: p["gap_mm"])
        gone.update(id(p) for p in (short if len(short) < len(group) else short[1:]))
    return [p for p in patches if id(p) not in gone]


def check_mirror(patches: list[dict]) -> None:
    """Left and right are computed apart, so where they disagree at least one is wrong."""
    named: dict[tuple, list[dict]] = collections.defaultdict(list)
    for p in patches:
        named[p["muscle"], p["role"], p["bone"]].append(p)
    for group in named.values():
        for p in group:
            if p["side"] == "mid":
                continue
            # Several shapes can share a bone name (costal cartilages), so take the nearest mirror image.
            mirrored = np.array(p["point"]) * [-1, 1, 1]
            apart = min((float(np.linalg.norm(mirrored - q["point"])) * 1000
                         for q in group if q["side"] not in (p["side"], "mid")), default=None)
            p["mirror_mm"] = None if apart is None else round(apart, 1)
            why = "found on one side only" if apart is None else \
                f"left and right points are {apart:.0f} mm apart" \
                if apart > MIRROR * 1000 else None
            if why:
                p["confidence"] = "low"
                p["why"] = "; ".join(w for w in (p["why"], why) if w)


def without(bone, faces: np.ndarray, side: str, landmark: str) -> np.ndarray:
    """Leave out the pieces of a patch that sit on a process the record does not name.

    A muscle can rest on the coracoid process on its way past (the deltoid does), which the shapes
    cannot tell from an attachment; the record can.
    """
    if not len(faces):
        return faces
    spot = cKDTree(attach_landmarks.region(np.asarray(bone.vertices), side, "scapula", landmark)[0])
    inside = np.isin(bone.face_adjacency, faces).all(axis=1)
    groups = trimesh.graph.connected_components(bone.face_adjacency[inside], nodes=faces, min_len=1)
    kept = [g for g in groups if spot.query(bone.triangles_center[g])[0].min() > 0.008]
    return np.sort(np.concatenate(kept)) if kept else faces


def overlap(a: dict, b: dict) -> float:
    """The share of the smaller patch that lies within 3 mm of the other."""
    small, large = sorted((a, b), key=lambda p: p["area_mm2"])
    surface = trimesh.Trimesh(large["vertices"], large["triangles"], process=False)
    points = trimesh.Trimesh(small["vertices"], small["triangles"], process=False).sample(200, seed=0)
    return float((trimesh.proximity.closest_point(surface, points)[1] < 0.003).mean())


def drop_overlaps(patches: list[dict]):
    """Where one muscle's origin and insertion fall on the same spot of a bone, neither is known."""
    ends: dict[tuple, dict] = collections.defaultdict(dict)
    for p in patches:
        ends[p["muscle"], p["side"], p["bone_fma"]][p["role"]] = p
    drop = []
    for pair in ends.values():
        if len(pair) == 2 and overlap(pair["origin"], pair["insertion"]) > 0.5:
            drop += pair.values()
    gone = {id(p) for p in drop}
    return [p for p in patches if id(p) not in gone], drop


def conflict(atlas, muscle, record, side, role, index, position, gap):
    """The named bone is out of reach: does that end of the shape rest on some other bone?"""
    s = position(muscle.points)
    tip = muscle.points[s <= 0.1 if role == "origin" else s >= 0.9]
    if not len(tip):
        return []
    tree = cKDTree(tip)
    near = []
    for (name, where), paths in atlas.bones.items():
        if where not in (side, "mid") and side != "mid":
            continue
        for path in paths:
            d = tree.query(atlas.meshes.fine(path).vertices)[0].min()
            if d <= CLOSE:
                near.append((round(float(d) * 1000, 1), name))
    if not near:
        return []
    named = record["origins" if role == "origin" else "insertions"][index]
    return [{"muscle": record["id"], "region": record["region"]["value"], "side": side, "role": role,
             "record_bone": named["bone"]["value"], "landmark": (named.get("landmark") or {}).get("value"),
             "record_gap_mm": round(gap * 1000), "shape_touches": [n for _, n in sorted(set(near))]}]
