"""Map the source's names for hard parts onto vocab/bones.json."""

import re

_ORDINAL = r"(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)"
_EXACT = {
    "atlas": "cervical_vertebrae", "axis": "cervical_vertebrae",
    "manubrium": "sternum", "body of sternum": "sternum", "xiphoid process": "sternum",
    "hyoid bone": "hyoid", "hip bone": "hip_bone", "cuboid bone": "cuboid",
    "navicular bone of foot": "navicular", "triquetral": "triquetrum",
    "sesamoid bone of foot": "sesamoid", "inferior nasal concha": "inferior_nasal_concha",
    "thyroid cartilage": "thyroid_cartilage", "cricoid cartilage": "cricoid_cartilage",
    "arytenoid cartilage": "arytenoid_cartilage", "septal nasal cartilage": "nasal_cartilage",
    "lateral nasal cartilage": "nasal_cartilage", "major alar cartilage": "nasal_cartilage",
    "epiglottis": "epiglottis", "sacrum": "sacrum", "coccyx": "coccyx",
}
_PATTERNS = (
    (r"(cervical|thoracic|lumbar) vertebra", lambda m: f"{m[1]}_vertebrae"),
    (r"rib", lambda m: "ribs"),
    (r"costal cartilage", lambda m: "costal_cartilage"),
    (r"intervertebral dis[ck].*", lambda m: "intervertebral_disc"),
    (r"(proximal|middle|distal) phalanx of (thumb|.*finger)", lambda m: "hand_phalanges"),
    (r"(proximal|middle|distal) phalanx of .*toe", lambda m: "foot_phalanges"),
    (r"metacarpal bone", lambda m: "metacarpals"),
    (r"metatarsal bone", lambda m: "metatarsals"),
    (r"(medial|intermediate|lateral) cuneiform bone", lambda m: f"{m[1]}_cuneiform"),
)


def side_of(name: str) -> str | None:
    words = name.lower().split()
    if "left" in words:
        return "left"
    return "right" if "right" in words else None


def unsided(name: str) -> str:
    return re.sub(r"\b(left|right)\b ?", "", name.lower()).strip()


_DIGITS = {"thumb": 1, "index finger": 2, "middle finger": 3, "ring finger": 4, "little finger": 5,
           "big toe": 1, "second toe": 2, "third toe": 3, "fourth toe": 4, "little toe": 5}


def single_bone(name: str) -> str | None:
    """The numbered id (rib_3, hand_distal_phalanx_1) of one bone of a series, or None."""
    plain = unsided(name)
    if plain in ("atlas", "axis"):
        return f"cervical_vertebra_{1 if plain == 'atlas' else 2}"
    phalanx = re.fullmatch(r"(proximal|middle|distal) phalanx of (.+)", plain)
    if phalanx and phalanx[2] in _DIGITS:
        limb = "foot" if phalanx[2].endswith("toe") else "hand"
        return f"{limb}_{phalanx[1]}_phalanx_{_DIGITS[phalanx[2]]}"
    ordinal = re.search(rf"\b{_ORDINAL}\b", plain)
    if not ordinal:
        return None
    number = _ORDINAL.strip("()").split("|").index(ordinal[1]) + 1
    rest = " ".join(plain.replace(ordinal[1], "").split())
    series = {"cervical vertebra": "cervical_vertebra", "thoracic vertebra": "thoracic_vertebra",
              "lumbar vertebra": "lumbar_vertebra", "rib": "rib",
              "metacarpal bone": "metacarpal", "metatarsal bone": "metatarsal"}
    return f"{series[rest]}_{number}" if rest in series else None


def bone_id(name: str, vocab: dict) -> str | None:
    """The vocabulary id of a bone or cartilage for a source part name, or None.

    The vocabulary also lists soft tissue that muscles attach to (skin, eyeball).
    Those are never skeleton shapes.
    """
    single = single_bone(name)
    if single in vocab:
        return single
    plain = unsided(name)
    if plain in _EXACT:
        return _EXACT[plain]
    bare = re.sub(rf"\b{_ORDINAL}\b ?", "", plain).strip()
    for pattern, result in _PATTERNS:
        match = re.fullmatch(pattern, bare)
        if match:
            return result(match)
    candidate = bare.removesuffix(" bone").replace(" ", "_")
    return candidate if vocab.get(candidate) in ("bone", "cartilage") else None
