"""Fail when the figures in docs/ATTACHMENTS.md differ from the data they describe.

    uv run python scripts/check_attachments_doc.py            # check
    uv run python scripts/check_attachments_doc.py --write    # rewrite them

Everything between <!--gen:name--> and <!--/gen--> is written by this script.
"""

import collections
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "ATTACHMENTS.md"
BLOCK = re.compile(r"(<!--gen:(\w+)-->\n)(.*?)(<!--/gen-->)", re.S)
LEVELS = ("high", "medium", "low")
REGIONS = ("shoulder", "arm", "forearm", "hand", "thigh", "hip", "leg", "foot", "head", "neck", "back",
           "thorax", "abdomen", "pelvis")
# Words in a `none` reason, and how the report puts it. The first that matches wins.
REASONS = (
    ("no bone patch", "attach to soft tissue"),
    ("no shape for this muscle", "have no muscle shape on that side"),
    ("no shape for it", "name a bone with no shape"),
    ("the ones the record", "name ribs or vertebrae with no shape"),
    ("told apart", "are where origin and insertion fall on the same spot"),
    ("does not say which", "are where the record does not say which bone is the origin"),
    ("Marked on the", "are the other side of a one-sided mark"),
    ("Achilles", "are the heel, which the shapes have no Achilles tendon to reach"),
    ("stops", "are where the shape stops short of the bone"),
    ("not at that end", "are where the shape meets the bone only at the wrong end or part"),
)


def read(path: str) -> str:
    return (ROOT / path).read_text()


def counts(data: dict) -> str:
    patches = data["patches"]
    records = [json.loads(p.read_text()) for p in (ROOT / "data/atlas/muscles").rglob("*.json")]
    named = sum(bool(r["origins"] or r["insertions"]) for r in records)
    levels = collections.Counter(p["confidence"] for p in patches)
    return (f"{len(records)} records; {named} name a bone or other structure, and "
            f"{len({p['muscle'] for p in patches})} of those have at least one patch. {len(patches):,} patches: "
            f"**{levels['high']:,} high, {levels['medium']:,} medium, {levels['low']:,} low**. "
            f"{len(data['none']):,} attachments (counted per side) got none.\n")


def regions(data: dict) -> str:
    rows = ["| Region | Muscles with a patch | High | Medium | Low | None |", "|---|---|---|---|---|---|"]
    found = {p["region"] for p in data["patches"]} | {n["region"] for n in data["none"]}
    for region in sorted(found, key=lambda r: REGIONS.index(r) if r in REGIONS else len(REGIONS)):
        mine = [p for p in data["patches"] if p["region"] == region]
        levels = collections.Counter(p["confidence"] for p in mine)
        rows.append(f"| {region} | {len({p['muscle'] for p in mine})} | "
                    + " | ".join(str(levels[level]) for level in LEVELS)
                    + f" | {sum(n['region'] == region for n in data['none'])} |")
    return "\n".join(rows) + "\n"


def reasons(data: dict) -> str:
    total: collections.Counter = collections.Counter()
    for row in data["none"]:
        total[next((said for word, said in REASONS if word in row["reason"]), "have another reason")] += 1
    return "Why there is no patch: " + "; ".join(f"{total[said]} {said}" for _, said in REASONS if total[said]) \
        + (f"; {total['have another reason']} have another reason" if total["have another reason"] else "") + ".\n"


def sides(data: dict) -> str:
    where = collections.defaultdict(set)
    far = set()
    for p in data["patches"]:
        if p["side"] == "mid":
            continue
        where[p["muscle"], p["role"], p["bone"]].add(p["side"])
        if p["side"] == "left" and (p.get("mirror_mm") or 0) > 20:
            far.add((p["muscle"], p["role"], p["bone"]))
    one = [key for key, found in where.items() if len(found) == 1]
    return (f"{len(one)} marks in {len({k[0] for k in one})} muscles are on one side only, each with a reason "
            f"in `none`. {len(far)} left and right patch points are more than 20 mm apart once mirrored.\n")


def models(data: dict) -> str:
    text = read("data/crosscheck/attachments-models.md")
    head = re.search(
        r"(\d+) muscle ends compared.*?median (\d+) mm, three quarters within (\d+) mm, nine in ten within "
        r"(\d+) mm; (\d+ of \d+) within 15 mm, (\d+) over 30 mm\. All line ends: median (\d+) mm, three quarters "
        r"within (\d+) mm, nine in ten within (\d+) mm; (\d+ of \d+) within 15 mm, (\d+) over 30 mm\. "
        r"Left out: (\d+) no bone mesh, (\d+) no patch of ours, (\d+) off bone", text, re.S)
    ends, *worst = head.groups()[:6]
    every = head.groups()[6:11]
    unfit, unmarked, floating = head.groups()[11:]
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]
    rows = [r for r in rows if len(r) == 10 and r[0] != "muscle" and not r[0].startswith("-")]
    by_level = {level: [int(x) for r in rows if r[9] == level for x in r[4:6] if x.isdigit()] for level in LEVELS}
    out = [f"**{ends} muscle ends on {len({r[0] for r in rows})} muscles.**", "",
           "| | Median mm | Three quarters within | Nine in ten within | Within 15 mm | Over 30 mm |",
           "|---|---|---|---|---|---|",
           "| worst line of each end | " + " | ".join(worst) + " |",
           "| every line end | " + " | ".join(every) + " |", "",
           "| Our confidence | Ends | Median mm, worst line | 90th centile mm |", "|---|---|---|---|"]
    for level, found in by_level.items():
        ninth = statistics.quantiles(found, n=10, method="inclusive")[-1]
        out.append(f"| {level} | {len(found)} | {statistics.median(found):.0f} | {ninth:.0f} |")
    out += ["", "(Ends whose left and right or whose pieces differ in confidence are left out of this table.)", "",
            f"Not compared: {floating} line ends whose point floats over 40 mm from its own model bone, "
            f"{unmarked} where we have no patch, and {unfit} on a bone we did not fit."]
    return "\n".join(out) + "\n"


BLOCKS = {"counts": counts, "regions": regions, "reasons": reasons, "sides": sides, "models": models}


def rewrite(text: str, data: dict) -> str:
    return BLOCK.sub(lambda m: m[1] + BLOCKS[m[2]](data) + m[4], text)


def check(text: str | None = None, data: dict | None = None) -> list[str]:
    text = DOC.read_text() if text is None else text
    data = json.loads(read("data/atlas/attachments.json")) if data is None else data
    found = {m[2]: m[3] for m in BLOCK.finditer(text)}
    problems = [f"docs/ATTACHMENTS.md has no <!--gen:{name}--> block" for name in BLOCKS if name not in found]
    problems += [f"docs/ATTACHMENTS.md: the {name} figures differ from the data "
                 "(uv run python scripts/check_attachments_doc.py --write)"
                 for name, body in found.items() if body != BLOCKS[name](data)]
    return problems


if __name__ == "__main__":
    if "--write" in sys.argv:
        DOC.write_text(rewrite(DOC.read_text(), json.loads(read("data/atlas/attachments.json"))))
    for problem in check():
        print(problem)
    sys.exit(bool(check()))
