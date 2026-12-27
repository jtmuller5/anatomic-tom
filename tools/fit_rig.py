"""Build data/atlas/rig.json: every movement, fitted to our own bones.

    uv run --group mesh python tools/fit_rig.py [--check]

Inputs, all committed: data/rig/movements.csv (ranges and source ids per joint
and movement), data/rig/sources.json (those sources), data/atlas/skeleton.json
and its bone shapes. Joint centres and axes are found on those shapes, left and
right separately. Frame: +X the body's left, +Y up, +Z front, metres.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from rig_bones import ROOT, SIDES, Skeleton, load, unit
from rig_steps import Rig

DATA = ROOT / "data" / "atlas"
TABLE = ROOT / "data" / "rig"

OWN = {
    "own_landmarks": "Joint centres and axes found on the BodyParts3D bones by tools/fit_rig.py, "
                     "from a landmark definition we wrote for each joint.",
    "own_axes": "A body axis (side to side, up, or front to back), used where no landmark line is defined.",
    "own_range": "The part of the sourced range that one joint plays: less what our model already has bent, "
                 "or without the share another joint gives.",
    "own_shares": "A spine bend shared evenly between levels where no source gives a share for every level.",
    "own_weights": "A spine bend shared between levels in proportion to per-level values from a source "
                   "(FUJL, FUJR or PEARCY side-bending), scaled so that the levels add up to the range played.",
    "own_hanging": "A turn of the collarbone or blade is undone at the joint further out, so that the arm "
                   "hangs as it does in a shrug. The source gives no angle for this: it is the same as the turn.",
    "own_curve": "How a coupled bone follows the joint. The last value of the source table is held beyond it.",
    "own_offset": "A distance taken from a model or study of another body and used as it is, not scaled.",
    "own_chains": "Which bone shapes each step carries, chosen by us from the joint.",
    "own_seated": "A centre started at its landmark and moved, across the axis, to where the joint faces of "
                  "our two bones stay together through the movement. The kneecap's path round the knee is "
                  "found the same way.",
    "own_start": "The pose the source starts the movement from, built from another movement.",
}


def sources() -> dict:
    cited = json.loads((TABLE / "sources.json").read_text())
    return cited | {key: {"title": "anatomic-tom: our own definition", "licence": "Our own", "note": note}
                    for key, note in OWN.items()}


def table() -> dict:
    with open(TABLE / "movements.csv", newline="") as f:
        return {(r["joint"], r["movement"]): r for r in csv.DictReader(f)}


def build(skeleton: Skeleton) -> Rig:
    rig = Rig(skeleton, table())
    rig.spine()
    rig.jaw()
    rig.girdle_and_arm()
    rig.hand()
    rig.leg()
    rig.foot()
    rig.rest()
    return rig


def compact(document) -> str:
    """One line per movement and chain, so a diff shows what changed."""
    def line(value):
        return json.dumps(value, separators=(", ", ": "))

    parts = []
    for key, value in document.items():
        if isinstance(value, dict):
            body = ",\n".join(f"  {line(name)}: {line(item)}" for name, item in value.items())
            parts.append(f' "{key}": {{\n{body}\n }}')
        else:
            body = ",\n".join(f"  {line(item)}" for item in value)
            parts.append(f' "{key}": [\n{body}\n ]')
    return "{\n" + ",\n".join(parts) + "\n}\n"


def report(rig: Rig) -> None:
    print("sphere fits (mm): bone side radius residual")
    for bone, side, radius, residual in rig.skeleton.fits:
        print(f"  {bone:10} {side:5} {radius:5.1f} {residual:4.1f}")
    print("pivots, left against mirrored right (mm):")
    for name, (left, right) in sorted(rig.pivots.items()):
        gap = np.linalg.norm(left - right * [-1, 1, 1]) * 1000
        print(f"  {name:28} {gap:5.1f}  left {np.round(left, 3)}")
    print("centres moved off their landmarks to keep the joint together (mm):")
    for name, mm in sorted(rig.moved.items()):
        print(f"  {name:32} {mm:5.1f}")
    print("fitted axis against the nominal one (degrees):")
    for name, angle in sorted(rig.angles.items()):
        print(f"  {name:40} {angle:5.1f}{'  LOOK' if angle > 20 else ''}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the committed rig.json differs")
    args = parser.parse_args()
    rig = build(Skeleton(load(DATA)))
    rig_text = compact(rig.document())
    cited = json.dumps(sources(), indent=1) + "\n"
    files = {DATA / "rig.json": rig_text, DATA / "sources" / "rig.json": cited}
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, text in files.items() if not p.is_file() or p.read_text() != text]
        if stale:
            print("stale:", ", ".join(stale))
            return 1
        return 0
    for path, text in files.items():
        path.write_text(text)
    report(rig)
    print(f"{len(rig.movements)} movements play, {len(rig.unplayed)} do not; rig.json {len(rig_text)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
