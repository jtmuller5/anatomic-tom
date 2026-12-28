"""Join muscle records to their shapes when the viewer's data is built.

The join is made here and never written into the muscle JSON, which
tools/make_records.py overwrites. A record says what a muscle does;
shape-matches.json says which meshes are that muscle.
"""

import json
from pathlib import Path

from .validate import Report, check_preview, validate

LINK_SOURCE = "shape_links"
_LINK_ENTRY = {
    "title": "anatomic-tom: which 3D shape is which muscle, matched by name and FMA id",
    "licence": "Our own work",
}


def check(dataset: Path, canonical: Path, *, fixtures: bool = False,
          regions: set[str] | None = None, partial: bool = False) -> Report:
    """validate(), plus the shapes. With partial, muscles not yet written are no error."""
    report = validate(dataset, canonical, fixtures=fixtures, regions=regions)
    if partial:
        report.errors = [e for e in report.errors if e.code != "ABSENT_MUSCLE"]
    if (dataset / "shapes.json").is_file():
        shapes = check_preview(dataset)
        report.errors += [e for e in shapes.errors if e not in report.errors]
        report.shapes = shapes.shapes
    # Counted after the join, so it says what the body will show.
    shaped = sum(1 for m in link(dataset, report.muscles, report.shapes)[0] if m["shapes"] or m.get("mesh"))
    if shaped < len(report.muscles):
        report.warn("NO_DATA", "records", f"{len(report.muscles) - shaped} with no 3D shape of their own")
    return report


def link(dataset: Path, muscles: list[dict], shapes: list[dict]) -> tuple[list[dict], list[dict]]:
    """(muscles, shapes) as the viewer reads them: each names the other.

    A data set without shapes.json (the fixtures) names its meshes in the records,
    and each of those becomes a shape of its own.
    """
    if not shapes:
        shapes = [{"file": f"{m['id']}:{side}", "name": m["name"]["value"], "side": side, "mesh": path,
                   "records": [m["id"]]}
                  for m in muscles for side, path in m.get("mesh", {}).get("value", {}).items()]
        by_record = {m["id"]: [s["file"] for s in shapes if m["id"] in s["records"]] for m in muscles}
        return [m | {"shapes": by_record[m["id"]]} for m in muscles], shapes

    matches_path = dataset / "shape-matches.json"
    matched = json.loads(matches_path.read_text())["matched"] if matches_path.is_file() else {}
    records: dict[str, list[str]] = {}
    linked = []
    for muscle in muscles:
        match = matched.get(muscle["id"], {"files": []})
        for file in match["files"]:
            records.setdefault(file, []).append(muscle["id"])
        linked.append(muscle | {"shapes": match["files"]}
                      | ({"covers_more": match["covers_more"]} if "covers_more" in match else {}))
    return linked, [s | {"records": sorted(records.get(s["file"], []))} for s in shapes]


def link_sources(shapes: list[dict]) -> dict:
    return {LINK_SOURCE: _LINK_ENTRY} if any("release" in s for s in shapes) else {}
