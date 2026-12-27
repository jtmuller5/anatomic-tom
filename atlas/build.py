"""Turn a checked data set into the files the viewer loads."""

import gzip
import json
import shutil
from pathlib import Path

from .attachments import write as write_attachments
from .link import link, link_sources
from .validate import Report, load_vocab


SHAPE_FIELDS = ("turn", "file", "fma", "name", "side", "side_from", "release", "mesh", "records")


def pack(dataset: Path, paths: list[str], target: Path) -> dict:
    """Join many GLB files into one gzipped download. Returns path -> [offset, length].

    Each mesh stays a whole GLB of its own inside the pack, so the data set's
    files remain the truth and a muscle stays separately selectable. Offsets
    are into the unpacked bytes. The pack is gzipped here, not left to the web
    server, and named so that no server mistakes it for a transfer encoding.
    """
    index, joined = {}, bytearray()
    for relative in paths:
        data = (dataset / relative).read_bytes()
        index[relative] = [len(joined), len(data)]
        joined += data
    target.write_bytes(gzip.compress(bytes(joined), 9, mtime=0))
    return index


def built_aliases(aliases: list, muscles: set[str]) -> list:
    """The everyday names, keeping the muscles this data set has. tests/ checks the full list."""
    out = [a | {"muscles": [m for m in a["muscles"] if m in muscles]} for a in aliases]
    return [a for a in out if a["muscles"] or "note" in a]


def build(dataset: Path, report: Report, out: Path, *, fixtures: bool, listed: int = 0) -> None:
    """Write out/atlas.json and one pack each of the referenced bone and muscle meshes."""
    if report.errors:
        raise ValueError("refusing to build invalid data")
    if out.exists():
        # Only ever remove a folder an earlier build made.
        if any(out.iterdir()) and not (out / "atlas.json").is_file():
            raise ValueError(f"{out} is not empty and was not written by a build")
        shutil.rmtree(out)
    out.mkdir(parents=True)

    def referenced(records):
        return sorted({p for r in records if "mesh" in r for p in r["mesh"]["value"].values()})

    muscles, shapes = link(dataset, report.muscles, report.shapes)
    muscle_paths = sorted(s["mesh"] for s in shapes)
    packs = {}
    for kind, paths in (("bones", referenced(report.skeleton)), ("muscles", muscle_paths)):
        packs[kind] = {"file": f"{kind}.pack.bin", "entries": pack(dataset, paths, out / f"{kind}.pack.bin")}

    vocab = load_vocab()
    # The side each shape is best seen from, measured by tools/tap_census.mjs.
    views = dataset / "views.json"
    turns = json.loads(views.read_text()) if views.is_file() else {}
    shapes = [s | {"turn": turns[s["file"]]} if s["file"] in turns else s for s in shapes]
    atlas = {
        "fixtures": fixtures,
        "listed": listed,  # muscles and parts in the canonical list, written or not
        "muscles": sorted(muscles, key=lambda m: m["name"]["value"].casefold()),
        # Only what the viewer reads; the measurements stay in shapes.json.
        "shapes": sorted(({k: s[k] for k in SHAPE_FIELDS if k in s} for s in shapes),
                         key=lambda s: (s["name"].casefold(), s["file"])),
        "sources": report.sources | link_sources(shapes),
        "skeleton": report.skeleton,
        "rig": report.rig or {"chains": {}, "movements": [], "unplayed": []},
        "regions": vocab["regions"],
        "aliases": built_aliases(vocab["aliases"], {m["id"] for m in muscles}),
        "through": [[t["through"], t["to"]] for t in vocab["tap-through"]],
        "joints": vocab["joint_phrases"],
        "packs": packs,
    }
    marks = write_attachments(dataset, out, {m["id"] for m in muscles},
                              {f"{b['bone']}:{Path(mesh).stem}" for b in report.skeleton
                               for mesh in b["mesh"]["value"].values()}, set(report.sources))
    if marks:
        atlas["attachments"] = marks
    (out / "atlas.json").write_text(json.dumps(atlas, separators=(",", ":")) + "\n")
