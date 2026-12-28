"""Modern university reference pages, saved under research/modern-refs/.

References look like "uw:biceps-brachii#action" or "loyola:bb#nerve": the site,
the page, and which of the page's four fields.
"""

import html
import re
from pathlib import Path

from .paths import sources_dir

# In order of preference when two modern pages differ.
SITES = {
    "uw": {
        "title": "University of Washington, Muscle Atlas",
        "url": "https://rad.uw.edu/muscle-atlas/{page}",
    },
    "loyola": {
        "title": "Loyola University Chicago, LUMEN Master Muscle List",
        "url": "https://www.meddean.luc.edu/lumen/meded/grossanatomy/dissector/mml/{page}.htm",
    },
}
FIELDS = ("origin", "insertion", "action", "nerve")
_LABELS = {"origin": "origin", "insertion": "insertion", "action": "action",
           "innervation": "nerve", "nerve": "nerve", "arterial supply": "artery", "artery": "artery"}


# Peer-reviewed studies, each cited for one fact where no page or book settles it.
# The saved file is the article's XML from Europe PMC. "#abstract" is its
# abstract and "#text" the whole article, for a fact the abstract leaves out.
STUDIES = {
    "PMC4793016": ("Relationship between spinal range of motion and trunk muscle activity during "
                   "trunk rotation, Journal of Physical Therapy Science", "CC BY-NC-ND",
                   "Peer-reviewed muscle activity study"),
    "PMC6023174": ("Mortensen, Vasavada and Merryweather, The inclusion of hyoid muscles improve moment "
                   "generating capacity and dynamic simulations in musculoskeletal models of the head "
                   "and neck, PLOS ONE (2018)", "CC BY 4.0", "Peer-reviewed musculoskeletal model study"),
}


def study(ref: str) -> str | None:
    """The passage behind "study:PMC123#abstract" or "study:PMC123#text"."""
    match = re.fullmatch(r"study:(PMC\d+)#(abstract|text)", ref)
    if not match or match[1] not in STUDIES:
        return None
    found = sorted(folder().glob(f"*_study_{match[1]}.xml"))
    if not found:
        return None
    tag = "abstract" if match[2] == "abstract" else "article"
    body = re.search(rf"<{tag}[ >].*?</{tag}>", found[0].read_text(encoding="utf-8"), re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", body[0]).split()) if body else None


def folder() -> Path:
    return sources_dir().parent / "modern-refs"


def split(ref: str) -> tuple[str, str, str]:
    match = re.fullmatch(r"(\w+):([\w-]+)(?:#(\w+))?", ref)
    if not match or match[1] not in SITES:
        raise ValueError(f"not a modern reference: {ref!r}")
    return match[1], match[2], match[3] or ""


def url(ref: str) -> str:
    site, page, _ = split(ref)
    return SITES[site]["url"].format(page=page)


def saved(ref: str) -> Path | None:
    """The saved copy of the page behind a reference."""
    site, page, _ = split(ref)
    name = re.sub(r"[^A-Za-z0-9]+", "_", f"{site}:{page}")
    found = sorted(p for p in folder().glob("*.html") if p.name.split("_", 1)[1] == f"{name}.html")
    return found[0] if found else None


def fields(path: Path) -> dict[str, str]:
    """{origin, insertion, action, nerve} as the page words them."""
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "\n", text))
    out: dict[str, list] = {}
    current = None
    for line in text.split("\n"):
        line = " ".join(line.split())
        if not line:
            continue
        label = _LABELS.get(line.rstrip(":").strip().lower())
        if label:
            current = label
        elif re.match(r"The medical illustrations|Back to |Return to |Last [Uu]pdated|Updated:", line):
            current = None
        elif current:
            out.setdefault(current, []).append(line)
    return {k: " ".join(v) for k, v in out.items() if k in FIELDS}
