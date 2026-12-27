"""Look up a muscle: where it attaches, what it does, and where it was read. No packages needed.

    python3 examples/muscle.py [muscle_id]
"""

import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "atlas"


def main() -> int:
    wanted = sys.argv[1] if len(sys.argv) > 1 else "brachialis_muscle"
    found = list((DATA / "muscles").glob(f"*/{wanted}.json"))
    if not found:
        print(f"no muscle called {wanted}; the ids are the file names under {DATA / 'muscles'}")
        return 1
    record = json.loads(found[0].read_text())
    print(f"{record['name']['value']} ({record['latin_name']['value']})")
    for end in ("origins", "insertions"):
        for site in record[end]:
            print(f"  {end[:-1]}: {site['bone']['value']}, {site['landmark']['value']}  [{site['bone']['source']}]")
    for action in record["actions"]:
        print(f"  action: {action['joint']['value']} {action['movement']['value']}")
    patches = json.loads((DATA / "attachments.json").read_text())["patches"]
    for p in (p for p in patches if p["muscle"] == wanted):
        print(f"  computed {p['role']} area, {p['side']} {p['bone']}: centre {p['point']} m, {p['area_mm2']} mm2, "
              f"confidence {p['confidence']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
