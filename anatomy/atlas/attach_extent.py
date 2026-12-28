"""The part of a bone a record's words name, so that a patch can be cut down to it.

A position along a bone is 0 at its upper or near end and 1 at its far end. The words
are the record's `landmark` and `text`; the numbers only say what "upper", "third" or
"knob" allow, with a little room (`MARGIN`).
"""

import re

import numpy as np
from scipy.spatial import cKDTree

LONG = re.compile(r"^(humerus|radius|ulna|femur|tibia|fibula|clavicle)$|metacarpal_|metatarsal_|_phalanx_")
MARGIN = 0.07
PARTS = {"half": 0.5, "third": 1 / 3, "quarter": 0.25, "two thirds": 2 / 3, "three quarters": 0.75,
         "half to two thirds": 2 / 3}
FRACTION = re.compile(r"\b(upper|lower|lowest|middle|inner|outer|its middle) "
                      r"(half to two thirds|half|third|quarter|two thirds|three quarters)\b")
# A fraction of one of these is a part of a part, which cannot be placed on the bone.
OF_A_PART = re.compile(r"^(?: or more)? of the (?:inner |outer )?(?:ridge|line|triangle)\b")
SHARE = re.compile(r"\b(upper|lower|lowest|middle|inner|outer|front|back|rear|top) "
                   r"(two thirds|three quarters|half|third|quarter)\b(?! or)|\bparts in three\b")
# (bone, landmark): the knob or end it names.
KNOBS = {
    ("humerus", "lateral epicondyle"): (0.85, 1.0), ("humerus", "medial epicondyle"): (0.85, 1.0),
    ("humerus", "lesser tubercle"): (0.0, 0.2), ("humerus", "lesser tuberosity"): (0.0, 0.2),
    ("ulna", "olecranon"): (0.0, 0.15), ("tibia", "lateral condyle"): (0.0, 0.15),
    ("tibia", "medial condyle"): (0.0, 0.15), ("fibula", "head of the fibula"): (0.0, 0.15),
    ("femur", "greater trochanter"): (0.0, 0.2), ("femur", "lesser trochanter"): (0.05, 0.3),
}
TUBERCLE = re.compile(r"greater (tubercle|tuberosity)")
AWAY = re.compile(r"below the (inner |outer )?knob|beyond the|down from|running down|from the lesser")


def position(bone, name: str) -> np.ndarray:
    """Each vertex's position along its bone, 0 to 1."""
    v = np.asarray(bone.vertices)
    if name == "clavicle":                      # from the inner end outwards
        d = np.abs(v[:, 0])
    elif LONG.search(name):
        centred = v - v.mean(axis=0)
        axis = np.linalg.svd(centred, full_matrices=False)[2][0]
        # The near end of a foot bone is behind, of every other long bone above.
        near = np.array([0, 0, -1.0]) if re.search("foot_|metatarsal", name) else np.array([0, 1.0, 0])
        d = -(centred @ axis) * np.sign(axis @ near)
    else:
        d = -v[:, 1]
    return (d - d.min()) / np.ptp(d)


def window(name: str, landmark: str, text: str):
    """(spans allowed along the bone, or None when the words do not bound it; a part named that we
    cannot place)."""
    words, mark = text.lower(), landmark.lower()
    spans, lost = [], False
    if LONG.search(name):
        for m in FRACTION.finditer(words):
            which, part = m.group(1), PARTS[m.group(2)]
            ridge_first = re.search(r"(ridge|line)\b[^.:]*, in its $", words[:m.start()])
            if OF_A_PART.match(words[m.end():]) or ridge_first:
                lost = True
                continue
            if which in ("upper", "inner"):
                spans.append((0.0, part))
            elif which in ("lower", "lowest"):
                spans.append((0.5, 1.0) if words[m.end():].startswith(" or more") else (1 - part, 1.0))
            elif "middle" in which:
                spans.append((0.5 - part / 2, 0.5 + part / 2))
            elif which == "outer" and name == "clavicle":
                spans.append((1 - part, 1.0))
        if "upper part (two thirds)" in words:
            spans.append((0.0, 2 / 3))
        if "halfway down" in words or re.search(r"\bmiddle of the\b", words):
            spans.append((0.3, 0.7))
        if "inner end of the collarbone" in words:
            spans.append((0.0, 0.2))
        if re.search("metacarpal_|metatarsal_|_phalanx_", name) and re.search(r"\bbases? of\b", words) \
                and "base and" not in words:
            spans.append((0.0, 0.4))
        knob = KNOBS.get((name, mark)) or ((0.0, 0.2) if name == "humerus" and TUBERCLE.search(mark) else None)
        if name == "femur" and "upper border of the greater trochanter" in mark:
            knob = (0.0, 0.12)
        if knob and not AWAY.search(words):
            spans.append(knob)
        # Another place named beside the fraction, with no bounds of its own.
        if spans and re.search(r"slanting line on the back|ridge below", words):
            return None, True
    elif name == "scapula" and mark == "inferior angle":
        spans.append((0.7, 1.0))
    elif name == "scapula" and "upper border" in mark:
        spans.append((0.0, 0.3))
    elif name == "sacrum" and "base of the sacrum" in mark:
        spans.append((0.0, 0.3))
    elif name == "sacrum" and mark == "lower part":
        spans.append((0.4, 1.0))
    elif name == "mandible" and ("upper ramus" in mark or "neck of the condyle" in mark):
        spans.append((0.0, 0.5))
    elif name == "mandible" and ("lower ramus" in mark or "lower border" in mark):
        spans.append((0.5, 1.0))
    elif name == "hyoid" and "lower border" in mark:
        spans.append((0.4, 1.0))
    if not LONG.search(name) and not spans and SHARE.search(words):
        lost = True     # a share of a crest, fossa or line: its ends cannot be found on the shape
    return (spans or None), lost


def border(name: str, landmark: str) -> str | None:
    """"upper" or "lower" when the record names that edge of a rib, which is across it, not along it."""
    if not name.startswith("rib_"):
        return None
    mark = landmark.lower()
    if "surfaces" in mark:
        return None
    if re.search(r"upper border", mark):
        return "upper"
    if re.search(r"(lower|inferior) border", mark):
        return "lower"
    return None


def side_of(vertices: np.ndarray, which: str) -> np.ndarray:
    """Vertices on the upper or lower side of the bone where they are (ribs slope and curve)."""
    near = cKDTree(vertices[:, [0, 2]]).query_ball_point(vertices[:, [0, 2]], 0.006)
    middle = np.array([(vertices[i, 1].max() + vertices[i, 1].min()) / 2 for i in near])
    return vertices[:, 1] >= middle if which == "upper" else vertices[:, 1] <= middle


def inside(bone, name: str, entries: list[dict]):
    """(mask of the vertices in the part the record's entries name, or None; a part we cannot place)."""
    masks, lost, open_entry = [], False, False
    for item in entries:
        label = (item.get("landmark") or {}).get("value") or ""
        spans, part_lost = window(name, label, (item.get("text") or {}).get("value") or "")
        # "the lower four muscles of the set": which bones those start on is not said.
        lost |= part_lost or "of the set" in ((item.get("text") or {}).get("value") or "")
        edge = border(name, label)
        if edge:
            masks.append(side_of(np.asarray(bone.vertices), edge))
        elif spans:
            d = position(bone, name)
            masks.append(np.any([(d >= lo - MARGIN) & (d <= hi + MARGIN) for lo, hi in spans], axis=0))
        else:
            open_entry = True
    if open_entry or not masks:
        return None, lost
    return np.any(masks, axis=0), lost


def upper_is_origin(record: dict) -> bool | None:
    """For a muscle whose two ends name the same bones: which bone of a pair the record calls the origin."""
    words = " ".join((a.get("text") or {}).get("value") or "" for key in ("origins", "insertions")
                     for a in record[key]).lower()
    if re.search(r"underneath|vertebra below|further down|lower one", words):
        return True
    if re.search(r"of a higher vertebra|levels up", words):
        return False
    return None


# Which ribs or vertebrae of a group a record's words name.
COUNT = {w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
COUNT |= {str(n): n for n in range(1, 13)}
NUMBER = "(" + "|".join(sorted(COUNT, key=len, reverse=True)) + ")"
GROUPS = {"ribs": ("rib", 12, None), "cervical_vertebrae": ("cervical", 7, "c"),
          "thoracic_vertebrae": ("thoracic", 12, "t"), "lumbar_vertebrae": ("lumbar", 5, "l")}
ORDINALS = {"first": 1, "second": 2}


def members(group: str, landmark: str, text: str) -> set[int] | None:
    """The numbers the words name within a group bone such as "ribs", or None when they give none.

    Where the words give two counts ("three or four"), the wider one is taken.
    """
    if group not in GROUPS:
        return None
    noun, last, letter = GROUPS[group]
    words = f"{landmark}. {text}".lower()
    found: set[int] = set()
    if letter:
        for a, b, c in re.findall(rf"\b{letter}(\d+)(?: down)? to {letter}(\d+)(?: or {letter}(\d+))?", words):
            found |= set(range(int(a), max(int(b), int(c or 0)) + 1))
        for a, b in re.findall(rf"\b{letter}(\d+) and {letter}(\d+)", words):
            found |= {int(a), int(b)}
        above = re.search(rf"{NUMBER} vertebrae above {letter}(\d+)", words)
        if above:
            found |= set(range(int(above[2]) - COUNT[above[1]], int(above[2])))
        kind = rf"(?:{noun}|neck)" if noun == "cervical" else noun
        kind += " vertebrae"
    else:
        for a, b in re.findall(r"\bribs (\d+) to (\d+)", words):
            found |= set(range(int(a), int(b) + 1))
        for which, n in ORDINALS.items():
            if re.search(rf"(?<!{which} )\b{which} rib\b", words) and not re.search(r"next rib|reaches the", words):
                found.add(n)
        if "rib one" in words:
            found.add(1)
        kind = "ribs"
    for end, a, b in re.findall(rf"\b(lower|lowest|last|top|upper|superior|first) {NUMBER}(?: or {NUMBER})? {kind}",
                                words):
        n = max(COUNT[a], COUNT.get(b, 0))
        found |= set(range(last - n + 1, last + 1) if end in ("lower", "lowest", "last") else range(1, n + 1))
    return found or None


def number(bone: str) -> int | None:
    match = re.search(r"(?:rib|vertebra)_(\d+)$", bone)
    return int(match[1]) if match else None


def named_member(bone: str, entry: dict) -> bool:
    """Whether a rib or vertebra is one the entry's words allow."""
    allowed = members(entry["bone"]["value"], (entry.get("landmark") or {}).get("value") or "",
                      (entry.get("text") or {}).get("value") or "")
    return allowed is None or number(bone) is None or number(bone) in allowed
