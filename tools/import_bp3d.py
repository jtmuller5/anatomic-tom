"""Turn BodyParts3D into data/atlas: bone and muscle shapes, their index and a report.

    uv run --group mesh python tools/import_bp3d.py --downloads downloads/bp3d [--fetch]

Needs `npm ci` too, for the compressor. Every input is checked against a pinned
sha256, OBJ members are read straight from the zips, and the import stops if a
check of the frame or of left and right fails.
"""

import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from atlas import bp3d  # noqa: E402
from atlas.bonemap import bone_id, side_of, unsided  # noqa: E402
from atlas.meshio import components, read_obj  # noqa: E402
from atlas.reduce import WHOLE, reduce, thickness, tolerance_for  # noqa: E402
from atlas.validate import load_vocab  # noqa: E402

TOLERANCE_M = {"bone": 0.0012, "muscle": 0.0012}
# BodyParts3D is millimetres, Z up, front towards -Y, the body's left towards +X.
# This is a rotation (determinant +1), so nothing is mirrored.
ROTATE = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])
# Large muscles the import must end up with on both sides, or it fails.
EXPECTED_MUSCLES = (
    "latissimus dorsi", "rectus abdominis", "internal oblique", "transversus abdominis",
    "quadratus lumborum", "multifidus", "masseter", "temporalis", "medial pterygoid",
    "buccinator", "orbicularis oculi", "zygomaticus major", "gluteus maximus",
    "rectus femoris", "soleus")
EXPECTED_MIDLINE = ("diaphragm",)
RELEASE = "bp3d_3_0"


def to_atlas(mesh: trimesh.Trimesh, origin: np.ndarray) -> trimesh.Trimesh:
    mesh.vertices = (mesh.vertices @ ROTATE.T) * 0.001 - origin
    return mesh


def centre(mesh: trimesh.Trimesh) -> np.ndarray:
    return mesh.bounds.mean(axis=0)


class Source:
    """The release's parts, read on demand in the atlas frame."""

    def __init__(self, folder: Path):
        vocab = load_vocab()["bones"]
        release = bp3d.releases()[RELEASE]
        paths = [bp3d.verify(folder, d) for d in release.files]
        self.archive = zipfile.ZipFile(paths[0])
        self.parts = bp3d.read_3_0(folder, self.archive,
                                   lambda name: bone_id(name, vocab) is not None)
        self.origin = np.zeros(3)

    def mesh(self, part: bp3d.Part) -> trimesh.Trimesh:
        return to_atlas(read_obj(self.archive.read(part.member)), self.origin)

    def named(self, name: str) -> list[bp3d.Part]:
        return [p for p in self.parts if p.name.lower() == name]


def set_origin(source: Source) -> None:
    """x and z: halfway between the heel bones. y: the lowest point of any bone."""
    heels = [source.mesh(source.named(f"{side} calcaneus")[0]) for side in ("left", "right")]
    middle = (centre(heels[0]) + centre(heels[1])) / 2
    floor = min(source.mesh(p).bounds[0][1] for p in source.parts if p.kind == "bone")
    source.origin = np.array([middle[0], floor, middle[2]])


def check_frame(source: Source) -> dict:
    """Prove up, front and left on named parts. Raises if any is wrong."""
    def at(name: str) -> np.ndarray:
        found = source.named(name)
        if not found:
            raise SystemExit(f"frame check needs a part named {name!r}")
        return np.mean([centre(source.mesh(p)) for p in found], axis=0)

    bones = [source.mesh(p) for p in source.parts if p.kind == "bone"]
    height = max(m.bounds[1][1] for m in bones) - min(m.bounds[0][1] for m in bones)
    checks = {
        "skeleton height in metres is 1.4 to 2.1": 1.4 < height < 2.1,
        "up: frontal bone above the heel": at("frontal bone")[1] - at("left calcaneus")[1] > 1.3,
        "front: manubrium ahead of the first thoracic vertebra":
            at("manubrium")[2] > at("first thoracic vertebra")[2],
        "front: nasal bones ahead of the occipital bone":
            at("left nasal bone")[2] > at("occipital bone")[2],
        "front: toes ahead of the heel":
            at("distal phalanx of left big toe")[2] > at("left calcaneus")[2],
        "left: spleen is on the +X side": at("spleen")[0] > 0,
    }
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise SystemExit(f"frame checks failed: {failed}")
    return {"height_m": round(float(height), 4), "passed": list(checks)}


def check_expected(entries: list[dict]) -> None:
    missing = [f"{side} {name}" for name in EXPECTED_MUSCLES for side in ("left", "right")
               if not any(e["kind"] == "muscle" and e["side"] == side and name in unsided(e["name"])
                          for e in entries)]
    missing += [name for name in EXPECTED_MIDLINE
                if not any(e["kind"] == "muscle" and e["name"].lower() == name for e in entries)]
    if missing:
        raise SystemExit(f"expected muscles are missing: {missing}")


def process(job: tuple[str, bytes, np.ndarray, str, str]) -> dict:
    """Read, move, reduce and save one part. Runs in a worker process."""
    file, data, origin, kind, out = job
    mesh = to_atlas(read_obj(data), origin)
    thin = thickness(mesh)
    result = reduce(mesh, tolerance_for(mesh, TOLERANCE_M[kind]))
    small = result.mesh
    trimesh.Trimesh(small.vertices, small.faces, process=False).export(out)
    return {
        "file": file,
        "triangles_before": len(mesh.faces),
        "triangles_after": len(small.faces),
        "error_mm": round(result.error * 1000, 3),
        "thickness_mm": round(thin * 1000, 3),
        "split": components(small, WHOLE) > components(mesh, WHOLE),
        "watertight": bool(mesh.is_watertight),
        "volume_positive": bool(mesh.volume > 0),
        "centre": [round(float(v), 4) for v in centre(small)],
        "bbox": [[round(float(v), 4) for v in row] for row in small.bounds],
    }


def pick_side(name: str, stats: dict) -> tuple[str, str]:
    """(side, how we know). Unnamed sides come from where the shape is."""
    named = side_of(name)
    if named:
        return named, "name"
    low, high = stats["bbox"][0][0], stats["bbox"][1][0]
    if low > -0.01 and high > 0.03:
        return "left", "geometry"
    if high < 0.01 and low < -0.03:
        return "right", "geometry"
    return "mid", "geometry"


def check_sides(entries: list[dict]) -> dict:
    """Every part named left has a twin named right on the other side of one midline."""
    pairs: dict[tuple, dict] = {}
    for e in entries:
        if e["side_from"] == "name":
            pairs.setdefault((e["release"], e["kind"], unsided(e["name"])), {})[e["side"]] = e
    wrong, midpoints = [], []
    for key, sides in pairs.items():
        if len(sides) != 2:
            continue
        left, right = sides["left"]["centre"][0], sides["right"]["centre"][0]
        midpoints.append(abs(left + right) / 2)
        if not left > right:
            wrong.append(key[2])
    if wrong or len(midpoints) < 100:
        raise SystemExit(f"left/right check failed: {len(midpoints)} pairs, wrong {wrong}")
    return {
        "pairs": len(midpoints),
        "left_has_larger_x": len(midpoints),
        "median_midline_offset_mm": round(float(np.median(midpoints)) * 1000, 2),
        "max_midline_offset_mm": round(max(midpoints) * 1000, 1),
        # Named one side, sitting wholly or mostly on the other. Kept as the source names them.
        "name_disagrees_with_position": sorted(
            e["name"] for e in entries
            if e["side_from"] == "name" and e["centre"][0] * (1 if e["side"] == "left" else -1) < 0),
        "one_sided": sorted(f"{'left' if 'left' in s else 'right'} {k[2]}"
                            for k, s in pairs.items() if len(s) == 1),
    }


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def source_entries() -> dict:
    release = bp3d.releases()[RELEASE]
    shared = {
        "licence": "CC BY 4.0",
        "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "note": "Modified: rotated and moved into the atlas frame, converted from millimetres "
                "to metres, triangles reduced, and compressed as GLB.",
    }
    return {
        RELEASE: {"title": release.title, "url": release.page,
                  "attribution": release.attribution, **shared},
        "bp3d_archive": {"title": "BodyParts3D, DBCLS archive licence", "url": bp3d.ARCHIVE_LICENCE_PAGE,
                         "attribution": bp3d.ARCHIVE_ATTRIBUTION, **shared},
    }


def other_side(source: Source) -> list[dict]:
    """Every part of the release, imported or not, whose name says one side and sits on the other."""
    found = []
    for p in source.parts:
        side = side_of(p.name)
        if side:
            x = float(centre(source.mesh(p))[0])
            if x * (1 if side == "left" else -1) < 0:
                found.append({"file": p.file, "name": p.name, "kind": p.kind, "x_mm": round(x * 1000, 1)})
    return sorted(found, key=lambda e: (e["kind"], e["name"].lower(), e["file"]))


def run(downloads: Path, out: Path) -> None:
    source = Source(downloads)
    set_origin(source)
    frame = check_frame(source)
    vocab = load_vocab()["bones"]
    hard_or_muscle = [p for p in source.parts if p.kind in ("muscle", "bone")]
    unmapped = [p for p in hard_or_muscle if p.kind == "bone" and bone_id(p.name, vocab) not in vocab]
    chosen = [p for p in hard_or_muscle if p not in unmapped]

    for kind in ("bone", "muscle"):
        folder = out / "meshes" / f"{kind}s"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)

    jobs = [(p.file, source.archive.read(p.member), source.origin, p.kind,
             str(out / "meshes" / f"{p.kind}s" / f"{p.file}.glb")) for p in chosen]
    with ProcessPoolExecutor() as pool:
        stats = {s["file"]: s for s in pool.map(process, jobs, chunksize=4)}

    entries = []
    for p in chosen:
        s = stats[p.file]
        side, side_from = pick_side(p.name, s)
        entries.append({
            "file": p.file, "fma": p.fma, "name": p.name, "kind": p.kind, "side": side,
            "side_from": side_from, "release": p.release,
            "mesh": f"meshes/{p.kind}s/{p.file}.glb", **{k: s[k] for k in (
                "triangles_before", "triangles_after", "error_mm", "centre", "bbox")},
        })
    entries.sort(key=lambda e: (e["kind"], e["name"].lower(), e["file"]))
    sides = check_sides(entries)
    check_expected(entries)
    inside_out = [e["name"] for e in entries
                  if e["kind"] == "bone" and stats[e["file"]]["watertight"]
                  and not stats[e["file"]]["volume_positive"]]

    subprocess.run(["node", str(ROOT / "tools/pack_meshes.mjs"),
                    str(out / "meshes/bones"), str(out / "meshes/muscles")], check=True, cwd=ROOT)

    mapped = [(bone_id(e["name"], vocab), e) for e in entries if e["kind"] == "bone"]
    write_json(out / "skeleton.json", [
        {"bone": bone, "name": {"value": e["name"], "source": e["release"]},
         "fma": {"value": e["fma"], "source": e["release"]},
         "mesh": {"value": {e["side"]: e["mesh"]}, "source": e["release"]}}
        for bone, e in mapped])
    write_json(out / "shapes.json", [e for e in entries if e["kind"] == "muscle"])

    sources_path = out / "sources.json"
    kept = json.loads(sources_path.read_text()) if sources_path.is_file() else {}
    write_json(sources_path, kept | source_entries())

    def count(kind):
        return sum(1 for e in entries if e["kind"] == kind)

    skipped = sorted({p.name for p in source.parts
                      if bp3d.NOT_A_MUSCLE.search(p.name.lower()) and p.kind == "other"},
                     key=lambda n: (n.lower(), n))  # names differing only in case need a fixed order
    thinnest = sorted((e for e in entries if stats[e["file"]]["thickness_mm"]),
                      key=lambda e: e["error_mm"] / stats[e["file"]]["thickness_mm"], reverse=True)
    shaped = {b for b, _ in mapped}
    groups = load_vocab()["bone_groups"]
    shaped |= {groups[b] for b in shaped if b in groups}  # a group is covered by its bones
    write_json(out / "import-report.json", {
        "inputs": {d.name: d.sha256 for d in bp3d.releases()[RELEASE].files},
        "tolerance_mm": {k: v * 1000 for k, v in TOLERANCE_M.items()},
        "frame": frame, "sides": sides, "named_parts_on_the_other_side": other_side(source),
        "counts": {kind: count(kind) for kind in ("bone", "muscle")},
        "triangles": {kind: {
            "before": sum(e["triangles_before"] for e in entries if e["kind"] == kind),
            "after": sum(e["triangles_after"] for e in entries if e["kind"] == kind),
        } for kind in ("bone", "muscle")},
        "max_error_mm": max(e["error_mm"] for e in entries),
        "not_reduced": sum(e["triangles_before"] == e["triangles_after"] for e in entries),
        "split_into_more_pieces": sum(stats[e["file"]]["split"] for e in entries),
        "bones_in_vocabulary_without_shape": sorted(set(vocab) - shaped - {
            v for v, k in vocab.items() if k == "soft_tissue"}),
        "bone_shapes_without_vocabulary_entry": sorted((p.name for p in unmapped), key=str.lower),
        "hard_parts": {"with_entry": len(mapped), "without_entry": len(unmapped)},
        "teeth_left_out": len({p.name.lower() for p in source.parts if p.kind == "tooth"}),
        "largest_error_against_thickness": [
            {"file": e["file"], "name": e["name"], "error_mm": e["error_mm"],
             "thickness_mm": stats[e["file"]]["thickness_mm"]} for e in thinnest[:10]],
        "bones_inside_out": inside_out,
        "not_imported_soft_tissue": skipped,
    })
    print(f"wrote {count('bone')} bone and {count('muscle')} muscle shapes to {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, default=ROOT / "downloads/bp3d")
    parser.add_argument("--out", type=Path, default=ROOT / "data/atlas")
    parser.add_argument("--fetch", action="store_true", help="download missing inputs from DBCLS")
    args = parser.parse_args()
    if args.fetch:
        for release in bp3d.releases().values():
            for download in release.files:
                bp3d.fetch(args.downloads, download)
    run(args.downloads, args.out)


if __name__ == "__main__":
    main()
