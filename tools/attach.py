"""Compute every muscle's origin and insertion on the bones.

    uv run --group mesh python tools/attach.py                        # records in this folder
    uv run --group mesh python tools/attach.py --ref <branch> ...     # also records on branches
    uv run --group mesh python tools/attach.py --shapes-ref <branch>  # muscle-to-shape links from a branch

Writes data/atlas/attachments.json and data/atlas/sources/attachments.json, and prints
what got no patch. Needs `npm ci` first (node decodes the meshes).
"""

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from atlas import attach  # noqa: E402
from atlas.paths import ATLAS  # noqa: E402

NOTE = ("Positions computed by us from BodyParts3D shapes and the bone each record names. "
        "Nobody measured them. Confidence 'low' means approximate.")
SOURCE = {"attachments_computed": {
    "title": "Attachment positions computed by anatomic-tom from BodyParts3D shapes (not measured)",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "url": "https://dbarchive.biosciencedbc.jp/data/bodyparts3d/20110915/README_e.html",
    "attribution": "BodyParts3D, Copyright© The Database Center for Life Science, licensed under CC BY 4.0",
    "note": NOTE + " Derived from the BodyParts3D meshes, which we modified.",
}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", action="append", default=[], help="git ref to read records from as well")
    parser.add_argument("--shapes-ref", help="git ref to read data/atlas/shape-matches.json from")
    parser.add_argument("--region", action="append", help="only these regions")
    parser.add_argument("--out", type=Path, default=ATLAS / "attachments.json")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    records, origin = attach.load_records(args.ref, args.region)
    log = (lambda *_: None) if args.quiet else (lambda region, muscle: print(f"  {region}/{muscle}", file=sys.stderr))
    patches, none, conflicts = attach.compute(attach.Atlas(shapes_ref=args.shapes_ref), records, log)
    for number, item in enumerate(patches):
        item["id"] = number
    head = {"schema": 1, "licence": "CC BY 4.0, anatomic-tom by Joe Muller; what it cites keeps its own licence", "note": NOTE, "source": "attachments_computed", "records": origin,
            "shape_links": attach.git("rev-parse", "--short", args.shapes_ref).strip() if args.shapes_ref
            else "working tree"}
    rows = lambda items: "[\n" + ",\n".join(
        " " + json.dumps(i, separators=(",", ":"), ensure_ascii=False) for i in items) + "\n]"
    args.out.write_text(json.dumps(head)[:-1] + f',\n"patches": {rows(patches)},\n"none": {rows(none)},\n'
                        f'"conflicts": {rows(conflicts)}}}\n')
    if args.out == ATLAS / "attachments.json":
        (ATLAS / "sources" / "attachments.json").write_text(json.dumps(SOURCE, indent=1, ensure_ascii=False) + "\n")

    print("records:", {r: v["records"] for r, v in origin.items()})
    print("patches:", len(patches), dict(collections.Counter(p["confidence"] for p in patches)))
    print("no patch:", len(none), "conflicts:", len(conflicts), f"size: {args.out.stat().st_size / 1e6:.2f} MB")
    for row in none:
        if "no bone patch" not in row["reason"]:
            print(f"  NONE {row['region']}/{row['muscle']} {row['side']} {row['role']} {row['bone']}: {row['reason']}")
    for row in conflicts:
        print("  CONFLICT", json.dumps(row))


if __name__ == "__main__":
    main()
