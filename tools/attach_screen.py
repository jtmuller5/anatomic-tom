"""Compare each patch's extent with the words of its record, on every bone.

    uv run --group mesh python tools/attach_screen.py          # after tools/attach.py

A position is 0 at the upper or near end of the bone, 1 at the far end. Lists three
things: patches outside the part named; patches whose record uses a word of place that
is not turned into a part of the bone; long-bone patches covering most of the bone.
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from atlas import attach, attach_extent  # noqa: E402
from atlas.paths import ATLAS  # noqa: E402

PLACE = re.compile(r"\b(upper|lower|lowest|highest|middle|half|third|quarter|head|knob|end|base|apex|top|"
                   r"bottom|tip|neck|shaft|halfway)\b", re.I)


def main() -> int:
    data = json.loads((ATLAS / "attachments.json").read_text())
    records, _ = attach.load_records([])
    atlas = attach.Atlas()
    outside, unbounded, long_reach, others = [], [], [], []
    for p in data["patches"]:
        key = p["role"] + "s"
        entries = [records[p["muscle"]][key][i] for i in p["entries"]]
        bone = atlas.meshes.fine(next(q for (name, _), paths in atlas.bones.items() for q in paths
                                      if Path(q).stem == p["bone_fma"]))
        d = attach_extent.position(bone, p["bone"])
        surface = trimesh.Trimesh(p["vertices"], p["triangles"], process=False)
        mine = d[cKDTree(bone.vertices).query(surface.sample(300, seed=0))[1]]
        span = f"{mine.min() * 100:.0f}-{mine.max() * 100:.0f}%"
        words = " / ".join((e.get("text") or {}).get("value") or "" for e in entries)
        line = f"{p['muscle']} {p['side']} {p['role']} {p['bone']} {span} {p['confidence']} | {words}"
        allowed, lost = attach_extent.inside(bone, p["bone"], entries)
        if not any(attach_extent.named_member(p["bone"], e) for e in entries):
            others.append(line)
        if allowed is not None:
            share = float((~allowed[cKDTree(bone.vertices).query(surface.sample(300, seed=0))[1]]).mean())
            if share > 0.1:
                outside.append(f"{share:.0%} outside: {line}")
        elif PLACE.search(words) or lost:
            unbounded.append(line)
        if allowed is None and attach_extent.LONG.search(p["bone"]) and np.ptp(mine) > 0.6:
            long_reach.append(line)
    for title, lines in (("Outside the part named", outside), ("A rib or vertebra the record does not name", others),
                         ("A word of place that bounds nothing", unbounded),
                         ("Long bones: covers over 60%", long_reach)):
        print(f"\n## {title}: {len(lines)}")
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
