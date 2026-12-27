"""Shapes for the computed attachments: loading, bone surfaces, muscle ends and patches.

Everything is in the atlas frame (metres, Y up, +X on the body's left).
"""

import json
import subprocess
import tempfile
from functools import cached_property
from pathlib import Path

import numpy as np
import trimesh
from scipy import sparse
from scipy.sparse import csgraph
from scipy.spatial import ConvexHull, cKDTree

from .paths import ATLAS, ROOT

BONE_EDGE = 0.0035      # bone surface is subdivided to this, without moving it


class Meshes:
    """The atlas GLBs, decoded once through node (they are meshopt-compressed)."""

    def __init__(self, dataset: Path = ATLAS):
        with tempfile.TemporaryDirectory() as tmp:
            blob, index = Path(tmp) / "m.bin", Path(tmp) / "m.json"
            subprocess.run(["node", str(ROOT / "tools" / "dump_meshes.mjs"), str(dataset), str(blob), str(index)],
                           check=True, capture_output=True, cwd=ROOT)
            self._blob = blob.read_bytes()
            self._index = json.loads(index.read_text())
        self._fine: dict[str, trimesh.Trimesh] = {}

    def load(self, path: str) -> trimesh.Trimesh:
        entry = self._index[path]
        (at, n), (at_i, n_i) = entry["positions"], entry["indices"]
        return trimesh.Trimesh(np.frombuffer(self._blob, "<f8", n * 3, at).reshape(-1, 3),
                               np.frombuffer(self._blob, "<u4", n_i * 3, at_i).reshape(-1, 3), process=True)

    def fine(self, path: str) -> trimesh.Trimesh:
        """A bone with vertices close enough together to mark a patch on."""
        if path not in self._fine:
            coarse = self.load(path)
            v, f, parent = trimesh.remesh.subdivide_to_size(coarse.vertices, coarse.faces, BONE_EDGE,
                                                            max_iter=30, return_index=True)
            fine = trimesh.Trimesh(v, f, process=True)
            assert len(fine.faces) == len(parent)
            # Which of the bone's own (flat) triangles each small one is a piece of.
            fine.metadata["parent"] = parent
            self._fine[path] = fine
        return self._fine[path]


class Muscle:
    """One muscle on one side: its surface, and how far along it any point is."""

    def __init__(self, parts: list[trimesh.Trimesh]):
        self.mesh = trimesh.util.concatenate(parts)
        count = int(min(60000, max(6000, self.mesh.area * 1e6)))
        surface, _ = trimesh.sample.sample_surface(self.mesh, count, seed=0)
        self.points = np.vstack([self.mesh.vertices, surface])
        self.tree = cKDTree(self.points)

    @cached_property
    def _graph(self):
        """A sparse sample of the surface, joined to its neighbours, for distances along the muscle."""
        step = max(1, len(self.points) // 4000)
        nodes = self.points[::step]
        tree = cKDTree(nodes)
        dist, near = tree.query(nodes, k=9)
        rows = np.repeat(np.arange(len(nodes)), 8)
        cols, data = near[:, 1:].ravel(), dist[:, 1:].ravel() + 1e-9
        graph = sparse.csr_matrix((data, (rows, cols)), shape=(len(nodes),) * 2)
        graph = graph.maximum(graph.T).tolil()
        # A muscle can come in pieces (a tendon apart from its belly): bridge the shortest gaps.
        while True:
            pieces, label = csgraph.connected_components(graph, directed=False)
            if pieces == 1:
                break
            main = np.flatnonzero(label == np.bincount(label).argmax())
            other = np.flatnonzero(label != label[main[0]])
            gap, at = cKDTree(nodes[main]).query(nodes[other])
            i = int(gap.argmin())
            graph[other[i], main[at[i]]] = graph[main[at[i]], other[i]] = gap[i] + 1e-9
        return nodes, tree, graph.tocsr()

    def along(self, seeds: np.ndarray) -> np.ndarray:
        """Distance along the surface from the seed points to each graph node."""
        _, tree, graph = self._graph
        start = np.unique(tree.query(seeds)[1])
        return csgraph.dijkstra(graph, directed=False, indices=start, min_only=True)

    def farthest_from(self, seeds: np.ndarray) -> np.ndarray:
        nodes = self._graph[0]
        d = self.along(seeds)
        return nodes[d >= np.quantile(d, 0.98)]

    def ends(self) -> tuple[np.ndarray, np.ndarray]:
        nodes = self._graph[0]
        first = self.farthest_from(nodes[:1])
        second = self.farthest_from(first)
        return self.farthest_from(second), second

    def position(self, seed_o: np.ndarray, seed_i: np.ndarray):
        """A function giving 0 at the origin end, 1 at the insertion end, for points near the muscle."""
        nodes, tree, _ = self._graph
        do, di = self.along(seed_o), self.along(seed_i)
        t = do / np.maximum(do + di, 1e-9)
        return lambda points: t[tree.query(points)[1]]


def pieces(bone: trimesh.Trimesh, keep: np.ndarray, least: float = 0.1) -> np.ndarray:
    """Faces whose corners are all kept, leaving out islands much smaller than the largest."""
    faces = np.flatnonzero(keep[bone.faces].all(axis=1))
    if not len(faces):
        return faces
    inside = np.isin(bone.face_adjacency, faces).all(axis=1)
    groups = trimesh.graph.connected_components(bone.face_adjacency[inside], nodes=faces, min_len=1)
    areas = [bone.area_faces[g].sum() for g in groups]
    return np.sort(np.concatenate([g for g, a in zip(groups, areas) if a >= least * max(areas)]))


def flat_pieces(bone: trimesh.Trimesh, faces: np.ndarray):
    """The patch in as few triangles as will lie exactly on the bone.

    Each of the bone's own triangles is flat, so what is marked on one can be drawn as the outline
    around the marked corners (convex, so it can overfill a notch, by less than that triangle).
    """
    parent = bone.metadata["parent"]
    vertices: dict[tuple, int] = {}
    triangles = []
    for one in np.unique(parent[faces]):
        mine = faces[parent[faces] == one]
        points = bone.vertices[np.unique(bone.faces[mine])]
        normal = bone.face_normals[mine[0]]
        first = bone.triangles[mine[0]][1] - bone.triangles[mine[0]][0]
        first /= np.linalg.norm(first)
        flat = np.c_[points @ first, points @ np.cross(normal, first)]
        ring = points[ConvexHull(flat).vertices]    # anticlockwise seen from outside
        at = [vertices.setdefault(tuple(float(x) for x in np.round(p, 4)), len(vertices)) for p in ring]
        triangles += [[at[0], b, c] for b, c in zip(at[1:], at[2:])]
    return np.array(list(vertices)), np.array(triangles)


def patch(bone: trimesh.Trimesh, faces: np.ndarray) -> dict:
    """The patch as a small mesh, its area, and one point on it."""
    areas = bone.area_faces[faces]
    centres = bone.triangles_center[faces]
    mean = (centres * areas[:, None]).sum(axis=0) / areas.sum()
    v, f = flat_pieces(bone, faces)
    # The point is taken from the patch as written, so that it lies on it.
    point = trimesh.proximity.closest_point(trimesh.Trimesh(v, f, process=False), mean[None])[0][0]
    return {"point": [round(float(x), 4) for x in point],
            "vertices": [[float(x) for x in p] for p in v],
            "triangles": [[int(i) for i in tri] for tri in f],
            "area_mm2": int(round(areas.sum() * 1e6))}
