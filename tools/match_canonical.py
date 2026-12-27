"""Match the muscle shapes to the canonical list, without guessing.

    uv run python tools/match_canonical.py data/canonical/muscles.csv

A shape is matched only when a row's fma_id is the shape's, or its id, English
name or a listed synonym is exactly the shape's name with the side taken out
(spaces and hyphens aside). Anything that merely looks alike is listed for a
person to review and is left unmatched.

What a person then decided is in data/atlas/shape-decisions.json, one reason per
row, and is applied on top: a row either takes the named shapes or stays
unlinked. Only rows nobody has decided stay under "review".
"""

import argparse
import csv
import difflib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = 4
SIMILAR = 0.3
SPELLING = 0.85  # near-identical spelling is worth a look even with no word in common
# Words too common in muscle names to suggest anything by themselves.
GENERIC = set("of set part head belly muscles superior inferior upper lower anterior posterior "
              "medial lateral superficial deep hand foot major minor longus brevis".split())


def plain(name: str) -> str:
    """Lower case, without side words, the word 'muscle' or punctuation."""
    words = re.sub(r"[^a-z0-9]+", " ", name.lower()).split()
    return " ".join(w for w in words if w not in ("left", "right", "muscle"))


def likeness(a: str, b: str) -> float:
    """How strongly to suggest that two names mean the same. Never used to match."""
    def words(name: str) -> set[str]:
        plurals = {"interossei": "interosseous", "rotatores": "rotator"}
        return {plurals.get(w, w.removesuffix("s") if w.endswith("ls") else w)
                for w in name.split()} - {"of", "set", "muscles"}

    left, right = words(a), words(b)
    spelling = difflib.SequenceMatcher(None, a, b).ratio()
    if not (left & right) - GENERIC:
        return spelling if spelling >= SPELLING else 0.0
    return len(left & right) / len(left | right)


def match(rows: list[dict], shapes: list[dict]) -> dict:
    by_name: dict[str, list[str]] = {}
    for shape in shapes:
        by_name.setdefault(plain(shape["name"]), []).append(shape["file"])
    squashed = {name.replace(" ", ""): name for name in by_name}
    by_fma = {shape["fma"]: plain(shape["name"]) for shape in shapes if shape.get("fma")}
    matched, used = {}, set()
    for row in rows:
        keys = [("fma_id", by_fma.get(fma, "")) for fma in (row.get("fma_id") or "").split()]
        keys += [("id", plain(row["id"].replace("_", " "))),
                ("english_name", plain(row.get("english_name") or ""))]
        keys += [("synonym", plain(s)) for s in (row.get("english_synonyms") or "").split(";")]
        for how, key in keys:
            name = squashed.get(key.replace(" ", "")) if key else None
            if name:
                matched[row["id"]] = {"by": how, "source_name": name, "files": sorted(by_name[name])}
                used.add(name)
                break
    children: dict[str, list[str]] = {}
    for row in rows:
        if row.get("parent"):
            children.setdefault(row["parent"], []).append(row["id"])
    review, without, through_parts = [], [], []
    for row in rows:
        if row["id"] in matched:
            continue
        if any(child in matched for child in children.get(row["id"], [])):
            through_parts.append(row["id"])
            continue
        key = plain(row.get("english_name") or row["id"].replace("_", " "))
        scored = sorted(((likeness(key, name), name) for name in by_name if name not in used),
                        reverse=True)
        close = [{"source_name": n, "likeness": round(s, 2), "files": sorted(by_name[n])}
                 for s, n in scored[:CANDIDATES] if s >= SIMILAR]
        if close:
            review.append({"id": row["id"], "english_name": row.get("english_name", ""),
                           "candidates": close})
        else:
            without.append(row["id"])
    return {
        "matched": matched,
        "review": review,
        "covered_by_parts_only": through_parts,
        "no_shape": without,
        "shapes_not_matched": sorted(set(by_name) - used),
    }


def decide(result: dict, decisions: dict, shapes: list[dict]) -> dict:
    """Apply the hand decisions. A decision naming a shape that does not exist is an error."""
    files: dict[str, list[str]] = {}
    for shape in shapes:
        files.setdefault(plain(shape["name"]), []).append(shape["file"])
    result["left_unlinked"], taken = {}, set()
    listed = {*result["matched"], *result["covered_by_parts_only"], *result["no_shape"],
              *(r["id"] for r in result["review"])}
    for muscle_id, decision in decisions["rows"].items():
        if muscle_id not in listed:
            raise SystemExit(f"decision for {muscle_id}, which is not in the list")
        names = [plain(n) for n in decision["shapes"]]
        if missing := [n for n in names if n not in files]:
            raise SystemExit(f"decision for {muscle_id} names shapes that do not exist: {missing}")
        for key in ("review", "covered_by_parts_only", "no_shape"):
            result[key] = [x for x in result[key]
                           if (x["id"] if key == "review" else x) != muscle_id]
        result["matched"].pop(muscle_id, None)
        if not names:
            result["left_unlinked"][muscle_id] = decision["reason"]
            continue
        result["matched"][muscle_id] = {
            "by": "decision", "reason": decision["reason"],
            "files": sorted(f for n in names for f in files[n]),
            **({"covers_more": decision["covers_more"]} if "covers_more" in decision else {})}
        taken |= set(names)
    result["shapes_not_matched"] = [n for n in result["shapes_not_matched"] if n not in taken]
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("canonical", type=Path)
    parser.add_argument("--shapes", type=Path, default=ROOT / "data/atlas/shapes.json")
    parser.add_argument("--decisions", type=Path, default=ROOT / "data/atlas/shape-decisions.json")
    parser.add_argument("--out", type=Path, default=ROOT / "data/atlas/shape-matches.json")
    args = parser.parse_args(argv)
    with args.canonical.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "id" not in rows[0]:
        parser.error("the canonical list needs an id column and at least one row")
    shapes = json.loads(args.shapes.read_text())
    result = match(rows, shapes)
    if args.decisions.is_file():
        result = decide(result, json.loads(args.decisions.read_text()), shapes)
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(rows)} rows: {len(result['matched'])} matched, {len(result['review'])} to review, "
          f"{len(result['covered_by_parts_only'])} through parts only, "
          f"{len(result['no_shape'])} without a shape, "
          f"{len(result.get('left_unlinked', {}))} left unlinked by decision; "
          f"{len(result['shapes_not_matched'])} source names unused. Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
