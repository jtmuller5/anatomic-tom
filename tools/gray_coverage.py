"""How many muscles get a Gray's nerve and action paragraph from extract.py.

    ATLAS_SOURCES=... uv run python tools/gray_coverage.py          # this tree
    ATLAS_SOURCES=... uv run python tools/gray_coverage.py <tree>   # an older one, to compare

"printed" counts any such paragraph, which for a group paragraph is no proof
that it speaks of this muscle. "named" counts paragraphs that use its name.
"""

import contextlib
import functools
import io
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import extract  # noqa: E402
from atlas import sources_text as st  # noqa: E402

SURFACE_PAGES = 1250  # from here on "Nerves" is about surface anatomy
KINDS = {"nerve": r"Nerves?\s*[.,]", "action": r"Actions?\s*[.,]"}


def main() -> None:
    st.gray_blocks = functools.cache(st.gray_blocks)  # read the book once
    rows = {i: r for i, r in extract.canonical().items() if r["kind"] != "part"}
    found = {(k, how): set() for k in KINDS for how in ("printed", "named")}
    for muscle_id, row in rows.items():
        match = extract.pattern(extract.names_for(muscle_id, row, []))
        # Read what extract.py prints, so that an older version counts the same way.
        with contextlib.redirect_stdout(io.StringIO()) as out:
            extract.show_gray(extract.names_for(muscle_id, row, []), False)
        for page, text in re.findall(r"^\[gray:(\d+):\d+\].*\n(.*)$", out.getvalue(), re.M):
            for kind, head in KINDS.items():
                if int(page) < SURFACE_PAGES and re.match(head, text):
                    found[kind, "printed"].add(muscle_id)
                    if match.search(text):
                        found[kind, "named"].add(muscle_id)
    for (kind, how), have in found.items():
        print(f"{kind} paragraph {how}: {len(have)} of {len(rows)}")
    for kind in KINDS:
        print(f"\nno {kind} paragraph printed:")
        for region in dict.fromkeys(r["region"] for r in rows.values()):
            if left := [i for i, r in rows.items() if r["region"] == region and i not in found[kind, "printed"]]:
                print(f"  {region} ({len(left)}): {', '.join(left)}")


if __name__ == "__main__":
    main()
