"""Turn the hand-written records (data/records/<region>/<id>.toml) into atlas JSON.

Name, Latin name, region, side and parent come from the canonical list. A record
holds only what was read in a source, with a reference to the passage:

    gray:441:33170                          page and first line in the OCR scan
    openstax:m46495:fs-id2501482            module and element
    wiki:Deltoid muscle@1386934281#infobox  page, revision and section
"""

import csv
import json
import re
import tomllib
from pathlib import Path

from . import modern
from .paths import ATLAS, CANONICAL, RECORDS, ROOT
from .sources_text import GRAY_URL, OPENSTAX_COMMIT

REFS = {
    "gray": re.compile(r"gray:(\d+):(\d+)$"),
    "openstax": re.compile(r"openstax:(m\d+):([\w.-]+)$"),
    "wiki": re.compile(r"wiki:([^@#]+)@(\d+)#([^#]+)$"),
}
RECORD_KEYS = {"search", "also_called", "refs", "part_label", "training_areas", "training_areas_why", "nerve", "origin", "insertion",
               "action", "except", "second"}
ATTACHMENT_KEYS = {"bone", "landmark", "text", "src", "bone_src", "landmark_src", "text_src",
                   "landmark_note"}
ACTION_KEYS = {"joint", "movement", "role", "src", "role_src", "text"}
NERVE_KEYS = {"text", "src", "also_src"}
SECOND_KEYS = {"src", "origin", "insertion", "action", "not_claimed"}
EXCEPT_KEYS = {"joint", "movement", "reason"}


class RecordError(ValueError):
    pass


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def source_of(ref: str) -> tuple[str, dict]:
    """The source id and sources.json entry for a reference."""
    if ref.split(":")[0] in modern.SITES:
        try:
            site, page, field = modern.split(ref)
        except ValueError as exc:
            raise RecordError(str(exc)) from exc
        return slug(f"{site}_{page}_{field}"), {
            "title": f"{modern.SITES[site]['title']}, {page}, {field}",
            "licence": "Copyright of the university; bare facts only",
            "url": modern.url(ref),
            "note": "Bare fact only, restated in our own words.",
        }
    if (match := re.fullmatch(r"study:(PMC\d+)#(?:abstract|text)", ref)) and match[1] in modern.STUDIES:
        return slug(f"study_{match[1]}"), {
            "title": modern.STUDIES[match[1]][0],
            "licence": f"{modern.STUDIES[match[1]][1]}; bare fact only",
            "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{match[1]}/",
            "note": f"{modern.STUDIES[match[1]][2]}. Bare fact only, restated in our own words.",
        }
    if match := REFS["gray"].match(ref):
        page, line = match.groups()
        return f"gray1918_p{page}_l{line}", {
            "title": f"Gray, Anatomy of the Human Body, 20th US edition (1918), p. {page}",
            "licence": "Public domain in the United States",
            "url": GRAY_URL,
            "note": f"Passage from line {line} of the archive.org OCR text. Facts restated in our own words.",
        }
    if match := REFS["openstax"].match(ref):
        module, element = match.groups()
        return slug(f"openstax_{module}_{element}"), {
            "title": f"OpenStax, Anatomy and Physiology 2e, module {module}, element {element}",
            "licence": "CC BY 4.0",
            "url": f"https://github.com/openstax/osbooks-anatomy-physiology/blob/{OPENSTAX_COMMIT}/modules/{module}/index.cnxml",
            "note": "Restated in our own words.",
        }
    if match := REFS["wiki"].match(ref):
        title, revision, section = match.groups()
        return slug(f"wikipedia_{title}_{revision}_{section}"), {
            "title": f"Wikipedia, {title}, {section} (revision {revision})",
            "licence": "CC BY-SA 4.0",
            "url": f"https://en.wikipedia.org/w/index.php?oldid={revision}",
            "note": "Bare fact only, restated in our own words. Replace when a freer source covers it.",
        }
    raise RecordError(f"not a source reference: {ref!r}")


OUR_SOURCES = {
    "atlas_list": {
        "title": "anatomic-tom canonical list: left and right",
        "licence": "Our own",
        "note": "Paired where BodyParts3D or Z-Anatomy has left and right shapes, otherwise assumed. See data/canonical/muscles.csv.",
    },
    "area_mapping": {
        "title": "anatomic-tom: our matching of muscles to common training areas",
        "licence": "Our own",
        "note": "A judgement by name and position, not taken from an anatomy source.",
    },
}


class _Build:
    def __init__(self):
        self.sources: dict = {}

    def cite(self, value, ref: str) -> dict:
        if ref in OUR_SOURCES:
            source_id, entry = ref, OUR_SOURCES[ref]
        else:
            source_id, entry = source_of(ref)
        self.sources[source_id] = entry
        return {"value": value, "source": source_id}

    def both(self, source_id: str, ref: str, also: str) -> str:
        """One source entry for a value that rests on two passages."""
        (_, first), (_, second) = source_of(ref), source_of(also)
        self.sources[source_id] = first | {
            "title": f"{first['title']}; and {second['title']}",
            "licence": f"{first['licence']}; {second['licence']}",
            "note": f"{first['note']} Second passage: {also}.",
        }
        return source_id

    def ta2(self, row: dict) -> str:
        page = re.search(r"PDF page (\d+)", row["source"])[1]
        source_id = f"ta2_p{page}"
        self.sources[source_id] = {
            "title": f"FIPAT, Terminologia Anatomica 2 (2.07), Part 2, PDF page {page}",
            "licence": "Individual terms are public domain (FIPAT)",
            "note": "Term numbers are in data/canonical/muscles.csv. Regions are our grouping of its sections.",
        }
        return source_id


# Sources name one landmark in several ways. Records keep their source's words,
# and the atlas gets one name per bone.
LANDMARKS = json.loads((ROOT / "vocab" / "landmarks.json").read_text(encoding="utf-8"))


def _require(entry: dict, keys: set, allowed: set, where: str) -> None:
    if extra := set(entry) - allowed:
        raise RecordError(f"{where}: unknown key {sorted(extra)}")
    if missing := keys - set(entry):
        raise RecordError(f"{where}: missing {sorted(missing)}")


def convert(row: dict, record: dict, build: _Build) -> dict:
    muscle_id = row["id"]
    _require(record, set(), RECORD_KEYS, muscle_id)
    ta2 = build.ta2(row)

    def listed(value):
        build.sources.setdefault(ta2, build.sources[ta2])
        return {"value": value, "source": ta2}

    out = {
        "id": muscle_id,
        "name": listed(row["english_name"]),
        "latin_name": listed(row["latin_name"] or None),
        "region": listed(row["region"]),
        "paired": build.cite(row["paired"] == "true", "atlas_list"),
    }
    if row["parent"]:
        out["parent"] = listed(row["parent"])
    for key, name in (("origins", "origin"), ("insertions", "insertion")):
        out[key] = []
        for i, item in enumerate(record.get(name, [])):
            _require(item, {"bone", "landmark", "text", "src"}, ATTACHMENT_KEYS, f"{muscle_id} {name}.{i}")
            values = dict(item, landmark=LANDMARKS.get(item["bone"], {}).get(item["landmark"], item["landmark"]))
            out[key].append({
                field: build.cite(values[field] or None, item.get(f"{field}_src", item["src"]))
                for field in ("bone", "landmark", "text")
            })
    out["actions"] = []
    for i, item in enumerate(record.get("action", [])):
        _require(item, {"joint", "movement", "src"}, ACTION_KEYS, f"{muscle_id} action.{i}")
        out["actions"].append({
            "joint": build.cite(item["joint"], item["src"]),
            "movement": build.cite(item["movement"], item["src"]),
            "role": build.cite(item.get("role", "unspecified"), item.get("role_src", item["src"])),
        })
        # Which side works or which end is fixed, when the action depends on it.
        if text := item.get("text"):
            out["actions"][-1]["text"] = build.cite(text, item["src"])
    if nerve := record.get("nerve"):
        _require(nerve, {"text", "src"}, NERVE_KEYS, f"{muscle_id} nerve")
        out["nerve"] = build.cite(nerve["text"], nerve["src"])
        if also := nerve.get("also_src"):
            out["nerve"] = {"value": nerve["text"], "source": build.both(f"nerve_{muscle_id}", nerve["src"], also)}
    for i, item in enumerate(record.get("except", [])):
        _require(item, EXCEPT_KEYS, EXCEPT_KEYS, f"{muscle_id} except.{i}")
    out["training_areas"] = build.cite(record.get("training_areas", []), "area_mapping")
    if why := record.get("training_areas_why"):
        # A mapping by what the muscle does in training carries its own reason.
        source_id = f"area_mapping_{muscle_id}"
        build.sources[source_id] = OUR_SOURCES["area_mapping"] | {"note": f"Our own judgement. {why}"}
        out["training_areas"] = {"value": record.get("training_areas", []), "source": source_id}
    for i, item in enumerate(record.get("second", [])):
        _require(item, {"src"}, SECOND_KEYS, f"{muscle_id} second.{i}")
    return out


def canonical_rows(path: Path = CANONICAL) -> dict[str, dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return {r["id"]: r for r in csv.DictReader(handle)}


def read_records(region: str, records: Path = RECORDS) -> dict[str, dict]:
    out = {}
    for path in sorted((records / region).glob("*.toml")):
        try:
            out[path.stem] = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            raise RecordError(f"{path}: {exc}") from exc
    return out


def regions_with_records(records: Path = RECORDS) -> list[str]:
    return sorted(p.name for p in records.iterdir() if p.is_dir())


def _dump(value) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"


def generate(region: str, records: Path = RECORDS, canonical: Path = CANONICAL) -> dict[str, str]:
    """The files for one region, as {path below the data set: contents}."""
    rows, build, out = canonical_rows(canonical), _Build(), {}
    found = read_records(region, records)
    for muscle_id, record in found.items():
        row = rows.get(muscle_id)
        if not row or row["region"] != region:
            raise RecordError(f"{region}/{muscle_id}.toml: not a {region} muscle in the canonical list")
        muscle = convert(row, record, build)
        # A head does not copy its muscle's nerve; it says where to look it up,
        # which for a part of a part may be two steps up.
        parent = row["parent"]
        while parent and "nerve" not in found.get(parent, {}):
            parent = rows[parent]["parent"]
        if "nerve" not in muscle and parent:
            muscle["nerve_of"] = {"value": parent, "source": build.ta2(row)}
        muscle["licence"] = "CC BY 4.0, anatomic-tom by Joe Muller; what it cites keeps its own licence"
        out[f"muscles/{region}/{muscle_id}.json"] = _dump(muscle)
    out[f"sources/{region}.json"] = _dump(dict(sorted(build.sources.items())))
    return out


def stale(region: str, files: dict[str, str], atlas: Path = ATLAS) -> list[Path]:
    """Generated record files with no record behind them any more."""
    return [p for p in sorted((atlas / "muscles" / region).glob("*.json"))
            if p.relative_to(atlas).as_posix() not in files]
