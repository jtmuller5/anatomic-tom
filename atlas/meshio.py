"""The little mesh work that needs numpy: reading OBJ text and measuring shapes.

OBJ files come from a download, so only `v` and `f` lines are read. Nothing in
them can name another file.
"""

import numpy as np
import trimesh


def read_obj(data: bytes) -> trimesh.Trimesh:
    vertices: list[list[float]] = []
    faces: list[list[int]] = []
    for line in data.decode("utf-8", "replace").splitlines():
        if line.startswith("v "):
            vertices.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            corners = [int(token.split("/")[0]) for token in line.split()[1:]]
            corners = [c - 1 if c > 0 else len(vertices) + c for c in corners]
            faces += [[corners[0], a, b] for a, b in zip(corners[1:], corners[2:])]
    points = np.array(vertices, dtype=np.float64)
    triangles = np.array(faces, dtype=np.int64)
    if not len(points) or not len(triangles):
        raise ValueError("no geometry")
    if triangles.min() < 0 or triangles.max() >= len(points) or not np.isfinite(points).all():
        raise ValueError("bad vertex reference or coordinate")
    # process=True welds vertices that share a position, which the reducer needs.
    return trimesh.Trimesh(points, triangles, process=True)


def components(mesh: trimesh.Trimesh, larger_than: float = 0.0) -> int:
    """How many separate pieces the surface is in, leaving out specks no wider than larger_than."""
    groups = trimesh.graph.connected_components(
        mesh.face_adjacency, nodes=np.arange(len(mesh.faces)), min_len=1)
    if not larger_than:
        return len(groups)
    corners = mesh.vertices[mesh.faces]
    low, high = corners.min(axis=1), corners.max(axis=1)
    return sum(
        1 for group in groups
        if np.linalg.norm(high[group].max(axis=0) - low[group].min(axis=0)) > larger_than)


def samples(mesh: trimesh.Trimesh, count: int) -> np.ndarray:
    """Vertices and surface points, the same ones every run."""
    step = max(1, len(mesh.vertices) // count)
    surface, _ = trimesh.sample.sample_surface(mesh, count, seed=0)
    return np.vstack([mesh.vertices[::step], surface])


def distance(a: trimesh.Trimesh, b: trimesh.Trimesh, count: int = 1500) -> float:
    """Largest sampled distance between two surfaces, measured both ways.

    a to b finds pieces that vanished. b to a finds spikes that appeared.
    """
    worst = 0.0
    for source, target in ((a, b), (b, a)):
        _, gap, _ = trimesh.proximity.closest_point(target, samples(source, count))
        worst = max(worst, float(gap.max()))
    return worst
