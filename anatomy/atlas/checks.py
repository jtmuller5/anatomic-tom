"""Checks on the records that the data validator cannot make.

Each returns a list of problems. Only check_heads works without the saved
sources.
"""

import re

from . import crosscheck as cc
from . import modern, passages
from . import sources_text as st
from .records import OUR_SOURCES

# Anatomical phrases run to six words ("upper two thirds of the lateral"), so
# seven in a row means a sentence was lifted.
RUN = 7
STOP = {"with", "from", "that", "just", "below", "above", "this", "into", "part", "side"}


def check_heads(rows: dict, records: dict) -> list[str]:
    """Heads take their muscle's actions and roles, and give it theirs.

    records: every record read so far, by id. An [[except]] on the head, with a
    reason, allows one difference.
    """
    problems = []
    acts = lambda r: {(a["joint"], a["movement"]): a.get("role", "unspecified") for a in r.get("action", [])}
    for muscle_id, record in records.items():
        parent = rows[muscle_id]["parent"]
        excepts = {(e["joint"], e["movement"]): e["reason"] for e in record.get("except", [])}
        if parent not in records:
            if excepts:
                problems.append(f"{muscle_id}: [[except]] is for a head or part with a written parent")
            continue
        head, whole, needed = acts(record), acts(records[parent]), set()
        for key in sorted(head.keys() | whole.keys()):
            if key in head and key in whole and head[key] == whole[key]:
                continue
            needed.add(key)
            if not excepts.get(key, "").strip():
                what = ("lacks its muscle's" if key not in head else
                        "has an action its muscle lacks:" if key not in whole else
                        "gives another role than its muscle to")
                problems.append(f"{muscle_id} {what} {key[0]} {key[1]}; fix it or write an [[except]]")
        problems += [f"{muscle_id}: [[except]] {j} {m} excuses nothing" for j, m in sorted(excepts.keys() - needed)]
    return problems


def references(node, key: str = ""):
    """Every source reference in a record."""
    if isinstance(node, dict):
        for name, value in node.items():
            if name == "src" or name.endswith("_src"):
                yield value
            else:
                yield from references(value, name)
    elif isinstance(node, list):
        for value in node:
            yield from references(value, key)


def check_refs(records: dict) -> list[str]:
    """Every cited page, line, element, section and revision is really saved."""
    problems = []
    for muscle_id, record in records.items():
        for ref in references(record):
            if ref not in OUR_SOURCES and passages.passage(ref) is None:
                problems.append(f"{muscle_id}: {ref} is not in the saved sources")
        for ref in record.get("refs", []):
            if not modern.saved(ref):
                problems.append(f"{muscle_id}: page {ref} is not saved; run tools/fetch_ref.py {ref}")
    return problems


def check_landmarks(records: dict) -> list[str]:
    """A landmark's words are in the passage cited for it."""
    problems = []
    for muscle_id, record in records.items():
        for item in record.get("origin", []) + record.get("insertion", []):
            if not item["landmark"] or item.get("landmark_note"):
                continue
            ref = item.get("landmark_src", item["src"])
            text = re.sub(r"\s+", " ", (passages.passage(ref) or "").lower())
            missing = [w for w in re.findall(r"[a-z]{4,}", item["landmark"].lower())
                       if w not in STOP and w[:6] not in text]
            if missing:
                problems.append(f"{muscle_id}: landmark word {', '.join(missing)} is not in {ref}; cite a "
                                "passage that has it (landmark_src) or say why in landmark_note")
    return problems


def check_bones(records: dict, vocab: dict) -> list[str]:
    """A bone is named, or named by a part of it, in the passage cited for it."""
    problems = []
    for muscle_id, record in records.items():
        for item in record.get("origin", []) + record.get("insertion", []):
            if vocab["bones"].get(item["bone"]) == "soft_tissue":
                continue
            ref = item.get("bone_src", item["src"])
            found = cc.bones_in(passages.passage(ref) or "", vocab)
            if cc.grouped(item["bone"], vocab) not in found:
                problems.append(f"{muscle_id}: {ref} does not name the {item['bone']}; cite a passage "
                                "that does (bone_src)")
    return problems


def runs(text: str) -> set[str]:
    words = re.findall(r"[a-z]{2,}", text.lower())  # "C5, C6" is a fact, not wording
    return {" ".join(words[i:i + RUN]) for i in range(len(words) - RUN + 1)}


def shared_text() -> set[str]:
    """Every run of words in Gray, Wikipedia and the university pages."""
    theirs = set()
    for text in passages.gray().values():
        theirs |= runs(text)
    for page in passages.wikipedia().values():
        theirs |= runs(st.plain_wiki(page.text))
    for path in modern.folder().glob("*.html"):
        theirs |= runs(" ".join(modern.fields(path).values()))
    for name in modern.STUDIES:
        theirs |= runs(modern.study(f"study:{name}#text") or "")
    return theirs


def written_text(node, key: str = ""):
    """(field, text) for everything a writer typed as prose."""
    if isinstance(node, dict):
        for name, value in node.items():
            if name == "src" or name.endswith("_src") or name in ("search", "refs", "second"):
                continue
            yield from written_text(value, f"{key}.{name}".strip("."))
    elif isinstance(node, list):
        for value in node:
            yield from written_text(value, key)
    elif isinstance(node, str):
        yield key, node


def check_wording(documents: dict, theirs: set[str]) -> list[str]:
    """No run of RUN words from a saved source in any field. documents: {name: dict}."""
    return [f"{name}: {field} copies \"{hit}\""
            for name, document in documents.items()
            for field, text in written_text(document)
            for hit in sorted(runs(text) & theirs)[:1]]


def about(text: str, names) -> str:
    """The sentences naming the muscle, with an "It ..." sentence that follows."""
    sentences = re.split(r"(?<=\.)\s+", text)
    keep = set()
    for i, sentence in enumerate(sentences):
        if names.search(sentence):
            keep.add(i)
            if i + 1 < len(sentences) and re.match(r"(It|They) ", sentences[i + 1]):
                keep.add(i + 1)
    return " ".join(sentences[i] for i in sorted(keep))


def claims_in(text: str, vocab: dict) -> set[str]:
    bones = set()
    for sentence in re.split(r"(?<=\.)\s+", text):
        if re.search(r"originat|insert", sentence, re.I):
            bones |= {b for b in cc.bones_in(sentence, vocab) if vocab["bones"].get(b) != "soft_tissue"}
    return cc.movements_in(text) | bones


def check_second(muscle_id: str, record: dict, names, vocab: dict, part: bool) -> list[str]:
    """A [[second]] block lists everything its passage says about the muscle.

    Every OpenStax passage that says something about a muscle needs a block, so
    that leaving one out cannot make the sources agree.
    """
    problems, cited = [], {}
    for item in record.get("second", []):
        cited.setdefault(item["src"], []).append(item)
    for ref, items in cited.items():
        text = passages.passage(ref) or ""
        listed = set()
        for item in items:
            listed |= {c.split()[-1] for c in item.get("action", [])}
            listed |= {cc.grouped(c, vocab) for f in ("origin", "insertion") for c in item.get(f, [])}
            listed |= set(item.get("not_claimed", {}))
        if left := claims_in(about(text, names) or text, vocab) - listed:
            problems.append(f"{muscle_id}: {ref} also says {', '.join(sorted(left))}; "
                            "list it, or give a reason under not_claimed")
    if part:
        return problems
    for (module, element), text in passages.openstax().items():
        ref = f"openstax:{module}:{element}"
        if ref not in cited and claims_in(about(text, names), vocab):
            problems.append(f"{muscle_id}: {ref} speaks of this muscle and has no [[second]] block")
    return problems
