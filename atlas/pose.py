"""Joint positions to joint rotations and back, on the 22-point view of the skeleton.

Frame: +X the body's left, +Y up, +Z front, metres. A character is 21 offsets, each
from a point's parent, in the neutral pose (standing, arms hanging, limbs straight).
A joint's rotation turns the offsets of its children; all rotations are nothing in
the neutral pose. Quaternions are x, y, z, w and relative to the parent.

What positions cannot say, and is left at nothing: the forearm's turn, the wrist,
the head's turn about its own axis, and the foot's roll. Twist along the back is
shared evenly between pelvis and chest.
"""

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

NAMES = ("pelvis l_hip r_hip spine1 l_knee r_knee spine2 l_ankle r_ankle spine3 l_toe r_toe neck "
         "l_collar r_collar head l_shoulder r_shoulder l_elbow r_elbow l_wrist r_wrist").split()
J = {name: i for i, name in enumerate(NAMES)}
PARENT = (-1, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 12, 13, 14, 16, 17, 18, 19)
# A hinge's axis in the neutral pose: right-handed, towards flexion. Elbows bend forward, knees back.
ELBOW_AXIS, KNEE_AXIS = np.array([-1.0, 0, 0]), np.array([1.0, 0, 0])
LIMBS = [(f"{s}_{a}", f"{s}_{b}", f"{s}_{c}", axis)
         for s in "lr" for a, b, c, axis in (("shoulder", "elbow", "wrist", ELBOW_AXIS),
                                             ("hip", "knee", "ankle", KNEE_AXIS))]
# How far the middle joint stands off the line from root to end. Under the first the
# bend plane is noise from millimetre positions and is not read; above the second it is.
STRAIGHT, BENT = 0.008, 0.025


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def arc(a, b) -> Rotation:
    """The smallest turn taking direction a to direction b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float))
    axis = np.cross(a, b)
    size = np.linalg.norm(axis)
    if size < 1e-9:
        if a @ b > 0:
            return Rotation.identity()
        axis = np.cross(a, [1.0, 0, 0] if abs(a[0]) < 0.9 else [0, 1.0, 0])
        return Rotation.from_rotvec(np.pi * unit(axis))
    return Rotation.from_rotvec(axis / size * np.arctan2(size, a @ b))


def fit(rest, now) -> Rotation:
    """The rotation that best carries the offsets in rest onto those in now."""
    return Rotation.align_vectors(np.asarray(now), np.asarray(rest))[0]


def angle_about(axis, a, b) -> float:
    return float(np.arctan2(np.cross(a, b) @ axis, a @ b))


def twists(u, seen, weight, rest_dir, rest_axis, loop: bool):
    """The hinge axis in every frame, in the parent's frame, without jumps.

    u: the limb's first bone per frame; seen: the bend plane's normal (only good where
    weight is above 0). A reference is carried along with the bone by the smallest turns;
    the angle from it to the seen normal is read where the limb is bent, and filled in
    between those frames where it is straight.
    """
    frames = len(u)
    if not (weight >= 1).any():     # straight all the way: hang the axis from the parent
        return np.array([arc(rest_dir, d).apply(rest_axis) for d in u])
    turns = 3 if loop else 1        # read the middle one, so that the ends of a loop meet
    order = np.tile(np.arange(frames), turns)
    reference = [arc(rest_dir, u[0]).apply(rest_axis)]
    for i in range(1, len(order)):
        reference.append(arc(u[order[i - 1]], u[order[i]]).apply(reference[-1]))
    seen_angle = np.array([angle_about(u[f], reference[i], seen[f]) if weight[f] > 0 else 0.0
                           for i, f in enumerate(order)])
    anchors = np.flatnonzero(weight[order] >= 1)
    known = np.unwrap(seen_angle[anchors])
    filled = np.interp(np.arange(len(order)), anchors, known)
    start = frames if loop else 0
    out = []
    for f in range(frames):
        i = start + f
        theta = filled[i] + weight[f] * np.angle(np.exp(1j * (seen_angle[i] - filled[i]))) if weight[f] > 0 \
            else filled[i]
        out.append(Rotation.from_rotvec(u[f] * theta).apply(reference[i]))
    return np.array(out)


def basis(a, b):
    return np.column_stack([a, b, np.cross(a, b)])


def solve(offsets: dict, positions: np.ndarray, loop: bool = True):
    """(root positions, local quaternions) for positions of shape (frames, 22, 3)."""
    p = np.asarray(positions, float)
    frames = len(p)
    off = np.array([offsets.get(n, (0, 0, 0)) for n in NAMES], float)
    g = [[Rotation.identity()] * 22 for _ in range(frames)]
    at = np.zeros_like(p)
    at[:, 0] = p[:, 0]

    def place(f, name):
        j = J[name]
        at[f, j] = at[f, PARENT[j]] + g[f][PARENT[j]].apply(off[j])

    def children(f, name, names):
        """Fit a joint that carries several points."""
        j = J[name]
        return fit(off[[J[n] for n in names]], p[f, [J[n] for n in names]] - at[f, j])

    def aim(f, name, child, ref):
        """A joint that carries one point: the smallest turn from ref that looks at it."""
        j, c = J[name], J[child]
        g[f][j] = arc(ref.apply(off[c]), p[f, c] - at[f, j]) * ref

    for f in range(frames):
        g[f][0] = children(f, "pelvis", ("l_hip", "r_hip", "spine1"))
        for name in ("l_hip", "r_hip", "spine1"):
            place(f, name)
        chest = fit(off[[J["neck"], J["l_collar"], J["r_collar"]]],
                    p[f, [J["neck"], J["l_collar"], J["r_collar"]]] - p[f, J["spine3"]])
        share = Slerp([0, 1], Rotation.concatenate([g[f][0], chest]))
        aim(f, "spine1", "spine2", share(1 / 3))
        place(f, "spine2")
        aim(f, "spine2", "spine3", share(2 / 3))
        place(f, "spine3")
        g[f][J["spine3"]] = children(f, "spine3", ("neck", "l_collar", "r_collar"))
        for name in ("neck", "l_collar", "r_collar"):
            place(f, name)
        chest = g[f][J["spine3"]]
        aim(f, "neck", "head", chest)
        place(f, "head")
        g[f][J["head"]] = g[f][J["neck"]]
        for s in "lr":
            aim(f, f"{s}_collar", f"{s}_shoulder", chest)
            place(f, f"{s}_shoulder")

    for root, mid, end, rest_axis in LIMBS:
        r, m, e = J[root], J[mid], J[end]
        parent = [g[f][PARENT[r]] for f in range(frames)]
        rest_dir = unit(off[m])
        rest_axis = unit(rest_axis - rest_dir * (rest_axis @ rest_dir))
        length = np.linalg.norm(off[m])
        u, seen, weight = np.zeros((frames, 3)), np.zeros((frames, 3)), np.zeros(frames)
        for f in range(frames):
            upper = unit(p[f, m] - at[f, r])
            lower = p[f, e] - (at[f, r] + upper * length)
            normal = np.cross(upper, unit(lower))
            line = unit(p[f, e] - at[f, r])
            off_line = np.linalg.norm((p[f, m] - at[f, r]) - line * ((p[f, m] - at[f, r]) @ line))
            u[f] = parent[f].inv().apply(upper)
            if np.linalg.norm(normal) > 1e-6:
                seen[f] = parent[f].inv().apply(unit(normal))
                weight[f] = np.clip((off_line - STRAIGHT) / (BENT - STRAIGHT), 0, 1)
        axes = twists(u, seen, weight, rest_dir, rest_axis, loop)
        for f in range(frames):
            hinge = unit(axes[f] - u[f] * (axes[f] @ u[f]))
            g[f][r] = parent[f] * Rotation.from_matrix(basis(u[f], hinge) @ basis(rest_dir, rest_axis).T)
            place(f, mid)
            aim(f, mid, end, g[f][r])
            place(f, end)
            g[f][e] = g[f][m]          # wrist: unknown. The ankle is set below.
        if end.endswith("ankle"):
            toe = end.replace("ankle", "toe")
            for f in range(frames):
                aim(f, end, toe, g[f][m])
                place(f, toe)
                g[f][J[toe]] = g[f][e]

    quats = np.array([[(g[f][PARENT[j]].inv() * g[f][j] if j else g[f][0]).as_quat() for j in range(22)]
                      for f in range(frames)])
    for f in range(1, frames):      # q and -q are one rotation: keep neighbours on the same half
        quats[f][np.sum(quats[f] * quats[f - 1], axis=1) < 0] *= -1
    # The root may sit anywhere: centre it on what is left over, so that the pelvis point's own
    # millimetre rounding is not passed down to every other point.
    root = p[:, 0].copy()
    left = p - forward(offsets, root, quats)
    return root + (left.max(axis=1) + left.min(axis=1)) / 2, quats


def forward(offsets: dict, root: np.ndarray, quats: np.ndarray) -> np.ndarray:
    """Positions of the 22 points from root positions and local quaternions."""
    off = np.array([offsets.get(n, (0, 0, 0)) for n in NAMES], float)
    out = np.zeros((len(root), 22, 3))
    for f in range(len(root)):
        g = [None] * 22
        for j in range(22):
            local = Rotation.from_quat(quats[f, j])
            if j == 0:
                g[0], out[f, 0] = local, root[f]
            else:
                out[f, j] = out[f, PARENT[j]] + g[PARENT[j]].apply(off[j])
                g[j] = g[PARENT[j]] * local
    return out


def steps(quats: np.ndarray, loop: bool = True) -> np.ndarray:
    """Degrees each joint turns from one frame to the next, shape (frames - 1 or frames, 22)."""
    after = np.roll(quats, -1, axis=0)
    dot = np.clip(np.abs(np.sum(quats * after, axis=2)), 0, 1)
    out = np.degrees(2 * np.arccos(dot))
    return out if loop else out[:-1]
