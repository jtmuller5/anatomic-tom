"""Print every saved passage about one muscle, with where it is.

    uv run python tools/extract.py supraspinatus_muscle
    uv run python tools/extract.py deltoid_muscle --also Deltoideus --source gray

Write records from this output, never from memory. It holds other people's
text (Wikipedia is share-alike), so do not save it anywhere git can see.
"""

import argparse
import csv
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import modern  # noqa: E402
from atlas import sources_text as st  # noqa: E402
from atlas.paths import CANONICAL, RECORDS  # noqa: E402


def canonical() -> dict[str, dict]:
    with CANONICAL.open(newline="", encoding="utf-8") as handle:
        return {r["id"]: r for r in csv.DictReader(handle)}


def plain_names(row: dict) -> list[str]:
    """The muscle's names with 'muscle' and 'Musculus' taken off."""
    out = [row["english_name"], row["latin_name"]] + row["english_synonyms"].split(";")
    out = [re.sub(r"^(Musculus|Musculi) | muscles?$", "", n.strip(" ()")) for n in out]
    return [n for n in dict.fromkeys(out) if n]


def names_for(muscle_id: str, row: dict, extra: list[str]) -> list[str]:
    names = plain_names(row) + extra
    old = st.gray_names().get(row["english_name"])
    if old:
        names.append(old)
    record = next(RECORDS.glob(f"*/{muscle_id}.toml"), None)
    if record:
        names += tomllib.loads(record.read_text(encoding="utf-8")).get("search", [])
    return list(dict.fromkeys(names))


def _spelled(name: str) -> str:
    """A name as a pattern. The OCR garbles the "ae" ligature: Ancona^us, SubanconaBUS."""
    out = re.escape(name).replace(r"\ ", r"\s+")
    out = re.sub("ae|æ", lambda _: r"(?:ae|æ|a[\^B]|e)", out)
    return re.sub("eus(?![a-z])", lambda _: r"(?:eus|a.{0,2}us|SBUS|seus)", out)


def pattern(names: list[str]) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z])(?:" + "|".join(_spelled(n) for n in names) + r")(?![a-z])", re.I)


SURFACE_PAGES = 1250


def gray_passages(blocks: list, match: re.Pattern, want_all: bool = False) -> list:
    """The muscle's description, and the nerve and action paragraphs that cover it."""
    wanted = set()
    for i, block in enumerate(blocks):
        if not block.text.startswith("The ") or not match.search(block.text[:90].split(" (Fig")[0][:60]):
            continue
        # The description and what follows it, up to the next muscle.
        wanted.add(i)
        j = i + 1
        # A page's running head ("THE ... MUSCLES OF ...") can fall inside a
        # sentence: go on past it while the description is unfinished.
        while j < len(blocks) and not (
                (blocks[j].text.startswith("The ") or st.SECTION.match(blocks[j].text))
                and blocks[j - 1].text.rstrip().endswith((".", ")"))):
            wanted.add(j)
            j += 1
        # A group's nerves and actions come after its last muscle, often without
        # naming each one: take the next of each before the next group starts.
        found = set()
        # Not from the surface-anatomy chapter, whose "Nerves" are about something else.
        limit = j if block.page >= SURFACE_PAGES else len(blocks)
        while j < limit and len(found) < 2 and not st.SECTION.match(blocks[j].text):
            head = re.match(st.GROUP_HEAD, blocks[j].text)
            if head and head[0][0] not in found:
                found.add(head[0][0])
                wanted.add(j)
            j += 1
    for i, block in enumerate(blocks):
        named = match.search(block.text)
        if named and (want_all or (block.page < SURFACE_PAGES and re.match(st.GROUP_HEAD, block.text))):
            wanted.add(i)
    return [blocks[i] for i in sorted(wanted)]


def show_gray(names: list[str], want_all: bool) -> None:
    path = st.gray_file()
    print(f"\n=== Gray's 1918  (evidence/{path.name})")
    for block in gray_passages(st.gray_blocks(path), pattern(names), want_all):
        print(f"\n[gray:{block.page}:{block.first}] p. {block.page}, lines {block.first}-{block.last}\n{block.text}")


def show_openstax(names: list[str]) -> None:
    match = pattern(names)
    print(f"\n=== OpenStax A&P, commit {st.OPENSTAX_COMMIT[:10]}  (evidence/*openstax_pre_m*.cnxml)")
    for row in st.openstax_rows():
        if match.search(" | ".join(row.cells.values())):
            cells = " | ".join(f"{k}: {v}" for k, v in row.cells.items() if v)
            print(f"\n[openstax:{row.module}:{row.table}] row {row.row}\n{cells}")
    for item in st.openstax_texts():
        sentences = re.split(r"(?<=\.)\s+", item.text)
        hits = [i for i, s in enumerate(sentences) if match.search(s)]
        if hits:
            keep = sorted({j for i in hits for j in (i, i + 1, i + 2) if j < len(sentences)})
            print(f"\n[openstax:{item.module}:{item.where.split()[0]}] {item.where}\n" + " ".join(sentences[j] for j in keep))


def show_wikipedia(muscle_id: str, row: dict, names: list[str]) -> None:
    pages, alias, skipped = st.wikipedia()
    title = st.coverage().get(muscle_id, {}).get("wikipedia_page") or ""
    print("\n=== Wikipedia (share-alike: take bare facts only, never a sentence)")
    for name in [title, row["english_name"], *names]:
        page = name and st.resolve(name, pages, alias)
        if page:
            break
    else:
        parent = row["parent"]
        print("no saved page" + (f"; try the parent, {parent}" if parent else ""))
        return
    print(f"[wiki:{page.title}@{page.revision}#SECTION] revision of {page.timestamp}, evidence/{page.file}\n"
          "  (SECTION is 'infobox' or the heading you read, e.g. Function)")
    for key, value in st.infobox(page).items():
        if key in ("origin", "insertion", "action", "nerve", "antagonist"):
            print(f"  infobox {key}: {value}")
    text = st.plain_wiki(page.text)
    for section in re.split(r"\n(?==)", text):
        head = section.split("\n", 1)[0]
        if not head.startswith("=") or re.search(r"origin|insert|attach|action|function|structure|nerve|innerv|head|part", head, re.I):
            body = re.sub(r"\{\{.*?\}\}", "", section, flags=re.S) if not head.startswith("=") else section
            print("\n" + body.strip()[:2500])
    if skipped:
        print(f"\n(skipped {len(skipped)} saved files that are not API replies)")


def show_modern(muscle_id: str, row: dict) -> None:
    record = next(RECORDS.glob(f"*/{muscle_id}.toml"), None)
    refs = tomllib.loads(record.read_text(encoding="utf-8")).get("refs", []) if record else []
    if not refs and row["parent"]:
        parent = next(RECORDS.glob(f"*/{row['parent']}.toml"), None)
        refs = tomllib.loads(parent.read_text(encoding="utf-8")).get("refs", []) if parent else []
    print("\n=== Modern university pages (bare facts only)")
    if not refs:
        print("none listed: add refs to the record, fetch them with tools/fetch_ref.py, run this again")
    for ref in refs:
        path = modern.saved(ref)
        if not path:
            print(f"{ref}: not saved yet; uv run python tools/fetch_ref.py {ref}")
            continue
        for field, value in modern.fields(path).items():
            print(f"[{ref}#{field}] {value}")
    cited = record.read_text(encoding="utf-8") if record else ""
    for name in modern.STUDIES:
        for part in ("abstract", "text"):
            if f"study:{name}#{part}" in cited:
                print(f"[study:{name}#{part}] {modern.study(f'study:{name}#{part}')}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("muscle", help="id in data/canonical/muscles.csv")
    parser.add_argument("--also", action="append", default=[], help="another name to search for")
    parser.add_argument("--source", choices=["gray", "openstax", "modern", "wiki"], action="append")
    parser.add_argument("--all-mentions", action="store_true", help="every Gray paragraph naming the muscle")
    args = parser.parse_args()
    rows = canonical()
    if args.muscle not in rows:
        raise SystemExit(f"{args.muscle} is not in {CANONICAL}")
    row = rows[args.muscle]
    names = names_for(args.muscle, row, args.also)
    wanted = args.source or ["gray", "openstax", "modern", "wiki"]
    print(f"{args.muscle}  region {row['region']}  {row['ta2_id']}  parent {row['parent'] or '-'}\nsearching for: {', '.join(names)}")
    if "gray" in wanted:
        show_gray(names, args.all_mentions)
    if "openstax" in wanted:
        show_openstax(names)
    if "modern" in wanted:
        show_modern(args.muscle, row)
    if "wiki" in wanted:
        show_wikipedia(args.muscle, row, names)


if __name__ == "__main__":
    main()
