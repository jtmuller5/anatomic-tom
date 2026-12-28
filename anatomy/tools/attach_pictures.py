"""Pictures of muscles with their computed patches on the bones, to look at.

    uv run --group mesh --with matplotlib python tools/attach_pictures.py <out folder> <muscle id> ...

Origin is red, insertion blue, the muscle a faint grey. A patch marked approximate is hatched
orange (origin) or cyan (insertion). Left side unless the muscle has none.
"""

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from atlas import attach  # noqa: E402
from atlas.paths import ATLAS  # noqa: E402

COLOURS = {("origin", False): "#e01b1b", ("insertion", False): "#1747e0",
           ("origin", True): "#ff9a00", ("insertion", True): "#00c2d6"}
VIEWS = {"front": (0, 90), "back": (0, -90), "side": (0, 0)}


def draw(atlas, computed, records, muscle_id, out):
    side = "left" if records[muscle_id]["paired"]["value"] else "mid"
    patches = [p for p in computed["patches"] if p["muscle"] == muscle_id and p["side"] == side]
    muscle = atlas.muscle(muscle_id, side)
    names = {p["bone_fma"] for p in patches}
    bones = [path for paths in atlas.bones.values() for path in paths if Path(path).stem in names]
    for key in ("origins", "insertions"):
        for entry in records[muscle_id][key]:
            bones += atlas.resolve(entry["bone"]["value"], side)
    bones = sorted(set(bones))
    low, high = muscle.mesh.bounds
    for p in patches:
        v = np.array(p["vertices"])
        low, high = np.minimum(low, v.min(0)), np.maximum(high, v.max(0))
    centre, half = (low + high) / 2, (high - low).max() / 2 * 1.08
    figure = plt.figure(figsize=(15, 5.6))
    for number, (label, (elev, azim)) in enumerate(VIEWS.items()):
        ax = figure.add_subplot(1, 3, number + 1, projection="3d", computed_zorder=False)
        ax.view_init(elev=elev, azim=azim)
        # matplotlib's z is up: ours (x, y, z) is drawn as (x, z, y), mirrored so left stays left.
        to = lambda v: np.stack([-v[..., 0], v[..., 2], v[..., 1]], axis=-1)
        faces, colours = [], []
        light = np.array([0.3, 0.5, 0.8]) / np.linalg.norm([0.3, 0.5, 0.8])
        for path in bones:
            m = atlas.meshes.load(path)
            faces += list(to(m.triangles))
            shade = 0.55 + 0.4 * np.abs(m.face_normals @ light)
            colours += [(s, s * 0.96, s * 0.88, 1.0) for s in shade]
        view = to(muscle.mesh.triangles)
        faces += list(view)
        colours += [(0.5, 0.5, 0.5, 0.10)] * len(view)
        towards = np.array([np.cos(np.radians(azim)), np.sin(np.radians(azim)), 0])
        for p in patches:
            v = to(np.array(p["vertices"])) + towards * 0.004
            tris = [v[t] for t in p["triangles"]]
            faces += tris
            colours += [COLOURS[p["role"], p["confidence"] == "low"]] * len(tris)
        ax.add_collection3d(Poly3DCollection(faces, facecolors=colours, edgecolors="none"))
        c = to(centre[None])[0]
        ax.set_xlim(c[0] - half, c[0] + half)
        ax.set_ylim(c[1] - half, c[1] + half)
        ax.set_zlim(c[2] - half, c[2] + half)
        ax.set_box_aspect((1, 1, 1), zoom=1.35)
        ax.set_axis_off()
        ax.set_title(label)
    levels = ", ".join(sorted({f"{p['role']} {p['bone']} ({p['confidence']})" for p in patches}))
    figure.suptitle(f"{muscle_id}, {side}: red origin, blue insertion, orange/cyan approximate\n{levels[:220]}",
                    fontsize=9)
    figure.tight_layout()
    figure.savefig(out / f"{muscle_id}.png", dpi=90)
    plt.close(figure)


def main():
    out, wanted = Path(sys.argv[1]), sys.argv[2:]
    out.mkdir(parents=True, exist_ok=True)
    computed = json.loads((ATLAS / "attachments.json").read_text())
    records, _ = attach.load_records([v["ref"] for v in computed["records"].values() if v["ref"] != "working tree"])
    links = computed["shape_links"]
    atlas = attach.Atlas(shapes_ref=attach.links_ref(links))
    for muscle_id in wanted:
        draw(atlas, computed, records, muscle_id, out)
        print(out / f"{muscle_id}.png")


if __name__ == "__main__":
    main()
