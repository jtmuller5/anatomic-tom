"""Compare each record's attachments and actions with the other saved sources.

Read by script, so that nobody chooses what a source says:
  * the university pages a record lists in `refs` (Washington, Loyola);
  * the Wikipedia infobox.
A head or part uses its muscle's pages, cut to its own "Long head:" text where
the page has it.

OpenStax prose cannot be read that way. A record says what it claims in
[[second]] blocks, and atlas/checks.py fails a block that leaves words out.

Bones are compared, not landmarks. Actions are compared as movements; the
joint counts only when both sides name it. A value with words the script
cannot read is reported as unread, never passed over.
"""

import json
import re

from . import modern
from . import sources_text as st
from .paths import ROOT

# Words that name a bone without naming it, and patterns that name a movement.
# A region group adds its own in vocab/words/<group>.json when a comparison
# misses one: {"bones": {word: bone}, "movements": {regex: movement}}.
BONE_WORDS = {
    "scapular": "scapula", "clavicular": "clavicle", "humeral": "humerus", "coracoid": "scapula",
    "acromion": "scapula", "glenoid": "scapula", "subscapular fossa": "scapula",
    "supraspinous": "scapula", "infraspinous": "scapula", "spine of scapula": "scapula",
    "supraglenoid": "scapula", "infraglenoid": "scapula", "head of triceps": "muscle",
    "olecranon": "ulna", "coronoid": "ulna", "ulnar tuberosity": "ulna", "radial tuberosity": "radius",
    "radial groove": "humerus", "bicipital groove": "humerus", "intertubercular": "humerus",
    "atlas": "cervical_vertebrae", "vertebra": "vertebrae", "phalanx": "phalanges",
    "phalanges": "phalanges", "metacarpal": "metacarpals", "metatarsal": "metatarsals",
    "mastoid": "temporal", "nuchal line": "occipital", "manubrium": "sternum",
    "extensor expansion": "phalanges",
    "capsule": "joint_capsule", "aponeurosis": "aponeurosis", "fascia": "fascia",
    "ligament": "ligament", "septum": "fascia", "septa": "fascia",
}
MOVEMENT_WORDS = {
    r"\babduct(?:s|ion|ing|ors? of)?\b": "abduction", r"\badduct(?:s|ion|ing|ors? of)?\b": "adduction",
    r"(?<!dorsi)(?<!plantar )(?<!lateral )(?<!laterally )\bflex(?:es|ion|ing|ors? of)?\b": "flexion",
    r"\b(?:lateral(?:ly)?[ -]+flex|ipsilateral (?:\w+ )?flexion|tilts?\b[^.;]{0,20}\bside)": "lateral_flexion",
    r"\bcontralateral (?:\w+ )?rotat|rotat\w+[^.;]{0,30}\bopposite side": "contralateral_rotation",
    r"\bipsilateral (?:\w+ )?rotat|rotat\w+[^.;]{0,30}\bsame side": "ipsilateral_rotation",
    r"(?<!hyper)\bexten(?:d|ds|ding|sion|sors? of)\b": "extension",
    r"(?:internal(?:ly)?|medial(?:ly)?)[ -]+(?:and \w+ )?rotat|rotat\w+[^.;]{0,30}\binward": "medial_rotation",
    r"(?:external(?:ly)?|lateral(?:ly)?)[ -]+rotat|rotat\w+[^.;]{0,30}\boutward": "lateral_rotation",
    r"\bsupinat": "supination", r"\bpronat": "pronation",
    r"\bstabili[sz]|\bsteadies\b|\bholds?\b[^.;]*\bhead\b": "stabilization",
    r"\belevat": "elevation", r"\bdepress": "depression", r"\bprotract": "protraction",
    r"\bretract|\bcapsule away\b": "retraction", r"\bdorsi ?flex": "dorsiflexion",
    r"\bplantar ?flex": "plantarflexion", r"\binver[ts]": "inversion", r"\bever[ts]": "eversion",
    r"\boppos(?:e|es|ing|ition)\b": "opposition",
}
FIELDS = ("origin", "insertion", "action")


def words(kind: str, base: dict) -> dict:
    out = dict(base)
    for path in sorted((ROOT / "vocab" / "words").glob("*.json")):
        out |= json.loads(path.read_text()).get(kind, {})
    return out


def family(ref_or_id: str) -> str:
    for prefix, name in (("wiki", "Wikipedia"), ("openstax", "OpenStax"), ("gray", "Gray"),
                         ("uw", "UW"), ("loyola", "Loyola")):
        if ref_or_id.startswith(prefix):
            return name
    return ref_or_id


def bones_in(text: str, vocab: dict) -> set[str]:
    text = " " + text.lower() + " "
    found = {bone for word, bone in words("bones", BONE_WORDS).items()
             if re.search(rf"\b{re.escape(word)}", text)}
    for bone in vocab["bones"]:
        if bone in vocab["bone_groups"]:
            continue  # "second rib" reads as ribs: bones are compared by group
        name = bone.replace("_", " ")
        # "ribs" also matches "rib", "thoracic_vertebrae" also "thoracic vertebra".
        stem = name[:-1] if name.endswith(("s", "ae")) and name not in ("pubis", "talus") else name
        if re.search(rf"\b{re.escape(stem)}", text):
            found.add(bone)
    return {grouped(bone, vocab) for bone in found}


def grouped(bone: str, vocab: dict) -> str:
    """A bone at the level two sources can be compared at."""
    bone = vocab["bone_groups"].get(bone, bone)
    if bone.endswith("_phalanges"):
        return "phalanges"
    return "vertebrae" if bone.endswith("_vertebrae") else bone


def movements_in(text: str) -> set[str]:
    return {movement for pattern, movement in words("movements", MOVEMENT_WORDS).items()
            if re.search(pattern, text.lower())}


HEAD_LABEL = re.compile(r"(\w+)\s+(?:head|part|fibres|fibers)\s*:", re.I)


def segment(value: str, label: str) -> str:
    """The part of a page's value about one head; all of it when no head is named."""
    marks = list(HEAD_LABEL.finditer(value))
    if not marks:
        return value
    ends = [m.start() for m in marks[1:]] + [len(value)]
    return " ".join(value[m.end():end] for m, end in zip(marks, ends) if m[1].lower() == label.lower())


def read_value(field: str, value: str, vocab: dict) -> tuple[set, list[str]]:
    """What a page's value claims, and the pieces of it that could not be read."""
    found, unread = set(), []
    for item in re.split(r";|<br\s*/?>|\*|\.\s+(?=[A-Z])", value):
        item = re.sub(r"<[^>]+>|\{\{.*?\}\}|[{}|]|plainlist", " ", item).strip(" .,:")
        if not item or HEAD_LABEL.fullmatch(item + ":"):
            continue
        read = movements_in(item) if field == "action" else bones_in(item, vocab)
        found |= read
        if not read:
            unread.append(" ".join(item.split()))
    return found, unread


def ours(record: dict, field: str, vocab: dict) -> list[tuple[str, str]]:
    """(value, source family) for one field of a generated record."""
    if field == "action":
        return [(f"{a['joint']['value']} {a['movement']['value']}", _family_of_id(a["movement"]["source"]))
                for a in record["actions"]]
    return [(grouped(a["bone"]["value"], vocab), _family_of_id(a["bone"]["source"]))
            for a in record[field + "s"]]


def _family_of_id(source_id: str) -> str:
    return family(source_id.replace("wikipedia", "wiki").replace("gray1918", "gray"))


def _comparable(mine: set, theirs: set, field: str, vocab: dict) -> tuple[set, set]:
    if field == "action":
        # At the wrist, sources say abduction and adduction for what our list calls deviation.
        for said, ours_say in (("abduction", "radial_deviation"), ("adduction", "ulnar_deviation")):
            if f"wrist {ours_say}" in mine and not any(m.split()[-1] == said for m in mine):
                theirs = {ours_say if t == said else t for t in theirs}
        # A claim without a joint matches that movement at any joint.
        bare = {t for t in theirs if " " not in t}
        mine = {m.split()[-1] if m.split()[-1] in bare else m for m in mine}
        named = {t for t in theirs if " " in t}
        theirs = named | {t for t in bare if not any(n.endswith(" " + t) for n in named & mine)}
        return mine, theirs
    hard = lambda s: {b for b in s if vocab["bones"].get(b) != "soft_tissue"}
    # Soft tissue is listed unevenly, so compare bones; soft only when neither names a bone.
    return (hard(mine), hard(theirs)) if hard(mine) or hard(theirs) else (mine, theirs)


def refs_of(muscle_id: str, toml: dict, records: dict, rows: dict) -> list[str]:
    """A record's university pages; a head without its own list uses its muscle's."""
    return toml.get("refs") or records.get(rows[muscle_id]["parent"], {}).get("refs", [])


def seconds(muscle_id: str, records: dict, pages, alias, coverage, rows, vocab) -> list[tuple]:
    """(family, where, {field: set}, {field: unread pieces}) for every second source."""
    toml, row = records[muscle_id], rows[muscle_id]
    part = row["kind"] == "part"
    label = toml.get("part_label") or row["english_name"].split()[0]
    scripted = []  # (family, where, {field: value as the page words it})
    for ref in refs_of(muscle_id, toml, records, rows):
        if path := modern.saved(ref):
            values = {f: v for f, v in modern.fields(path).items() if f in FIELDS}
            scripted.append((family(ref), ref, values))
    of = rows[row["parent"]] if part else row
    of_id = row["parent"] if part else muscle_id
    title = coverage.get(of_id, {}).get("wikipedia_page") or of["english_name"]
    page = st.resolve(title, pages, alias) or st.resolve(of["english_name"], pages, alias)
    if page:
        box = st.infobox(page)
        scripted.append(("Wikipedia", f"{page.title}, infobox, revision {page.revision}",
                         {f: box[f] for f in FIELDS if box.get(f)}))
    out = []
    # A head's own [[except]] already says why it lacks these.
    excepted = {e["movement"] for e in toml.get("except", [])} - {a["movement"] for a in toml.get("action", [])}
    for name, where, values in scripted:
        claims, unread, shared = {}, {}, set()
        for field, value in values.items():
            if part:
                if not HEAD_LABEL.search(value):
                    shared.add(field)  # the page speaks of the whole muscle
                if not (value := segment(value, label)):
                    continue
            claims[field], unread[field] = read_value(field, value, vocab)
            if field == "action":
                claims[field] -= excepted
        out.append((name, where, claims, unread, shared))
    for item in toml.get("second", []):
        claims = {field: {grouped(c, vocab) if field != "action" else c for c in item[field]}
                  for field in FIELDS if field in item}
        out.append((family(item["src"]), item["src"], claims, {}, {"origin", "insertion"} if part else set()))
    merged: dict[str, tuple] = {}
    for name, where, claims, unread, shared in out:
        places, union, missed, whole = merged.setdefault(name, ([], {}, {}, set()))
        places.append(where)
        whole |= shared
        for field, found in claims.items():
            # "flexion" and "elbow flexion" are one claim: keep the one naming the joint.
            have = union.get(field, set()) | found
            union[field] = {c for c in have if not any(o != c and o.endswith(" " + c) for o in have)}
        for field, pieces in unread.items():
            missed.setdefault(field, []).extend(pieces)
    return [(name, "; ".join(places), union, missed, whole)
            for name, (places, union, missed, whole) in merged.items()]


def compare(record: dict, others: list, vocab: dict) -> list[dict]:
    """Results per field and second source; 'no second source' when none speaks."""
    out = []
    for field in FIELDS:
        mine = ours(record, field, vocab)
        spoke = False
        for name, where, claims, unread, shared in others:
            if pieces := unread.get(field):
                spoke = True
                out.append({"field": field, "second": name, "where": where, "status": "unread",
                            "ours_only": [], "theirs_only": pieces, "both": []})
            theirs = claims.get(field)
            if not theirs or not mine or all(source == name for _, source in mine):
                continue  # silent, or our whole field came from this same source
            spoke = True
            a, b = _comparable({v for v, _ in mine}, theirs, field, vocab)
            if field != "action" and field in shared and a <= b:
                b = a  # a page about the whole muscle also lists the other heads' bones
            out.append({"field": field, "second": name, "where": where,
                        "status": "agree" if a == b else "disagree",
                        "ours_only": sorted(a - b), "theirs_only": sorted(b - a), "both": sorted(a & b)})
        if not spoke:
            out.append({"field": field, "second": None, "status": "no second source",
                        "ours_only": sorted({v for v, _ in mine}), "theirs_only": [], "both": []})
    return out
