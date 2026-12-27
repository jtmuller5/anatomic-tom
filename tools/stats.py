"""Count what the records hold, what is empty and what rests on Wikipedia.

    uv run python tools/stats.py             # every region
    uv run python tools/stats.py arm         # also name the fields in these
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import records  # noqa: E402
from atlas.paths import ATLAS  # noqa: E402
from atlas.validate import _sourced_values  # noqa: E402


def count(record: dict) -> Counter:
    out = Counter()
    for key in ("origins", "insertions", "actions"):
        out[f"empty {key}"] += not record[key]
    attachments = record["origins"] + record["insertions"]
    out["attachments"] = len(attachments)
    out["actions"] = len(record["actions"])
    out["empty landmark"] = sum(a["landmark"]["value"] is None for a in attachments)
    out["role unspecified"] = sum(a["role"]["value"] == "unspecified" for a in record["actions"])
    out["empty nerve"] = "nerve" not in record
    out["empty training_areas"] = not record["training_areas"]["value"]
    out["empty latin_name"] = record["latin_name"]["value"] is None
    for name, prefix in (("wikipedia", "wikipedia_"), ("Washington", "uw_"), ("Loyola", "loyola_")):
        out[f"{name} fields"] = sum(v["source"].startswith(prefix) for v in _sourced_values(record))
    return out


def main(detail: list[str]) -> None:
    rows = records.canonical_rows()
    done: dict[str, list[dict]] = {}
    for path in sorted((ATLAS / "muscles").rglob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        done.setdefault(rows[record["id"]]["region"], []).append(record)

    print(f"{'region':10} {'listed':>6} {'done':>5} {'left':>5}   left as muscles+parts")
    for region in dict.fromkeys(r["region"] for r in rows.values()):
        listed = [r for r in rows.values() if r["region"] == region]
        have = {r["id"] for r in done.get(region, [])}
        left = [r for r in listed if r["id"] not in have]
        parts = sum(r["kind"] == "part" for r in left)
        print(f"{region:10} {len(listed):6} {len(have):5} {len(left):5}   {len(left) - parts}+{parts}")
    total = sum((count(r) for region in done.values() for r in region), Counter())
    records_done = [r for region in done.values() for r in region]
    parts = sum(rows[r["id"]]["kind"] == "part" for r in records_done)
    print(f"\ndone: {len(records_done)} records ({len(records_done) - parts} muscles, {parts} heads and parts)")
    for name, value in total.items():
        print(f"  {name}: {value}")
    for region in detail:
        print(f"\n{region}:")
        for record in done.get(region, []):
            tally = count(record)
            empty = [k.removeprefix("empty ") for k, v in tally.items() if k.startswith("empty") and v]
            wiki = tally["wikipedia fields"]
            print(f"  {record['id']}: empty {', '.join(empty) or '-'}; wikipedia fields {wiki}")


if __name__ == "__main__":
    main(sys.argv[1:])
