"""Cut triangles until the shape would move more than a set distance."""

from dataclasses import dataclass

import fast_simplification
import trimesh

from .meshio import components, distance

# Fractions of the source's triangles to try, smallest first.
STEPS = (0.02, 0.035, 0.06, 0.08, 0.1, 0.13, 0.16, 0.2, 0.25, 0.32, 0.4, 0.5, 0.65, 0.8)
MIN_TRIANGLES = 120
SPECK = 3
WHOLE = 0.005  # metres: no piece wider than this may break off
THIN_SHARE = 0.5
FLOOR = 0.0004  # metres


@dataclass
class Reduced:
    mesh: trimesh.Trimesh
    error: float  # largest sampled distance to the source, in the mesh's units


def thickness(mesh: trimesh.Trimesh) -> float:
    """Mean thickness: twice volume over area. Approximate when the shape is not closed."""
    return 2 * abs(float(mesh.volume)) / float(mesh.area) if mesh.area else 0.0


def tolerance_for(mesh: trimesh.Trimesh, limit: float) -> float:
    """A thin sheet gets less room than a thick belly, so it cannot collapse within tolerance."""
    return min(limit, max(FLOOR, THIN_SHARE * thickness(mesh)))


def reduce(mesh: trimesh.Trimesh, tolerance: float) -> Reduced:
    """The fewest triangles that stay within tolerance without losing or breaking a piece.

    Every result is measured against the source both ways, which bounds how far
    any surface moved, how big a hole can open and how far a spike can stick
    out. The source has many slivers a few triangles across, so only pieces
    wider than SPECK tolerances may not vanish. Distance alone lets a thin
    muscle part in two across a gap narrower than the tolerance, so there may
    also be no more pieces wider than WHOLE than the source had.
    """
    total = len(mesh.faces)
    speck = SPECK * tolerance
    pieces = components(mesh, speck)
    whole = components(mesh, WHOLE)
    targets = dict.fromkeys(max(MIN_TRIANGLES, int(total * step)) for step in STEPS)
    # The gentler setting (1) is only for shapes the usual one (3) cannot cut at all.
    for agg in (3, 1):
        for target in targets:
            if target >= total:
                continue
            points, faces = fast_simplification.simplify(
                mesh.vertices, mesh.faces, target_count=target, agg=agg)
            if not len(faces):
                continue
            small = trimesh.Trimesh(points, faces, process=True)
            if components(small, speck) < pieces or components(small, WHOLE) > whole:
                continue
            error = distance(mesh, small)
            if error <= tolerance:
                return Reduced(small, error)
    return Reduced(mesh, 0.0)
