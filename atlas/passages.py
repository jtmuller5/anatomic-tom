"""The text behind a source reference, or None when the cited place is not saved.

A wrong page, line, element, revision or section all give None.
"""

import functools
import re

from . import modern
from . import sources_text as st
from .records import REFS


@functools.cache
def gray() -> dict[tuple[int, int], str]:
    return {(b.page, b.first): b.text for b in st.gray_blocks()}


@functools.cache
def openstax() -> dict[tuple[str, str], str]:
    out = {(t.module, t.where.split()[0]): t.text for t in st.openstax_texts()}
    for row in st.openstax_rows():
        key = (row.module, row.table)
        out[key] = f'{out.get(key, "")} {" | ".join(row.cells.values())}.'.strip()
    return out


@functools.cache
def wikipedia() -> dict:
    return st.wikipedia()[0]


def sections(page) -> dict[str, str]:
    """A page's infobox and its sections by heading, as plain text."""
    out = {"infobox": " ; ".join(st.infobox(page).values())}
    text = st.plain_wiki(page.text)
    out["lead"] = text.split("\n==", 1)[0]
    for match in re.finditer(r"^(=+)\s*(.*?)\s*\1\s*$", text, re.M):
        level = len(match[1])
        rest = text[match.end():]
        end = re.search(rf"^={{2,{level}}}[^=]", rest, re.M)
        out[match[2]] = rest[:end.start()] if end else rest
    return out


def passage(ref: str) -> str | None:
    kind = ref.split(":")[0]
    if kind in modern.SITES:
        site, page, field = modern.split(ref)
        path = modern.saved(ref)
        return modern.fields(path).get(field) if path else None
    if kind == "study":
        return modern.study(ref)
    match = REFS[kind].match(ref) if kind in REFS else None
    if not match:
        return None
    if kind == "gray":
        return gray().get((int(match[1]), int(match[2])))
    if kind == "openstax":
        return openstax().get((match[1], match[2]))
    page = wikipedia().get(match[1])
    if not page or page.revision != int(match[2]):
        return None
    return sections(page).get(match[3])
