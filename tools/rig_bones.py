"""The committed bone shapes, and the joint landmarks we find on them.

Frame: +X the body's left, +Y up, +Z front, metres.
"""

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent.parent
SIDES = ("left", "right")
ORDINALS = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth").split()


@dataclass
class Bone:
    bone: str
    name: str
    side: str
    mesh: str
    surface: trimesh.Trimesh

    @property
    def key(self) -> str:
        return f"{self.bone}:{self.mesh}"


def load(data: Path) -> list[Bone]:
    """Read the GLBs through Node, which has the meshopt decoder."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["node", str(ROOT / "tools" / "dump_bones.mjs"), str(data), folder],
                       check=True, cwd=ROOT)
        shapes = json.loads((Path(folder) / "bones.json").read_text())
        blob = (Path(folder) / "bones.bin").read_bytes()
    out, at = [], 0
    for s in shapes:
        points = np.frombuffer(blob, "<f4", s["vertices"] * 3, at).reshape(-1, 3).astype(float)
        at += s["vertices"] * 12
        faces = np.frombuffer(blob, "<u4", s["triangles"] * 3, at).reshape(-1, 3).astype(np.int64)
        at += s["triangles"] * 12
        out.append(Bone(s["bone"], s["name"], s["side"], s["mesh"], trimesh.Trimesh(points, faces)))
    return out


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def sphere(points: np.ndarray) -> tuple[np.ndarray, float]:
    """Least squares sphere through the points."""
    a = np.c_[2 * points, np.ones(len(points))]
    solution = np.linalg.lstsq(a, (points ** 2).sum(1), rcond=None)[0]
    centre = solution[:3]
    return centre, float(np.sqrt(solution[3] + centre @ centre))


class Skeleton:
    def __init__(self, bones: list[Bone]):
        self.bones = bones
        self.fits: list[tuple[str, str, float, float]] = []  # name, side, radius mm, residual mm

    def shapes(self, bone: str, side: str | None = None) -> list[Bone]:
        return [b for b in self.bones if b.bone == bone and (side is None or b.side in (side, "mid"))]

    @cache
    def points(self, bone: str, side: str | None = None) -> np.ndarray:
        found = self.shapes(bone, side)
        if not found:
            raise KeyError(f"no shape for {bone} {side or ''}")
        # Vertices and surface samples, so a coarse face does not hide a contact.
        samples = [np.vstack([b.surface.vertices,
                              trimesh.sample.sample_surface(b.surface, 1500, seed=0)[0]]) for b in found]
        return np.vstack(samples)

    def centre(self, bone: str, side: str | None = None) -> np.ndarray:
        found = self.shapes(bone, side)
        joined = trimesh.util.concatenate([b.surface for b in found])
        return joined.bounds.mean(axis=0)

    def contact(self, a: np.ndarray, b: np.ndarray, within: float) -> np.ndarray:
        """The points of a that lie within `within` metres of b."""
        gap, _ = cKDTree(b).query(a)
        near = a[gap <= within]
        # A joint space wider than asked for: take the closest tenth of a percent.
        if len(near) < 20:
            near = a[np.argsort(gap)[:max(20, len(a) // 200)]]
        return near

    def between(self, a: str, b: str, side: str | None, within: float = 0.005) -> np.ndarray:
        """The middle of the joint between two bones."""
        pa, pb = self.points(a, side), self.points(b, side)
        return np.vstack([self.contact(pa, pb, within), self.contact(pb, pa, within)]).mean(axis=0)

    def head(self, bone: str, socket: str, side: str, within: float) -> np.ndarray:
        """Centre of a ball joint: a sphere fitted to the ball where it faces the socket,
        then refitted to every point of the ball that lies on that sphere."""
        ball = self.points(bone, side)
        near = self.contact(ball, self.points(socket, side), within)
        centre, radius = sphere(near)
        for _ in range(8):
            off = np.abs(np.linalg.norm(ball - centre, axis=1) - radius)
            on = ball[(off < 0.0015) & (np.linalg.norm(ball - near.mean(0), axis=1) < 1.6 * radius)]
            if len(on) < 20:
                break
            centre, radius = sphere(on)
            near = on
        residual = float(np.abs(np.linalg.norm(near - centre, axis=1) - radius).mean())
        self.fits.append((bone, side, radius * 1000, residual * 1000))
        return centre

    def slab(self, bone: str, side: str, end: str, depth: float) -> np.ndarray:
        """The points within `depth` of the top or bottom of a bone."""
        p = self.points(bone, side)
        return p[p[:, 1] >= p[:, 1].max() - depth] if end == "top" else p[p[:, 1] <= p[:, 1].min() + depth]

    def extreme(self, points: np.ndarray, direction) -> np.ndarray:
        return points[np.argmax(points @ unit(direction))]

    @cached_property
    def vertebrae(self) -> list[str]:
        """Bottom up, so that a list of bends runs from the pelvis to the head."""
        return ([f"lumbar_vertebra_{n}" for n in range(5, 0, -1)]
                + [f"thoracic_vertebra_{n}" for n in range(12, 0, -1)]
                + [f"cervical_vertebra_{n}" for n in range(7, 0, -1)])

    def disc_below(self, vertebra: str) -> Bone | None:
        """BodyParts3D names a disc after the vertebra it lies under."""
        kind, _, number = vertebra.split("_")
        number = int(number)
        if vertebra == "cervical_vertebra_2":
            wanted = "of axis"
        else:
            wanted = f"of {ORDINALS[number - 1]} {kind} vertebra"
        found = [b for b in self.bones if b.bone == "intervertebral_disc" and b.name.endswith(wanted)]
        return found[0] if found else None

    def rib_number(self, cartilage: Bone) -> int:
        """The rib a costal cartilage belongs to: by its name, or the lowest ones by default."""
        for i, word in enumerate(ORDINALS):
            if re.search(rf"\b{word}\b", cartilage.name):
                return i + 1
        return 8

    # ---- centres that keep the joint faces together

    @cache
    def surface(self, names: tuple, side: str) -> np.ndarray:
        """Dense points on the named bones, for nearest distances."""
        meshes = [b.surface for n in names for b in self.shapes(n, side)]
        joined = trimesh.util.concatenate(meshes)
        return np.vstack([joined.vertices, trimesh.sample.sample_surface(joined, 20000, seed=0)[0]])

    def face(self, socket: tuple, ball: tuple, side: str):
        """The socket's joint face at rest, its distances to the ball, and a tree of the ball."""
        points = self.surface(socket, side)
        joined = trimesh.util.concatenate([b.surface for n in ball for b in self.shapes(n, side)])
        samples, faces = trimesh.sample.sample_surface(joined, 20000, seed=0)
        ball_side = (cKDTree(samples), joined.face_normals[faces])
        gap = self.signed(ball_side, points)
        keep = np.abs(gap) <= max(0.004, np.quantile(np.abs(gap), 0.02))
        points, gap = points[keep], gap[keep]
        step = max(1, len(points) // 300)
        return points[::step], gap[::step], ball_side

    @staticmethod
    def signed(ball, points: np.ndarray) -> np.ndarray:
        """Distance of each point from the ball's surface; negative is inside it."""
        tree, normals = ball
        distance, nearest = tree.query(points)
        out = np.einsum("ij,ij->i", points - tree.data[nearest], normals[nearest])
        return np.where(out < 0, -distance, distance)

    @staticmethod
    def apart(face, pivot, axis, degrees: float, socket_moves: bool) -> float:
        """How far the socket's face strays from its rest distance when one bone turns (m)."""
        points, rest, ball = face
        angle = np.radians(degrees) * (1 if socket_moves else -1)
        turned = Rotation.from_rotvec(unit(axis) * angle).apply(points - pivot) + pivot
        return float(np.abs(Skeleton.signed(ball, turned) - rest).mean())

    def seat(self, start, turns: list, socket: tuple, ball: tuple, side: str,
             socket_moves: bool, reach: float) -> np.ndarray:
        """Move a landmark centre, across the axis, to where the joint faces stay together.

        turns lists (axis, degrees at the end of a movement). The centre with the least
        stray over all of them wins, within `reach` metres of the landmark.
        """
        face = self.face(socket, ball, side)
        first = unit(turns[0][0])
        u = unit(np.cross(first, [0, 1, 0] if abs(first[1]) < 0.9 else [0, 0, 1]))
        v = np.cross(first, u)

        def cost(pivot):
            return np.mean([self.apart(face, pivot, axis, degrees * f, socket_moves)
                            for axis, degrees in turns for f in (0.25, 0.5, 0.75, 1)])

        best = np.asarray(start, float)
        for span, step in ((reach, 0.003), (0.003, 0.00075)):
            offsets = np.arange(-span, span + 1e-9, step)
            tries = [best + a * u + b * v for a in offsets for b in offsets
                     if np.linalg.norm(best + a * u + b * v - start) <= reach + 1e-9]
            best = min(tries, key=cost)
        return best
