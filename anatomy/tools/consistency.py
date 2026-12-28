"""List the pairs of muscles that ought to agree, across every region.

    uv run python tools/consistency.py    # writes data/consistency.md

It reads data/atlas, so run tools/make_records.py first. It reports and changes
nothing: a pair is settled in the records or in vocab/landmarks.json.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import records  # noqa: E402
from atlas.paths import ATLAS, ROOT  # noqa: E402

# Words that only repeat the bone's own name in a landmark.
BONE_WORDS = {
    "femur": "femoral", "tibia": "tibial", "fibula": "fibular", "radius": "radial",
    "ulna": "ulnar", "humerus": "humeral", "scapula": "scapular", "pubis": "pubic",
    "ischium": "ischial", "ilium": "iliac", "sternum": "sterni", "hyoid": "hyoid",
    "clavicle": "clavicular", "mandible": "mandibular", "calcaneus": "calcaneal",
    "occipital": "occipital", "temporal": "temporal", "sacrum": "sacral",
    "maxilla": "maxillary", "sphenoid": "sphenoidal", "coccyx": "coccygeal",
}
OPPOSITES = [
    ("flexion", "extension"), ("abduction", "adduction"), ("elevation", "depression"),
    ("medial_rotation", "lateral_rotation"), ("ipsilateral_rotation", "contralateral_rotation"),
    ("upward_rotation", "downward_rotation"), ("protraction", "retraction"),
    ("pronation", "supination"), ("inversion", "eversion"), ("dorsiflexion", "plantarflexion"),
    ("radial_deviation", "ulnar_deviation"), ("opening", "closing"), ("intorsion", "extorsion"),
]
# A word in a muscle's name, and a movement that goes against it.
NAMED = {
    "flexor": "extension", "extensor": "flexion", "abductor": "adduction",
    "adductor": "abduction", "levator": "depression", "depressor": "elevation",
    "pronator": "supination", "supinator": "pronation",
}
TWINS = [("external", "internal"), ("superior", "inferior"), ("medial", "lateral"),
         ("anterior", "posterior"), ("major", "minor"), ("levator", "depressor"),
         ("flexor", "extensor"), ("abductor", "adductor")]


def plain(bone: str, landmark: str) -> str:
    """A landmark without the bone's name and without plural endings."""
    words = [w for w in re.findall(r"[a-z0-9]+", landmark.lower()) if w not in ("the", "of", "bone")]
    own = {bone, BONE_WORDS.get(bone, bone)}
    words = [w for w in words if w not in own] or words
    single = {"rami": "ramus", "cornua": "cornu", "processes": "process", "laminae": "lamina"}
    words = [single.get(w, w[:-1] if w.endswith("s") and not w.endswith(("ss", "us", "is")) else w) for w in words]
    return " ".join(sorted(words))


def load() -> dict[str, dict]:
    return {r["id"]: r for r in (json.loads(p.read_text(encoding="utf-8"))
                                 for p in sorted((ATLAS / "muscles").rglob("*.json")))}


def acts(record: dict) -> set[tuple[str, str]]:
    return {(a["joint"]["value"], a["movement"]["value"]) for a in record["actions"]}


def landmarks(done: dict) -> dict:
    found = defaultdict(lambda: defaultdict(set))
    for muscle_id, record in done.items():
        for a in record["origins"] + record["insertions"]:
            if a["landmark"]["value"]:
                found[a["bone"]["value"]][a["landmark"]["value"]].add(muscle_id)
    return found


def two_names(done: dict) -> list[str]:
    out = []
    for bone, names in sorted(landmarks(done).items()):
        groups = defaultdict(list)
        for name in names:
            groups[plain(bone, name)].append(name)
        out += [f"{bone}: " + " / ".join(f"{n} ({len(names[n])})" for n in sorted(g))
                for g in groups.values() if len(g) > 1]
    return out


def inside(done: dict) -> list[str]:
    """Names on one bone where one holds all the words of the other."""
    out = []
    for bone, names in sorted(landmarks(done).items()):
        words = {n: set(plain(bone, n).split()) for n in sorted(names)}
        out += [f"{bone}: {a} / {b}" for a in words for b in words if words[a] < words[b]]
    return out


def two_bones(done: dict) -> list[str]:
    where = defaultdict(set)
    for bone, names in landmarks(done).items():
        for name in names:
            where[name].add(bone)
    return [f"{name}: {', '.join(sorted(bones))}" for name, bones in sorted(where.items()) if len(bones) > 1]


def both_ways(done: dict) -> list[str]:
    out = []
    for muscle_id, record in done.items():
        have = acts(record)
        for a, b in OPPOSITES:
            for joint in sorted({j for j, m in have if m == a and (j, b) in have}):
                out.append(f"{muscle_id}: {joint} {a} and {b}")
    return out


def against_name(done: dict) -> list[str]:
    out = []
    for muscle_id, record in done.items():
        for word, movement in NAMED.items():
            if word in muscle_id.split("_"):
                out += [f"{muscle_id}: {j} {m}" for j, m in sorted(acts(record)) if m == movement]
    return out


def twins(done: dict) -> list[str]:
    out = []
    for a, b in TWINS:
        for muscle_id in done:
            words = muscle_id.split("_")
            other = "_".join(b if w == a else w for w in words)
            if a in words and other in done:
                same, x, y = acts(done[muscle_id]) & acts(done[other]), acts(done[muscle_id]), acts(done[other])
                if same and {m for pair in OPPOSITES for m in pair} & {m for _, m in same}:
                    out.append(f"{muscle_id} and {other} share: "
                               + ", ".join(f"{j} {m}" for j, m in sorted(same))
                               + ("" if x != y else " (all their actions)"))
    return out


def parts(done: dict) -> list[str]:
    rows = records.canonical_rows()
    out = []
    for muscle_id, record in done.items():
        parent = rows[muscle_id]["parent"]
        if parent in done:
            out += [f"{muscle_id} has {j} {m}, {parent} does not"
                    for j, m in sorted(acts(record) - acts(done[parent]))]
    return out


# Attached to the skull, on the neck joint only, because no source says it moves the head.
NECK_ONLY = {"spinalis_capitis_muscle"}


def head_joint(done: dict) -> list[str]:
    """Muscles that break the head movement rule in docs/ADDING-REGIONS.md."""
    out = []
    for muscle_id, record in done.items():
        skull = {a["bone"]["value"] for a in record["origins"] + record["insertions"]} & {"occipital", "temporal"}
        head = {m for j, m in acts(record) if j == "atlanto_occipital"}
        neck = {m for j, m in acts(record) if j == "cervical_spine"}
        for a, b in OPPOSITES:
            if any({(j, a), (j, b)} <= acts(record) for j in ("atlanto_occipital", "cervical_spine")):
                out.append(f"{muscle_id}: a neck joint moves both {a} and {b}")
        if head and not skull:
            out.append(f"{muscle_id}: atlanto_occipital with no skull attachment")
        # A head joint that goes the other way has its own source for that joint.
        answered = {m for pair in OPPOSITES for m, other in (pair, pair[::-1]) if other in head}
        if skull and neck - head - answered and muscle_id not in NECK_ONLY:
            out.append(f"{muscle_id}: neck joint only for {', '.join(sorted(neck - head - answered))}")
    return out


SECTIONS = [
    ("One landmark under two names", two_names,
     "Names that differ only in the bone's own name or a plural. A test keeps this at 0; other names for one place are mapped by hand in vocab/landmarks.json."),
    ("One name inside another", inside,
     "Left apart: most are a part of the other place (a border of a trochanter). Some may be one place; no passage has been matched to show it."),
    ("One landmark name on two bones", two_bones,
     "Expected: the same word (base, border, spine) names a different place on each bone."),
    ("A muscle with both directions at a joint", both_ways,
     "Looked at: broad muscles whose sets of fibres pull different ways."),
    ("An action against the muscle's name", against_name,
     "Looked at: the source gives the wrist extensor a small bend at the elbow."),
    ("Paired names sharing a directed action", twins,
     "Looked at: muscles of one group, or two that cross the joint on the same side of one axis."),
    ("A part's action missing from its muscle (each needs an [[except]] in the record)", parts,
     "The record check enforces the [[except]]."),
    ("Head movements under the wrong joint", head_joint,
     "Against the rule in docs/ADDING-REGIONS.md. A test keeps this at 0."),
]


def main() -> None:
    done = load()
    out = [f"# Consistency across regions\n\nWritten by tools/consistency.py from {len(done)} records. "
           "A line here is something to look at, not always a fault."]
    for title, find, note in SECTIONS:
        lines = find(done)
        out.append(f"\n## {title}: {len(lines)}\n\n{note}\n")
        out += [f"- {line}" for line in lines]
    (ROOT / "data" / "consistency.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
