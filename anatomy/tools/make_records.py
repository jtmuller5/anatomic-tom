"""Write data/atlas/ JSON from data/records/, after checking the records.

    uv run python tools/make_records.py shoulder arm   # your regions
    uv run python tools/make_records.py                # every region with records

With the saved sources (ATLAS_SOURCES) every reference, landmark, wording and
[[second]] block is checked too. Without them only the head rule is.
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import checks, records  # noqa: E402
from atlas.paths import ATLAS  # noqa: E402
from atlas.validate import load_vocab  # noqa: E402


def problems_in(region: str, found: dict) -> list[str]:
    rows = records.canonical_rows()
    out = checks.check_heads(rows, found)
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import extract
        from atlas.paths import sources_dir
        sources_dir()
    except SystemExit:
        print("saved sources not here: references, landmarks and wording are not checked")
        return out
    vocab = load_vocab()
    out += checks.check_refs(found) + checks.check_landmarks(found) + checks.check_bones(found, vocab)
    out += checks.check_wording(found, checks.shared_text())
    for muscle_id, record in found.items():
        row = rows[muscle_id]
        # The muscle's own names, not the looser search words: "Biceps" also finds the thigh.
        names = extract.pattern(extract.plain_names(row) + record.get("also_called", []))
        out += checks.check_second(muscle_id, record, names, vocab, row["kind"] == "part")
    return out


def main(regions: list[str]) -> int:
    failed = []
    for region in regions or records.regions_with_records():
        files = records.generate(region)
        for old in records.stale(region, files):
            old.unlink()
        for relative, text in files.items():
            target = ATLAS / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        print(f"{region}: {len(files) - 1} records")
        failed += problems_in(region, records.read_records(region))
    print("\n".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except records.RecordError as exc:
        raise SystemExit(str(exc))
