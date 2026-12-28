"""Read the saved source texts, keeping track of where each passage came from.

Gray's 1918: the OCR of one scan, with line numbers and printed page numbers.
OpenStax: the CC BY 4.0 commit, table rows and figure descriptions.
Wikipedia: the saved API replies, with page revision ids.
"""

import csv
import glob
import json
import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from .paths import sources_dir

GRAY_URL = "https://archive.org/details/anatomyofhumanbo1918gray"
OPENSTAX_COMMIT = "b0058a743bdd2cc08196abaaa7d5469970c0d80c"
CNX = "{http://cnx.rice.edu/cnxml}"
GRAY_LAST_PAGE = 1400
# The text of the book, between the contents pages and the index.
GRAY_BODY = ("INTRODUCTION.", "INDEX.")


def evidence(pattern: str) -> list[Path]:
    return [Path(p) for p in sorted(glob.glob(str(sources_dir() / "evidence" / pattern)))]


def squash(text: str) -> str:
    return " ".join(text.split())


# ---------- Gray's 1918

@dataclass
class Block:
    page: int
    first: int  # line numbers in the OCR file, from 1
    last: int
    text: str


def gray_file() -> Path:
    return evidence("*grays_google_djvu.txt")[0]


# A running head: a page number alone, or beside a title in capitals.
_HEAD = re.compile(r"^(?:(\d{2,4})(?:\s+[A-Z][A-Z ,.'—-]{3,})?|[A-Z][A-Z ,.'—-]{3,}\s(\d{2,4})|THE\b.*\s(\d{2,4})|.*FASCI.*\s(\d{3}))$")
# The OCR writes these headings many ways: "Nerves. —", "Nerves.— The",
# "Nerves. ^The", "Actions.—".
GROUP_HEAD = r"(?:Nerves?|Actions?)\s*[.,]\s*(?=[^a-z\s])"
_START = re.compile(
    r"^(?:The [A-Z]|" + GROUP_HEAD + r"|Variations?\s*[.,]\s*—|Applied Anatomy|"
    r"[IVX]+[a-z]?\.\s|THE [A-Z]|(?:[A-Z][a-z]+ )?(?:Deep )?Fascia\b.{0,60}—)"
)
# Where the next group of muscles begins: its nerves and actions are not ours.
SECTION = re.compile(r"(?:[IVX]+[a-z]?\.\s|THE [A-Z]|\([a-z]\) The )|.{0,20}THE MUSCLES AND")


def gray_blocks(path: Path | None = None) -> list[Block]:
    """Paragraphs of the whole book, split at the headings Gray uses.

    Muscles of the eye, ear, tongue, larynx and others are described outside the
    Myology chapter. A page number is believed when it follows on from the last
    one, or from the previous number seen (so one bad stretch cannot stick).
    """
    blocks: list[Block] = []
    page = seen = 0
    current: list[str] = []
    start = end = began = 0

    def flush():
        if current:
            text = " ".join(current).replace("¬ ", "").replace("¬", "")
            blocks.append(Block(began, start, end, text))
            current.clear()

    body = False
    for number, raw in enumerate((path or gray_file()).read_text(encoding="utf-8").split("\n"), 1):
        line = squash(raw)
        if not body:
            body = line == GRAY_BODY[0]
            continue
        if line == GRAY_BODY[1]:
            break
        if not line:
            continue
        head = _HEAD.match(line)
        if head:
            found = int(next(g for g in head.groups() if g))
            if found <= GRAY_LAST_PAGE:
                if page < found <= page + 6 or 0 < found - seen <= 2:
                    page = found
                seen = found
            continue
        if re.match(r"(?:THE )?[A-Z ,]{8,}$", line) and not re.match(r"[IVX]+\.", line):
            continue  # a running head without its number
        if not page:
            continue
        if _START.match(line):
            flush()
        if not current:
            start, began = number, page  # the page the passage starts on
        current.append(line)
        end = number
    flush()
    return blocks


# ---------- OpenStax

@dataclass
class OpenStaxRow:
    module: str
    table: str
    row: int
    cells: dict[str, str]


@dataclass
class OpenStaxText:
    module: str
    where: str
    text: str


def openstax_modules() -> list[tuple[str, ET.Element]]:
    out = []
    for path in evidence("*openstax_pre_m*.cnxml"):
        out.append((re.search(r"(m\d+)\.cnxml$", path.name)[1], ET.parse(path).getroot()))
    return out


def _text(element) -> str:
    return squash("".join(element.itertext()))


def openstax_rows() -> list[OpenStaxRow]:
    """Rows of every table that has a Prime mover column."""
    out = []
    for module, root in openstax_modules():
        for table in root.iter(f"{CNX}table"):
            rows = [[_text(e) for e in r.findall(f"{CNX}entry")] for r in table.iter(f"{CNX}row")]
            header = next((r for r in rows if "Prime mover" in r), None)
            if not header:
                continue
            for number, row in enumerate(rows[rows.index(header) + 1:], 1):
                # Rows under a row-spanning group cell are shorter than the header.
                cells = dict(zip(header[len(header) - len(row):], row)) if len(row) <= len(header) else {}
                out.append(OpenStaxRow(module, table.get("id"), number, cells))
    return out


def openstax_texts() -> list[OpenStaxText]:
    """Paragraphs and figure descriptions."""
    out = []
    for module, root in openstax_modules():
        for para in root.iter(f"{CNX}para"):
            out.append(OpenStaxText(module, para.get("id", "?"), _text(para)))
        for media in root.iter(f"{CNX}media"):
            out.append(OpenStaxText(module, f"{media.get('id', '?')} (figure description)", squash(media.get("alt", ""))))
    return out


# ---------- Wikipedia

@dataclass
class Page:
    title: str
    revision: int
    timestamp: str
    text: str
    file: str


def wikipedia() -> tuple[dict[str, Page], dict[str, str], list[str]]:
    """Pages by title, redirects, and the saved files that were not replies."""
    pages, alias, skipped = {}, {}, []
    for path in evidence("*wikipedia_*.json"):
        try:
            query = json.loads(path.read_text(encoding="utf-8"))["query"]
        except (ValueError, KeyError):
            skipped.append(path.name)
            continue
        for item in query.get("normalized", []) + query.get("redirects", []):
            alias[item["from"]] = item["to"]
        for page in query["pages"]:
            if "revisions" in page:
                rev = page["revisions"][0]
                pages[page["title"]] = Page(page["title"], rev["revid"], rev["timestamp"],
                                            rev["slots"]["main"]["content"], path.name)
    return pages, alias, skipped


def resolve(title: str, pages: dict, alias: dict) -> Page | None:
    for _ in range(4):
        title = alias.get(title, title)
    return pages.get(title)


def coverage() -> dict[str, dict]:
    with (sources_dir() / "coverage.csv").open(newline="", encoding="utf-8") as handle:
        return {r["atlas_id"]: r for r in csv.DictReader(handle) if r["atlas_id"]}


def gray_names() -> dict[str, str]:
    path = sources_dir() / "scripts" / "gray_names.csv"
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {r["canonical_english"]: r["gray_heading"] for r in csv.DictReader(handle)}


def plain_wiki(text: str) -> str:
    """Wikitext without references, comments, templates' clutter and link syntax."""
    text = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"\[\[(?:File|Image):[^\]]*(?:\[\[[^\]]*\]\][^\]]*)*\]\]", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)
    return re.sub(r"\{\{(?:cite|Cite)[^{}]*\}\}", "", text).replace("'''", "").replace("''", "")


def infobox(page: Page) -> dict[str, str]:
    text = plain_wiki(page.text)
    start = re.search(r"\{\{\s*infobox (?:muscle|anatomy)", text, re.I)
    if not start:
        return {}
    depth, i = 0, start.start()
    while i < len(text):
        pair = text[i:i + 2]
        if pair == "{{":
            depth, i = depth + 1, i + 2
        elif pair == "}}":
            depth, i = depth - 1, i + 2
            if not depth:
                break
        else:
            i += 1
    body = text[start.start() + 2:i - 2]
    out = {}
    for part in re.split(r"\n\s*\|", body)[1:]:
        key, _, value = part.partition("=")
        if value.strip():
            out[key.strip().lower()] = squash(value)
    return out
