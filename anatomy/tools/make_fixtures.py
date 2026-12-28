"""Write data/fixtures: made-up muscles with placeholder shapes. Not anatomy.

    uv run --group mesh python tools/make_fixtures.py
"""

import json
from pathlib import Path

import numpy as np
import trimesh

OUT = Path(__file__).resolve().parent.parent / "data" / "fixtures"
SRC = "fixture_source"
SIDE_X = {"left": 1.0, "right": -1.0}


def s(value, source=SRC):
    return {"value": value, "source": source}


def capsule(name: str, start, end, radius: float) -> str:
    start, end = np.array(start, float), np.array(end, float)
    axis = end - start
    length = np.linalg.norm(axis)
    mesh = trimesh.creation.capsule(height=length, radius=radius, count=[12, 12])
    mesh.apply_translation([0, 0, -mesh.bounds.mean(axis=0)[2]])
    mesh.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], axis / length))
    mesh.apply_translation((start + end) / 2)
    relative = f"meshes/{name}.glb"
    mesh.export(OUT / relative)
    return relative


def sided(name: str, start, end, radius: float) -> dict:
    """Left and right copies of a shape given for the left (+X) side."""
    return {
        side: capsule(f"{name}_{side}", [start[0] * x, *start[1:]], [end[0] * x, *end[1:]], radius)
        for side, x in SIDE_X.items()
    }


def both(point):
    return {side: [point[0] * x, point[1], point[2]] for side, x in SIDE_X.items()}


def attachment(bone, label, point=None):
    out = {"bone": s(bone), "landmark": s(f"Fixture landmark {label}"),
           "text": s(f"Made-up attachment {label}, here to test the viewer.")}
    if point:
        out["coordinates"] = s(both(point))
    return out


def action(joint, movement, role):
    return {"joint": s(joint), "movement": s(movement), "role": s(role)}


def muscle(muscle_id, letter, region, paired, **rest):
    record = {
        "id": muscle_id, "fixture": True,
        "name": s(f"Fixture muscle {letter}"), "latin_name": s(f"Musculus fixturae {letter}"),
        "region": s(region), "paired": s(paired),
        "origins": [], "insertions": [], "actions": [], "training_areas": s([]),
    }
    record.update(rest)
    return record


def main() -> None:
    (OUT / "meshes").mkdir(parents=True, exist_ok=True)
    (OUT / "muscles").mkdir(exist_ok=True)

    skeleton = [
        {"bone": "sternum", "mesh": s({"mid": capsule("torso", [0, 0.95, -0.02], [0, 1.42, -0.02], 0.09)})},
        {"bone": "humerus", "mesh": s(sided("humerus", [0.2, 1.4, 0], [0.24, 1.1, 0], 0.022))},
        {"bone": "radius", "mesh": s(sided("radius", [0.24, 1.09, 0], [0.27, 0.84, 0], 0.018))},
    ]
    muscles = [
        # A: everything filled in, including an action that can be played.
        muscle("fixture_muscle_a", "A", "arm", True,
               origins=[attachment("scapula", "A1", [0.19, 1.39, 0.03])],
               insertions=[attachment("radius", "A2", [0.245, 1.06, 0.025])],
               actions=[action("elbow", "flexion", "prime_mover"),
                        action("radioulnar", "supination", "synergist")],
               nerve=s("Fixture nerve"),
               mesh=s(sided("muscle_a", [0.2, 1.34, 0.045], [0.235, 1.14, 0.045], 0.03)),
               training_areas=s(["biceps"])),
        # B: a parent with attachments in words only and no shape of its own.
        muscle("fixture_muscle_b", "B", "arm", True,
               origins=[attachment("humerus", "B1")], insertions=[attachment("ulna", "B2")],
               actions=[action("elbow", "extension", "unspecified")], training_areas=s(["triceps"])),
        # B head: a shape, but no actions recorded.
        muscle("fixture_muscle_b_head", "B, first head", "arm", True,
               parent=s("fixture_muscle_b"),
               origins=[attachment("humerus", "B3", [0.215, 1.3, -0.025])],
               insertions=[attachment("ulna", "B4", [0.245, 1.08, -0.02])],
               mesh=s(sided("muscle_b_head", [0.205, 1.32, -0.045], [0.235, 1.13, -0.045], 0.028))),
        # C: unpaired and empty. A long name, to check that nothing overflows.
        muscle("fixture_muscle_c", "C with a deliberately very long name", "abdomen", False),
    ]
    muscles[3]["latin_name"] = s(None)
    rig = {
        "chains": {"forearm": s(["radius"])},
        "movements": [{
            "joint": "elbow", "movement": "flexion", "range": {"value": 90, "unit": "deg", "source": SRC},
            "plays": {"value": 90, "unit": "deg", "source": SRC}, "sides": "bone",
            "steps": [{"chain": "forearm", "turn": s(90), "pivot": s(both([0.24, 1.095, 0])),
                       "axis": s({"left": [-1, 0, 0], "right": [-1, 0, 0]})}],
        }],
        "unplayed": [{"joint": "elbow", "movement": "extension", "reason": "Made up: nothing to show."}],
    }
    sources = {SRC: {"title": "Made up for testing. Not anatomy.", "licence": "none",
                     "fixture": True}}

    def write(path, value):
        (OUT / path).write_text(json.dumps(value, indent=1) + "\n")

    for record in muscles:
        write(f"muscles/{record['id']}.json", record)
    write("sources.json", sources)
    write("skeleton.json", skeleton)
    write("rig.json", rig)
    # One patch on each end of muscle A, lying on the fixture bones.
    patch = lambda role, bone, mesh, y: {  # noqa: E731
        "muscle": "fixture_muscle_a", "side": "left", "role": role, "bone": bone, "bone_fma": mesh,
        "entries": [0], "confidence": "low" if role == "insertion" else "high", "point": [0.26, y, 0.02],
        "vertices": [[0.25, y, 0.02], [0.27, y, 0.02], [0.26, y + 0.02, 0.02]], "triangles": [[0, 1, 2]]}
    write("attachments.json", {
        "source": SRC, "note": "Made up for testing.",
        "patches": [patch("origin", "humerus", "humerus_left", 1.3), patch("insertion", "radius", "radius_left", 0.9)],
        "none": [{"muscle": "fixture_muscle_b", "side": "left", "role": "origin", "entry": 0,
                  "reason": "made up: no patch"}]})
    rows = ["id,english_name,latin_name,region,paired,parent,source"]
    rows += [
        ",".join([m["id"], f'"{m["name"]["value"]}"', m["latin_name"]["value"] or "",
                  m["region"]["value"], str(m["paired"]["value"]).lower(),
                  m.get("parent", {}).get("value", ""), SRC])
        for m in muscles
    ]
    (OUT / "canonical.csv").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
