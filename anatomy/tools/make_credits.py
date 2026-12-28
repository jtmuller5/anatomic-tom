"""Write CREDITS.md and docs/SOURCES.md from the records' own source lists and the dependency files.

    uv run python tools/make_credits.py [--check]
"""

import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDIT = ("anatomic-tom by Joe Muller (CC BY 4.0). Contains BodyParts3D, © The Database Center for Life Science "
          "licensed under CC Attribution 4.0 International, changed.")
INCLUDED = {"mv_gait": "material included (axis values)", "mv_raj": "material included (angle values)",
            "free_exercise_db": "material included (exercise names and muscle roles)",
            "ta2_terms": "material included (term names and numbers)"}
LIBRARIES = {   # name: (maker, licence, where, what we changed, in the built viewer)
    "three": ("three.js authors", "MIT", "third_party/three-MIT.txt", "https://github.com/mrdoob/three.js", "yes"),
    "meshoptimizer": ("Arseny Kapoulkine", "MIT", "third_party/meshoptimizer-MIT.txt", "https://github.com/zeux/meshoptimizer", "yes, the decoder"),
    "@gltf-transform/core": ("Don McCurdy", "MIT", None, "https://github.com/donmccurdy/glTF-Transform", "no"),
    "@gltf-transform/extensions": ("Don McCurdy", "MIT", None, "https://github.com/donmccurdy/glTF-Transform", "no"),
    "@gltf-transform/functions": ("Don McCurdy", "MIT", None, "https://github.com/donmccurdy/glTF-Transform", "no"),
    "@playwright/test": ("Microsoft Corporation", "Apache-2.0", None, "https://github.com/microsoft/playwright", "no"),
    "@types/node": ("DefinitelyTyped contributors", "MIT", None, "https://github.com/DefinitelyTyped/DefinitelyTyped", "no"),
    "@types/three": ("DefinitelyTyped contributors", "MIT", None, "https://github.com/DefinitelyTyped/DefinitelyTyped", "no"),
    "gltf-validator": ("The Khronos Group", "Apache-2.0", None, "https://github.com/KhronosGroup/glTF-Validator", "no"),
    "typescript": ("Microsoft", "Apache-2.0", None, "https://github.com/microsoft/TypeScript", "no"),
    "vite": ("Evan You and Vite contributors", "MIT", None, "https://github.com/vitejs/vite", "no"),
    "jsonschema": ("Julian Berman", "MIT", None, "https://github.com/python-jsonschema/jsonschema", "no"),
    "pytest": ("Holger Krekel and others", "MIT", None, "https://github.com/pytest-dev/pytest", "no"),
    "trimesh": ("Michael Dawson-Haggerty", "MIT", None, "https://github.com/mikedh/trimesh", "no"),
    "numpy": ("NumPy Developers", "BSD-3-Clause and others for bundled parts", None, "https://github.com/numpy/numpy", "no"),
    "fast-simplification": ("PyVista developers", "MIT", None, "https://github.com/pyvista/fast-simplification", "no"),
    "scipy": ("SciPy Developers", "BSD-3-Clause", None, "https://github.com/scipy/scipy", "no"),
    "rtree": ("Sean Gillies and contributors", "MIT", None, "https://github.com/Toblerity/rtree", "no"),
}


def sources() -> dict:
    out = {}
    for pattern in ("data/atlas/sources.json", "data/atlas/sources/*.json", "data/rig/sources.json"):
        for path in sorted(ROOT.glob(pattern)):
            out.update(json.loads(path.read_text()))
    return out


def dependencies() -> list[str]:
    package = json.loads((ROOT / "package.json").read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    python = project["project"]["dependencies"] + [d for g in project.get("dependency-groups", {}).values() for d in g]
    return sorted(set(package.get("dependencies", {})) | set(package.get("devDependencies", {}))
                  | {d.split("=")[0].split("<")[0].split(">")[0].strip() for d in python}) + ["meshoptimizer"]


def used_as(key: str, entry: dict) -> str:
    if key.startswith("bp3d"):
        return "material included (shapes)"
    if key.startswith("ta2"):
        return INCLUDED["ta2_terms"]
    if key in INCLUDED:
        return INCLUDED[key]
    licence = entry.get("licence", "")
    if licence.startswith("Our own") or "Our own" in entry.get("note", "")[:12] or key.startswith(("own_", "atlas_", "attachments_", "area_mapping", "anatomic_tom", "shape_")):
        return "our own"
    return "facts looked up"


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def source_list() -> str:
    lines = ["# Every source the data cites", "",
             "Made by `tools/make_credits.py` from the source files. The id is the one the data uses.",
             "\"Facts looked up\" means that we read a value or a statement there and wrote it down in our own words.", "",
             "| id | source | licence or terms | used as |", "|---|---|---|---|"]
    for key, entry in sorted(sources().items()):
        title = cell(entry.get("attribution") or entry["title"])
        if entry.get("attribution") and entry["title"] not in entry["attribution"]:
            title = f"{cell(entry['title'])}. {title}"
        link = f" <{entry['url']}>" if entry.get("url") else ""
        lines.append(f"| `{key}` | {title}{link} | {cell(entry.get('licence', ''))} | {used_as(key, entry)} |")
    return "\n".join(lines) + "\n"


def credits() -> str:
    head = (ROOT / "tools" / "credits-head.md").read_text().replace("{{credit}}", CREDIT).replace("](../", "](")
    lines = ["## Libraries", "",
             "| name | by | licence | in the built viewer | source |", "|---|---|---|---|---|"]
    for name in sorted(set(dependencies())):
        maker, licence, text, url, shipped = LIBRARIES[name]
        shown = f"[{licence}]({text})" if text else licence
        lines.append(f"| {name} | {maker} | {shown} | {shipped} | <{url}> |")
    lines += ["", "We did not change any of these libraries. The viewer uses the system's fonts and no icon set.", ""]
    return head + "\n" + "\n".join(lines)


def files() -> dict:
    return {ROOT / "CREDITS.md": credits(), ROOT / "docs" / "SOURCES.md": source_list()}


if __name__ == "__main__":
    stale = [str(p.relative_to(ROOT)) for p, text in files().items() if not p.is_file() or p.read_text() != text]
    if "--check" in sys.argv:
        print("\n".join(f"stale: {p}" for p in stale) or "credits are up to date")
        raise SystemExit(1 if stale else 0)
    for path, text in files().items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
    print("wrote CREDITS.md and docs/SOURCES.md")
