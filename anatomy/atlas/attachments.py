"""Where muscles meet bone, as computed patches (data/atlas/attachments.json).

The file is one list for every muscle and runs to megabytes, so the build cuts
it into a small file per muscle, which the viewer loads when the muscle is opened.
"""

import json
import math
from collections import defaultdict
from pathlib import Path

PATCH_FIELDS = ("side", "role", "bone", "bone_fma", "entries", "confidence", "point", "vertices", "triangles")
NONE_FIELDS = ("side", "role", "entry", "reason")

# tools/attach.py writes why a patch is doubtful as notes joined with "; ". A
# reader gets these few words; the other notes don't lower the confidence.
DOUBTS = (
    ("short of the bone", "a shape stops short of the bone"),
    ("shared tendon", "a shape stops short of the bone"),
    ("away from the expected end", "a shape meets the bone away from the expected end"),
    ("lower and upper side", "origin and insertion are hard to tell apart"),
    ("told apart by the vertebra", "origin and insertion are hard to tell apart"),
    ("cannot be told apart", "origin and insertion are hard to tell apart"),
    ("only the record's bone limits", "the 3D shape covers more than this muscle"),
    ("two parts of the hip bone", "two parts of the hip bone are named"),
    ("only outside the part", "a shape misses the part of the bone named"),
    ("cannot be placed", "the source names part of a ridge or line"),
    ("far from where the named landmark", "a mark lies far from the named landmark"),
    ("found on one side only", "left and right don't agree"),
    ("left and right points", "left and right don't agree"),
)


def doubts(patch: dict) -> list[str]:
    """Why a low confidence patch is one, each reason once."""
    return list(dict.fromkeys(words for note, words in DOUBTS if note in patch.get("why", "")))


def problems(document: dict, muscles: set[str], shapes: set[str]) -> list[str]:
    """What would make a patch draw wrongly. shapes holds "bone:mesh" keys."""
    out = []
    for i, patch in enumerate(document.get("patches", [])):
        where = f"patch {i} ({patch.get('muscle')})"
        if patch.get("muscle") not in muscles:
            out.append(f"{where}: no such muscle")
        if f"{patch.get('bone')}:{patch.get('bone_fma')}" not in shapes:
            out.append(f"{where}: no bone shape {patch.get('bone')} {patch.get('bone_fma')}")
        points = [patch.get("point", []), *patch.get("vertices", [])]
        if any(len(p) != 3 or not all(math.isfinite(x) for x in p) for p in points):
            out.append(f"{where}: a point is not three numbers")
        count = len(patch.get("vertices", []))
        if any(not 0 <= v < count for t in patch.get("triangles", []) for v in t):
            out.append(f"{where}: a triangle names a missing point")
    return out


def write(dataset: Path, out: Path, muscles: set[str], shapes: set[str], sources: set[str]) -> dict | None:
    """Write out/attachments/<muscle>.json. Returns what atlas.json says about them, or None."""
    path = dataset / "attachments.json"
    if not path.is_file():
        return None
    document = json.loads(path.read_text())
    wrong = problems(document, muscles, shapes)
    if document.get("source") not in sources:
        wrong.append(f"source {document.get('source')!r} is not in the sources")
    if wrong:
        raise ValueError(f"attachments.json: {len(wrong)} problems, first: {wrong[0]}")
    per = defaultdict(lambda: {"patches": [], "none": []})
    for key, fields in (("patches", PATCH_FIELDS), ("none", NONE_FIELDS)):
        for row in document.get(key, []):
            if row["muscle"] in muscles:
                cut = {f: row[f] for f in fields if f in row}
                if key == "patches" and row.get("confidence") == "low":
                    cut["doubts"] = doubts(row)
                per[row["muscle"]][key].append(cut)
    folder = out / "attachments"
    folder.mkdir()
    for muscle, rows in per.items():
        (folder / f"{muscle}.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    return {"source": document["source"], "note": document["note"], "muscles": sorted(per)}
