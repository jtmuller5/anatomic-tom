"""Do the joint surfaces stay together while each movement plays?

    uv run --group mesh python tools/check_joints.py [--out data/rig/joint-check.csv]

The poses come from web/src/pose.ts, through tools/pose_matrices.mjs, so this
measures what the viewer draws. For each pair of bones that move against each
other, at five points of each movement:

- gap: how much farther apart the two joint faces are than at rest (mm). The
  faces are the points within 4 mm of the other bone at rest; the mean distance
  of each face to the other bone is taken, and the smaller of the two counts,
  so a ball turning away under a socket that stays put is not a gap.
- overlap: how much deeper one bone goes into the other than at rest (mm).
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh

from rig_bones import ROOT, load

DATA = ROOT / "data" / "atlas"
FACE = 0.004

# (joint, the bone that holds, the bone that moves). "n" runs over the fingers or toes.
PAIRS = [
    ("head on neck", "occipital", "cervical_vertebra_1"),
    ("jaw", "temporal", "mandible"),
    ("sternoclavicular", "sternum", "clavicle"),
    ("acromioclavicular", "scapula", "clavicle"),
    ("blade on ribs", "ribs", "scapula"),
    ("shoulder", "scapula", "humerus"),
    ("elbow, ulna", "humerus", "ulna"),
    ("elbow, radius", "humerus", "radius"),
    ("radioulnar", "ulna", "radius"),
    ("wrist", "radius", "scaphoid"),
    ("wrist, lunate", "radius", "lunate"),
    ("thumb base", "trapezium", "metacarpal_1"),
    ("finger base n", "metacarpal_n", "hand_proximal_phalanx_n"),
    ("finger middle n", "hand_proximal_phalanx_n", "hand_middle_phalanx_n"),
    ("thumb end", "hand_proximal_phalanx_1", "hand_distal_phalanx_1"),
    ("hip", "hip_bone", "femur"),
    ("knee", "femur", "tibia"),
    ("kneecap", "femur", "patella"),
    ("ankle", "tibia", "talus"),
    ("subtalar", "talus", "calcaneus"),
    ("talonavicular", "talus", "navicular"),
    ("toe base n", "metatarsal_n", "foot_proximal_phalanx_n"),
]
VERTEBRAE = ([f"cervical_vertebra_{n}" for n in range(1, 8)] + [f"thoracic_vertebra_{n}" for n in range(1, 13)]
             + [f"lumbar_vertebra_{n}" for n in range(1, 6)] + ["sacrum"])
PAIRS += [("spine level", below, above) for above, below in zip(VERTEBRAE, VERTEBRAE[1:])]


def poses() -> list:
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "poses.json"
        subprocess.run(["node", "--experimental-transform-types", "--no-warnings",
                        str(ROOT / "tools" / "pose_matrices.mjs"), str(DATA), str(out)], check=True, cwd=ROOT)
        return json.loads(out.read_text())


class Side:
    """The shapes of one bone on one side, joined into one surface at any pose."""

    def __init__(self, bones: list, names: list[str], side: str):
        self.parts = [b for b in bones if b.bone in names and b.side in (side, "mid")]

    def at(self, frame: dict) -> trimesh.Trimesh:
        meshes = []
        for bone in self.parts:
            mesh = bone.surface.copy()
            matrix = frame.get(f"{bone.side}:{bone.mesh}")
            if matrix:
                mesh.apply_transform(np.array(matrix).reshape(4, 4).T)  # three.js is column by column
            meshes.append(mesh)
        return trimesh.util.concatenate(meshes)


def samples(mesh: trimesh.Trimesh) -> np.ndarray:
    return np.vstack([mesh.vertices, trimesh.sample.sample_surface(mesh, 1200, seed=0)[0]])


def measure(a: Side, b: Side, frames: list[dict]) -> tuple[float, float, float] | None:
    """Rest distance, worst gap and worst overlap (mm), or None if the two move as one."""
    if not a.parts or not b.parts:
        return None

    def matrix(frame: dict, side: Side):
        return frame.get(f"{side.parts[0].side}:{side.parts[0].mesh}")

    if all(matrix(f, a) == matrix(f, b) for f in frames):
        return None
    rest = (a.at({}), b.at({}))
    points = [samples(rest[0]), samples(rest[1])]
    faces, near, depth = [], [], []
    for i in (0, 1):
        _, gap, _ = trimesh.proximity.closest_point(rest[1 - i], points[i])
        face = gap <= max(FACE, np.quantile(gap, 0.02))
        faces.append(face)
        near.append(gap[face].mean())
        # How deep each point already is at rest; positive is inside.
        depth.append(max(0.0, float(trimesh.proximity.signed_distance(rest[1 - i], points[i][face]).max())))
    closest = float(trimesh.proximity.closest_point(rest[1], points[0])[1].min())
    worst_gap, worst_overlap = 0.0, 0.0
    for frame in frames:
        meshes = (a.at(frame), b.at(frame))
        apart, deeper = [], []
        for i, part in enumerate((a, b)):
            # The same points, carried by the same matrices as their bone.
            moved_points = samples(meshes[i])[faces[i]]
            other = meshes[1 - i]
            apart.append(trimesh.proximity.closest_point(other, moved_points)[1].mean() - near[i])
            inside = trimesh.proximity.signed_distance(other, samples(meshes[i]))
            deeper.append(max(0.0, float(inside.max())) - depth[i])
        worst_gap = max(worst_gap, min(apart))
        worst_overlap = max(worst_overlap, max(deeper))
    return closest * 1000, worst_gap * 1000, worst_overlap * 1000


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "rig" / "joint-check.csv")
    args = parser.parse_args()
    bones = load(DATA)
    ribs = [f"rib_{n}" for n in range(1, 13)]
    pairs = []
    for joint, one, two in PAIRS:
        for n in range(1, 6) if joint.endswith(" n") else [None]:
            if n == 1 and joint == "finger middle n":
                continue
            names = [(ribs if x == "ribs" else [x.replace("_n", f"_{n}") if n else x]) for x in (one, two)]
            pairs.append((joint.replace(" n", f" {n}") if n else joint, names))

    rows = []
    for move in poses():
        sides = ("left", "right") if move["sides"] == "bone" else ("left",)
        for joint, (one, two) in pairs:
            found = []
            for side in sides:
                a, b = Side(bones, one, side), Side(bones, two, side)
                result = measure(a, b, move["frames"])
                if result:
                    found.append(result)
            if not found:
                continue
            joint_name = f"{two[0]} on {one[0]}" if joint == "spine level" else joint
            rest, gap, overlap = (max(f[i] for f in found) for i in range(3))
            rows.append({"joint": move["joint"], "movement": move["movement"], "pair": joint_name,
                         "rest_mm": f"{rest:.1f}", "gap_mm": f"{gap:.1f}", "overlap_mm": f"{overlap:.1f}"})
        print(move["joint"], move["movement"], flush=True)

    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
