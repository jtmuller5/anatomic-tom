"""The manifest of the atlas's parts, and a self-contained release folder.

    uv run python -m atlas manifest          write data/atlas/manifest.json
    uv run python -m atlas release [--out D] write D/atlas-<version>/ (default release/)

Nothing here reads a clock or git, so the same files give the same checksums.
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from .paths import ROOT

MANIFEST = "data/atlas/manifest.json"
PARTS = ("data/atlas/**/*", "data/skeleton/**/*", "data/examples/**/*", "data/rig/movements.csv", "data/rig/sources.json",
         "data/canonical/muscles.csv", "vocab/**/*", "schema/*.json")
SOURCE_FILES = ("data/atlas/sources.json", "data/atlas/sources/*.json", "data/rig/sources.json")
OURS = "CC BY 4.0 for our own work; what it cites keeps its own licence (see sources)"
MOVEMENT = "CC BY 4.0: the movement (anatomic-tom by Joe Muller) and the bone lengths (BodyParts3D); credit both"
UNSETTLED = "Not covered by our CC BY 4.0: these lengths' reuse terms are not settled (see sources)"
NOT_SETTLED = re.compile(r"not (yet )?settled|unsettled", re.IGNORECASE)
OPTIONAL = "data/skeleton/characters/"   # left out of a release when unsettled; anything else stops the build
FIELDS = ("path", "kind", "version", "sources", "licence", "changes", "unit", "bytes", "sha256")


def version(root: Path = ROOT) -> str:
    return (root / "VERSION").read_text().strip()


def parts(root: Path = ROOT) -> list[str]:
    found = {p.relative_to(root).as_posix() for pattern in PARTS for p in root.glob(pattern) if p.is_file()}
    return sorted(found - {MANIFEST})


def sources(root: Path = ROOT) -> dict:
    out = {"shape_links": {"title": "anatomic-tom: which 3D shape is which muscle, matched by name and FMA id",
                           "licence": "CC BY 4.0", "note": "Our own work."}}
    for pattern in SOURCE_FILES:
        for path in sorted(root.glob(pattern)):
            out.update(json.loads(path.read_text()))
    return out


def unsettled(entry: dict, known: dict) -> bool:
    """The manifest entry, or a source it cites, says the reuse terms are not settled."""
    said = [entry["licence"]] + [known[i].get(k, "") for i in entry["sources"] for k in ("licence", "note")]
    return any(NOT_SETTLED.search(text) for text in said)


def cited(node, out: set) -> set:
    if isinstance(node, dict):
        if isinstance(node.get("source"), str) and " " not in node["source"]:
            out.add(node["source"])
        for value in node.values():
            cited(value, out)
    elif isinstance(node, list):
        for value in node:
            cited(value, out)
    return out


def describe(root: Path, path: str, releases: dict) -> dict:
    """What a part is, where it comes from and what we changed. Unknown kinds get no source."""
    name = path.rsplit("/", 1)[-1]
    kind, ids, changes, unit = "", set(), "Written by us.", "none"
    if name.endswith(".json") and not path.startswith(("schema/", "vocab/")):
        ids = set() if path.startswith("data/examples/") else cited(json.loads((root / path).read_text()), set())
    if name == "sources.json" or "/sources/" in path:
        kind, ids, changes = "sources", {"atlas_own"}, "List of the sources we cite, written by us."
    elif path.startswith("data/examples/"):
        kind, unit = "movement", "m, s"
        ids = {"anatomic_tom_movements", "free_exercise_db", "atlas_own", "bp3d_3_0"}
        changes = "A movement written by hand as a description and posed on the atlas man's own bone lengths."
    elif path.startswith("data/atlas/meshes/"):
        kind, unit = "mesh", "m"
        ids = {releases.get(path.removeprefix("data/atlas/"), "")} - {""}
        changes = ("From BodyParts3D: turned into our frame (+Y up, +Z front, +X the body's left), scaled to "
                   "metres, triangles reduced, positions quantised, meshopt compressed.")
    elif path.startswith("data/atlas/muscles/"):
        kind, changes = "record", "Facts read from the cited sources and written in our own structure and words."
    elif name == "attachments.json":
        kind, unit = "attachments", "m"
        ids |= {"bp3d_3_0"}
        changes = "Computed by us from the bone shapes and the records. Nobody measured them."
    elif path.startswith("data/skeleton/"):
        kind, unit = "skeleton", "m, deg"
        ids |= {"atlas_own", "bp3d_3_0"}
        changes = "Made by tools/make_skeleton.py from the bone shapes, rig.json and the movement ranges."
    elif name in ("rig.json", "movements.csv"):
        kind, unit = "rig", "m, deg"
        ids |= {"atlas_own"}
        if name == "movements.csv":
            with open(root / path, newline="") as f:
                ids |= {f"mv_{r['degrees_source'].lower()}" for r in csv.DictReader(f) if r["degrees_source"]}
    elif name == "muscles.csv":
        kind, ids = "vocabulary", {"ta2_terms", "atlas_own"}
    elif path.startswith("vocab/"):
        kind, ids = "vocabulary", {"atlas_own"}
    elif path.startswith("schema/"):
        kind, ids = "schema", {"atlas_own"}
    elif name == "LICENCE-BodyParts3D.md":
        kind, ids, changes = "licence", {"bp3d_3_0"}, "The credit and licence of BodyParts3D."
    elif path.startswith("data/atlas/"):
        kind, unit = "data", "m" if name in ("shapes.json", "views.json", "import-report.json") else "none"
        ids |= {"shape_links" if name.startswith("shape-") else "atlas_own", "bp3d_3_0"}
        changes = "Made by our tools from the shapes and records."
    licence = "CC BY 4.0" if ids and all(i.startswith("bp3d") for i in ids) else OURS
    if kind == "movement":
        licence = MOVEMENT
    return {"kind": kind, "sources": sorted(ids), "licence": licence, "changes": changes, "unit": unit}


def releases(root: Path) -> dict:
    """Mesh path -> the BodyParts3D release it came from."""
    out = {}
    shapes, bones = root / "data/atlas/shapes.json", root / "data/atlas/skeleton.json"
    if shapes.is_file():
        out |= {s["mesh"]: s["release"] for s in json.loads(shapes.read_text())}
    if bones.is_file():
        out |= {m: b["mesh"]["source"] for b in json.loads(bones.read_text()) for m in b["mesh"]["value"].values()}
    return out


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make(root: Path = ROOT) -> dict:
    old = root / MANIFEST
    before = {e["path"]: e for e in json.loads(old.read_text())["parts"]} if old.is_file() else {}
    of, current, entries = releases(root), version(root), []
    for path in parts(root):
        sha = digest(root / path)
        kept = before.get(path)
        entry = {"path": path, "version": kept["version"] if kept and kept["sha256"] == sha else current,
                 "bytes": (root / path).stat().st_size, "sha256": sha, **describe(root, path, of)}
        entries.append({k: entry[k] for k in FIELDS})
    return {"atlas_version": current, "parts": entries}


def text(manifest: dict) -> str:
    lines = ",\n".join(f"  {json.dumps(e)}" for e in manifest["parts"])
    return f'{{\n "atlas_version": {json.dumps(manifest["atlas_version"])},\n "parts": [\n{lines}\n ]\n}}\n'


def check(root: Path = ROOT) -> list[tuple[str, str, str]]:
    """(code, where, message) for every way the manifest and the files disagree."""
    path = root / MANIFEST
    again = "run `uv run python -m atlas manifest`"
    if not path.is_file():
        return [("NO_MANIFEST", MANIFEST, again)]
    listed = {e["path"]: e for e in json.loads(path.read_text())["parts"]}
    known, present, out = sources(root), set(parts(root)), []
    for name in sorted(present - set(listed)):
        out.append(("NOT_IN_MANIFEST", name, again))
    for name, entry in sorted(listed.items()):
        if name not in present:
            out.append(("MISSING_FILE", name, f"listed in the manifest but not there; {again}"))
            continue
        if not entry.get("sources"):
            out.append(("NO_SOURCE", name, "the manifest gives no source"))
        for source in entry.get("sources", []):
            if source not in known:
                out.append(("UNKNOWN_SOURCE", name, f"{source} is in no sources file"))
            elif not known[source].get("licence"):
                out.append(("NO_LICENCE", name, f"source {source} has no licence"))
        if not entry.get("licence"):
            out.append(("NO_LICENCE", name, "the manifest gives no licence"))
        if entry.get("sha256") != digest(root / name):
            out.append(("STALE_CHECKSUM", name, again))
    return out


# ---- the release folder

COPIES = {  # in the release: in the repository
    "data/attachments.json": "data/atlas/attachments.json", "data/bones.json": "data/atlas/skeleton.json",
    "data/shapes.json": "data/atlas/shapes.json", "data/shape-matches.json": "data/atlas/shape-matches.json",
    "data/rig.json": "data/atlas/rig.json", "data/muscle-list.csv": "data/canonical/muscles.csv",
    "data/movements.csv": "data/rig/movements.csv", "LICENCE-BodyParts3D.md": "data/atlas/LICENCE-BodyParts3D.md",
    "README.md": "docs/release/README.md", "examples/load_muscle.py": "docs/release/load_muscle.py",
    "CHANGELOG.md": "CHANGELOG.md", "VERSION": "VERSION", "SKELETON.md": "docs/SKELETON.md",
    "ATTACHMENTS.md": "docs/ATTACHMENTS.md", "EXPORT.md": "docs/EXPORT.md",
}


def credits(known: dict, used: set) -> str:
    bp3d = known["bp3d_3_0"]
    lines = ["# Credits", "", "Paste this where you show the model or data made from it:", "",
             f"> {bp3d['attribution']} ({bp3d['licence']}, {bp3d['licence_url']}). Changed: reframed, simplified and "
             "compressed. Muscle records, attachment areas and skeleton: anatomic-tom by Joe Muller "
             "(CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); the attachment areas are computed, not "
             "measurements. Example movements: anatomic-tom by Joe Muller (CC BY 4.0).",
             "", "## Sources", ""]
    for key in sorted(used):
        s = known[key]
        link = f" <{s['url']}>" if s.get("url") else ""
        lines.append(f"- `{key}`: {s['title']}. {s['licence']}.{link}")
    return "\n".join(lines) + "\n"


def write(out: Path, root: Path = ROOT) -> Path:
    if problems := check(root):
        raise SystemExit("the manifest is not up to date:\n" + "\n".join(" ".join(p) for p in problems[:20]))
    current = version(root)
    folder = out / f"atlas-{current}"
    if folder.exists():
        if any(folder.iterdir()) and not (folder / "manifest.json").is_file():
            raise SystemExit(f"{folder} is not empty and was not written by a release")
        shutil.rmtree(folder)
    for target, source in COPIES.items():
        (folder / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / source, folder / target)
    shutil.copyfile(root / "LICENSE-DATA", folder / "LICENSE-DATA")
    known = sources(root)
    listed = json.loads((root / MANIFEST).read_text())["parts"]
    left_out = {e["path"] for e in listed if e["path"].startswith(OPTIONAL) and unsettled(e, known)}
    for part in ("data/skeleton", "vocab", "schema"):
        shutil.copytree(root / part, folder / (part if part != "vocab" else "data/vocab"),
                        ignore=lambda where, names, root=root: [
                            n for n in names
                            if n == "__pycache__" or (Path(where) / n).relative_to(root).as_posix() in left_out])
    shutil.copytree(root / "data/examples/movements", folder / "examples/movements")
    if (root / "third_party").is_dir():     # the repository's own credits and third-party notices, links and all
        for name in ("CREDITS.md", "LICENSE", "LICENSES.md", "LICENSE-DATA", "docs/SOURCES.md"):
            (folder / "credits" / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, folder / "credits" / name)
        shutil.copytree(root / "third_party", folder / "credits" / "third_party")
    records = sorted((json.loads(p.read_text()) for p in (root / "data/atlas/muscles").rglob("*.json")),
                     key=lambda r: r["id"])
    (folder / "data/muscles.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in records) + "\n]\n")
    used = {s for e in listed if not unsettled(e, known) for s in e["sources"]}
    (folder / "data/sources.json").write_text(json.dumps({k: known[k] for k in sorted(used)}, indent=1) + "\n")
    (folder / "CREDITS.md").write_text(credits(known, used))
    subprocess.run(["node", str(ROOT / "tools" / "plain_glb.mjs"), str(root / "data/atlas/meshes"),
                    str(folder / "meshes")], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)

    by_path = {e["path"]: e for e in listed}
    renamed = {target: source for target, source in COPIES.items()}
    entries = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        name = path.relative_to(folder).as_posix()
        origin = renamed.get(name, name)
        if name.startswith("meshes/"):
            origin = f"data/atlas/{name}"
        elif name.startswith("examples/movements/"):
            origin = f"data/{name}"
        elif name.startswith("data/vocab/"):
            origin = name.removeprefix("data/")
        entry = by_path.get(origin)
        if entry is None:       # written here: the joined records, merged sources, credits and documents
            joined = name == "data/muscles.json"
            ids = sorted({s for e in listed if e["kind"] == "record" for s in e["sources"]}) if joined \
                else ["atlas_own", "bp3d_3_0"] if name == "CREDITS.md" else ["atlas_own"]
            entry = {"kind": "record" if joined else "document", "version": current, "sources": ids,
                     "licence": OURS, "unit": "none", "changes": "Written for this release."}
        if name.startswith("credits/third_party/"):
            entry["licence"] = "A third party's notice, under its own terms."
        entry = entry | {"path": name, "bytes": path.stat().st_size, "sha256": digest(path)}
        if name.startswith("meshes/"):
            entry["changes"] += " For the release: decompressed to plain float positions and 32-bit indices."
        entries.append({k: entry[k] for k in FIELDS})
    if refused := [e["path"] for e in entries if unsettled(e, known)]:
        shutil.rmtree(folder)
        raise SystemExit("not released, their reuse terms are not settled:\n" + "\n".join(refused[:20]))
    (folder / "manifest.json").write_text(text({"atlas_version": current, "parts": entries}))
    return folder


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="atlas", description=__doc__)
    parser.add_argument("command", choices=["manifest", "release"])
    parser.add_argument("--out", type=Path, default=ROOT / "release")
    args = parser.parse_args(argv)
    if args.command == "manifest":
        manifest = make()
        (ROOT / MANIFEST).write_text(text(manifest))
        print(f"{len(manifest['parts'])} parts, version {manifest['atlas_version']}")
        return 0
    folder = write(args.out)
    files = [p for p in folder.rglob("*") if p.is_file()]
    print(f"{folder}: {len(files)} files, {sum(p.stat().st_size for p in files) / 1e6:.1f} MB, "
          f"manifest sha256 {digest(folder / 'manifest.json')}")
    return 0
