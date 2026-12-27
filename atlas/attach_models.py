"""Attachment points of the licence-cleared musculoskeletal models, moved onto our bones.

Only Rajagopal2016, arm26, gait2392 and MyoTorso are read;
never MoBL-ARMS, MyoArm or MyoHand. The files are downloads: they are parsed, never run,
and XML with a DTD or entities is refused.

Each bone mesh of a model is registered to our bone by a similarity fit (rotation,
translation, one scale). A path's first point is its origin end, its last the insertion.
"""

import re
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

OSIM = "unpacked/osim/opensim-models-master"
MYO = "unpacked/myo/myo_sim-main/myo_sim"
MODELS = {
    "arm26": f"{OSIM}/Models/Arm26/arm26.osim",
    "Rajagopal2016": f"{OSIM}/Models/Rajagopal/Rajagopal2016.osim",
    "gait2392": f"{OSIM}/Models/Gait2392_Simbody/gait2392_thelen2003muscle.osim",
}
# Model axes are x forward, y up, z right; ours are x left, y up, z forward.
AXES = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])


def read_xml(path: Path) -> ET.Element:
    data = path.read_bytes()
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError(f"{path.name}: has a DTD")
    return ET.fromstring(data)


def read_vtp(path: Path) -> trimesh.Trimesh:
    root = read_xml(path)
    piece = root.find(".//Piece")

    def numbers(node):
        if node.get("format") != "ascii":
            raise ValueError(f"{path.name}: {node.get('format')} data")
        return np.array(node.text.split(), dtype=np.float64)

    points = numbers(piece.find("Points/DataArray")).reshape(-1, 3)
    polys = {a.get("Name"): numbers(a).astype(int) for a in piece.find("Polys")}
    faces, start = [], 0
    for end in polys["offsets"]:
        corners = polys["connectivity"][start:end]
        faces += [[corners[0], a, b] for a, b in zip(corners[1:], corners[2:])]
        start = end
    return trimesh.Trimesh(points, np.array(faces), process=True)


def floats(node, tag, default):
    found = node.find(tag) if node is not None else None
    return np.array(found.text.split(), float) if found is not None else np.array(default, float)


def read_osim(sources: Path, model: str):
    """({mesh file: (body, mesh in the body's frame)}, {muscle: [(body, point), ...]})."""
    root = read_xml(sources / MODELS[model])
    meshes, muscles = {}, {}
    for body in [*root.iter("Body"), *root.iter("Ground")]:
        name = body.get("name") or "ground"
        frames = [(body, np.eye(3), np.zeros(3))]
        for frame in body.iter("PhysicalOffsetFrame"):
            turn = Rotation.from_euler("XYZ", floats(frame, "orientation", [0, 0, 0])).as_matrix()
            frames.append((frame, turn, floats(frame, "translation", [0, 0, 0])))
        for frame, turn, shift in frames:
            for mesh in frame.findall("attached_geometry/Mesh"):
                file = mesh.find("mesh_file").text.strip()
                path = sources / OSIM / "Geometry" / Path(file).name
                if not path.exists() or path.suffix != ".vtp":
                    continue
                shape = read_vtp(path)
                points = shape.vertices * floats(mesh, "scale_factors", [1, 1, 1])
                meshes[Path(file).name] = (name, trimesh.Trimesh(points @ turn.T + shift, shape.faces))
    for element in root.iter():
        path = element.find("GeometryPath")
        if path is None or not element.get("name"):
            continue
        points = []
        for point in path.find("PathPointSet/objects"):
            if point.tag not in ("PathPoint", "ConditionalPathPoint"):
                continue
            frame = point.find("socket_parent_frame").text.strip().split("/")[-1]
            points.append((frame, floats(point, "location", [0, 0, 0])))
        muscles[element.get("name")] = points
    return meshes, muscles


def read_myotorso(sources: Path):
    """The same two tables for MyoTorso, whose files are MuJoCo XML."""
    folder = sources / MYO / "models/torso/assets"
    files = {}
    for asset in read_xml(folder / "myotorso_assets.xml").iter("mesh"):
        if asset.get("file"):
            name = Path(asset.get("file")).name
            found = sorted((sources / MYO).rglob(name))
            if found:
                files[asset.get("name")] = (found[0], np.array(asset.get("scale", "1 1 1").split(), float))
    meshes, sites, muscles = {}, {}, {}
    for body in read_xml(folder / "myotorso_chain.xml").iter("body"):
        for site in body.findall("site"):
            sites[site.get("name")] = (body.get("name"), np.array(site.get("pos", "0 0 0").split(), float))
        for geom in body.findall("geom"):
            if geom.get("mesh") not in files:
                continue
            path, scale = files[geom.get("mesh")]
            shape = trimesh.load(path, file_type="stl")
            turn = Rotation.from_euler("XYZ", np.array(geom.get("euler", "0 0 0").split(), float)).as_matrix()
            shift = np.array(geom.get("pos", "0 0 0").split(), float)
            meshes[path.name] = (body.get("name"),
                                 trimesh.Trimesh((shape.vertices * scale) @ turn.T + shift, shape.faces))
    for file in ("myotorso_tendon.xml", "myotorso_abdomen_tendon.xml"):
        for spatial in read_xml(folder / file).iter("spatial"):
            path = [sites[s.get("site")] for s in spatial.findall("site") if s.get("site") in sites]
            if len(path) > 1:
                muscles[spatial.get("name")] = path
    return meshes, muscles


def bone_of(file: str) -> tuple[str | None, list[str]]:
    """(side, atlas bones) a model's mesh file shows; (None, []) when we do not use it."""
    name = re.sub(r"\.(vtp|stl)$", "", file)
    side = "left" if re.search(r"^l_|_l$|_lv$|_lvs$", name) else "right"
    stem = re.sub(r"^(arm_r_|ground_r_|ground_|r_|l_)|(_r|_l|_rv|_lv|_rvs|_lvs|_s)$", "", name)
    plain = {"femur", "tibia", "fibula", "patella", "humerus", "ulna", "radius", "scapula", "clavicle", "talus"}
    if stem in plain:
        return side, [stem]
    if stem == "pelvis":
        return side, ["hip_bone"]
    if stem == "sacrum":
        return "mid", ["sacrum"]
    if match := re.fullmatch(r"(lumbar|thoracic)(\d+)", stem):
        return "mid", [f"{match[1]}_vertebra_{match[2]}"]
    if stem in ("thorax", "hat_ribs", "hat_ribs_scap", "ribs", "ribcage"):
        return "mid", ["ribs", "sternum", "costal_cartilage"]
    if stem in ("foot",):
        return side, ["calcaneus", "navicular", "cuboid", "medial_cuneiform", "intermediate_cuneiform",
                      "lateral_cuneiform", "metatarsals"]
    return None, []


def fit(source: trimesh.Trimesh, target: trimesh.Trimesh) -> dict:
    """The similarity that lays `source` on `target`: several starting turns, then closest points."""
    a = trimesh.sample.sample_surface(source, 2500, seed=0)[0]
    b = trimesh.sample.sample_surface(target, 6000, seed=0)[0]
    tree = cKDTree(b)
    size = lambda p: np.sqrt(((p - p.mean(0)) ** 2).sum(1).mean())
    tries = []
    starts = [Rotation.from_euler("y", yaw, degrees=True).as_matrix() @ AXES for yaw in (0, 45, -45, 90, -90, 180)]
    starts += [Rotation.from_euler("x", 180, degrees=True).as_matrix() @ AXES]
    for start in starts:
        scale = size(b) / size(a)
        turn, shift = start, b.mean(0) - scale * start @ a.mean(0)
        for _ in range(60):
            moved = scale * a @ turn.T + shift
            dist, near = tree.query(moved)
            keep = dist <= np.quantile(dist, 0.9)
            x, y = a[keep], b[near[keep]]
            # Also pull target points to the source, or the fit shrinks into part of the bone.
            back_dist, back = cKDTree(moved).query(b)
            use = back_dist <= np.quantile(back_dist, 0.9)
            x, y = np.vstack([x, a[back[use]]]), np.vstack([y, b[use]])
            xc, yc = x - x.mean(0), y - y.mean(0)
            u, s, vt = np.linalg.svd(yc.T @ xc / len(x))
            d = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
            turn = u @ d @ vt
            scale = np.trace(np.diag(s) @ d) / (xc ** 2).sum(1).mean()
            shift = y.mean(0) - scale * turn @ x.mean(0)
        moved = scale * a @ turn.T + shift
        there, back = tree.query(moved)[0], cKDTree(moved).query(b)[0]
        rms = float(np.sqrt((np.quantile(there, 0.9) ** 2 + np.quantile(back, 0.9) ** 2) / 2))
        off = np.degrees(Rotation.from_matrix(turn @ AXES.T).magnitude())
        tries.append({"rms": rms, "turn": turn, "scale": float(scale), "shift": shift, "off_axes_deg": float(off)})
    # The models stand roughly in our pose. A turn far from their axes (end for end, on a long thin
    # bone that looks alike both ways) is taken only when it fits much better.
    best = min(tries, key=lambda t: t["rms"])
    upright = [t for t in tries if t["off_axes_deg"] < 90]
    if upright:
        near = min(upright, key=lambda t: t["rms"])
        if best["rms"] > 0.6 * near["rms"]:
            return near
    return best
