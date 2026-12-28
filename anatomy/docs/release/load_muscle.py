"""Load one muscle, its facts, its shapes and its attachments. Python 3.9+, no packages.

    python examples/load_muscle.py [muscle_id]
"""

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(name):
    return json.loads((ROOT / name).read_text())


def mesh(path):
    """(vertices, triangles) of one of this release's GLB files."""
    data = (ROOT / path).read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    binary = data[20 + length + 8:]

    def values(index):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        kind = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[accessor["componentType"]]
        size = {"SCALAR": 1, "VEC3": 3}[accessor["type"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        step = view.get("byteStride") or size * struct.calcsize(kind)
        return [struct.unpack_from(f"<{size}{kind}", binary, start + i * step) for i in range(accessor["count"])]

    vertices, triangles = [], []
    for part in doc["meshes"]:
        for primitive in part["primitives"]:
            base = len(vertices)
            vertices += values(primitive["attributes"]["POSITION"])
            flat = [v[0] + base for v in values(primitive["indices"])]
            triangles += [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    return vertices, triangles


def muscle(muscle_id):
    record = next(r for r in read("data/muscles.json") if r["id"] == muscle_id)
    shapes = {s["file"]: s for s in read("data/shapes.json")}
    files = read("data/shape-matches.json")["matched"].get(muscle_id, {}).get("files", [])
    patches = [p for p in read("data/attachments.json")["patches"] if p["muscle"] == muscle_id]
    return record, [shapes[f] for f in files], patches


def main():
    wanted = sys.argv[1] if len(sys.argv) > 1 else "brachialis_muscle"
    record, shapes, patches = muscle(wanted)
    print(record["name"]["value"], f"({record['latin_name']['value']})")
    for end in ("origins", "insertions"):
        for site in record[end]:
            print(f"  {end[:-1]}: {site['bone']['value']} [{site['bone']['source']}]")
    for action in record["actions"]:
        print(f"  action: {action['joint']['value']} {action['movement']['value']}")
    for shape in shapes:
        vertices, triangles = mesh(shape["mesh"])
        print(f"  shape {shape['name']}: {len(vertices)} vertices, {len(triangles)} triangles ({shape['mesh']})")
    for p in patches:
        print(f"  attachment {p['side']} {p['role']} on {p['bone']}: centre {p['point']} m, "
              f"{p['area_mm2']} mm2, confidence {p['confidence']} (computed)")


if __name__ == "__main__":
    main()
