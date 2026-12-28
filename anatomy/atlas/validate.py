"""Check one data set against the schemas, the vocabularies and the canonical list.

A data set is a folder:

    muscles/**/*.json   one muscle per file, named <id>.json
    sources.json        every source the records point at
    sources/*.json      optional, more sources, one file per region
    skeleton.json       optional, bone shapes
    rig.json            optional, movements the viewer can play
    meshes/             files referenced by mesh fields, relative to the folder

Every problem has a stable code so tests can tell one rule from another.
"""

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from jsonschema import Draft202012Validator

from . import rig as rig_checks

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Problem:
    code: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.code:18} {self.where}: {self.message}"


@dataclass
class Report:
    errors: list[Problem] = field(default_factory=list)
    warnings: list[Problem] = field(default_factory=list)
    muscles: list[dict] = field(default_factory=list)
    sources: dict = field(default_factory=dict)
    skeleton: list = field(default_factory=list)
    rig: dict = field(default_factory=dict)
    shapes: list = field(default_factory=list)

    def error(self, code: str, where: str, message: str) -> None:
        self.errors.append(Problem(code, where, message))

    def warn(self, code: str, where: str, message: str) -> None:
        self.warnings.append(Problem(code, where, message))

    def codes(self) -> set[str]:
        return {p.code for p in self.errors}


def load_vocab(folder: Path | None = None) -> dict:
    """The base lists in vocab/, plus each region group's additions in vocab/extra/."""
    folder = folder or ROOT / "vocab"
    vocab = {p.stem: json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))}
    for path in sorted((folder / "extra").glob("*.json")):
        _extend_vocab(vocab, json.loads(path.read_text()), path.name)
    return vocab


def _extend_vocab(vocab: dict, extra: dict, name: str) -> None:
    if unknown := set(extra) - {"bones", "joints"}:
        raise ValueError(f"vocab/extra/{name}: only bones and joints can be added, not {sorted(unknown)}")
    for bone, kind in extra.get("bones", {}).items():
        if vocab["bones"].setdefault(bone, kind) != kind:
            raise ValueError(f"vocab/extra/{name}: {bone} is already a {vocab['bones'][bone]}")
    for joint, movements in extra.get("joints", {}).items():
        have = vocab["joints"].setdefault(joint, [])
        have += [m for m in movements if m not in have]
        vocab["movements"] += [m for m in movements if m not in vocab["movements"]]


def _schema(name: str) -> Draft202012Validator:
    return Draft202012Validator(json.loads((ROOT / "schema" / f"{name}.schema.json").read_text()))


class _DuplicateKey(ValueError):
    pass


def _no_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise _DuplicateKey(f"key {key!r} appears twice")
        out[key] = value
    return out


def _no_constants(name):
    raise ValueError(f"{name} is not valid JSON")


def _read_json(path: Path, report: Report):
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_no_constants,
        )
    except _DuplicateKey as exc:
        report.error("DUPLICATE_KEY", path.name, str(exc))
    except (OSError, ValueError) as exc:
        report.error("BAD_JSON", path.name, str(exc))
    return None


def _is_sourced_schema(schema) -> bool:
    return isinstance(schema, dict) and set(schema.get("required", [])) == {"value", "source"}


def _check_schema(validator, document, where: str, report: Report) -> bool:
    """Report schema errors, separating 'no source' from other shape problems."""
    ok = True
    for err in validator.iter_errors(document):
        ok = False
        at = f"{where} {'.'.join(str(p) for p in err.absolute_path)}".strip()
        path = list(err.absolute_path)
        if err.validator == "required":
            missing = [k for k in err.validator_value if k not in err.instance]
            # jsonschema yields one error per missing key, in the same message.
            key = next((k for k in missing if f"'{k}'" in err.message), missing[0])
            code = "NO_SOURCE" if key == "source" and _is_sourced_schema(err.schema) else "MISSING_FIELD"
            report.error(code, at, err.message)
        elif (err.validator == "type" and _is_sourced_schema(err.schema)) or (
            path and path[-1] == "source" and err.validator in ("minLength", "type")
        ):
            report.error("NO_SOURCE", at, "needs the form {value, source} with a source id")
        else:
            report.error("SCHEMA", at, err.message)
    return ok


def _sourced_values(node):
    """Yield every {value, source} object under node."""
    if isinstance(node, dict):
        if "source" in node and "value" in node:
            yield node
        else:
            for child in node.values():
                yield from _sourced_values(child)
    elif isinstance(node, list):
        for child in node:
            yield from _sourced_values(child)


def _check_sources(document, where: str, report: Report) -> None:
    for item in _sourced_values(document):
        source = item["source"]
        if isinstance(source, str) and source and source not in report.sources:
            report.error("UNKNOWN_SOURCE", where, f"source {source!r} is not in sources.json")


def _check_mesh(dataset: Path, sides: dict, where: str, report: Report) -> None:
    for relative in sides.values():
        target = (dataset / relative).resolve()
        if Path(relative).is_absolute() or not target.is_relative_to(dataset.resolve()):
            report.error("BAD_MESH_PATH", where, f"{relative} leaves the data set folder")
        elif not target.is_file():
            report.error("MISSING_MESH", where, f"no file {relative}")
        elif target.stat().st_size == 0:
            report.error("MISSING_MESH", where, f"{relative} is empty")


def _check_sides(sides: dict, paired: bool, where: str, report: Report) -> None:
    allowed = {"left", "right"} if paired else {"mid"}
    if not set(sides) <= allowed:
        kind = "paired" if paired else "unpaired"
        report.error("SIDE_MISMATCH", where, f"a {kind} muscle takes {sorted(allowed)}, got {sorted(sides)}")


def _check_muscle(dataset: Path, muscle: dict, vocab: dict, report: Report) -> None:
    """Vocabulary and file checks. Only called for records that passed the schema."""
    who = muscle["id"]
    paired = muscle["paired"]["value"]
    if muscle["region"]["value"] not in vocab["regions"]:
        report.error("UNKNOWN_REGION", who, muscle["region"]["value"])
    for key in ("origins", "insertions"):
        for i, attachment in enumerate(muscle[key]):
            where = f"{who} {key}.{i}"
            if attachment["bone"]["value"] not in vocab["bones"]:
                report.error("UNKNOWN_BONE", where, attachment["bone"]["value"])
            if "coordinates" in attachment:
                _check_sides(attachment["coordinates"]["value"], paired, where, report)
    for i, action in enumerate(muscle["actions"]):
        where = f"{who} actions.{i}"
        joint, movement = action["joint"]["value"], action["movement"]["value"]
        _check_movement(joint, movement, vocab, where, report)
        if action["role"]["value"] not in vocab["roles"]:
            report.error("UNKNOWN_ROLE", where, action["role"]["value"])
    for area_id in muscle["training_areas"]["value"]:
        if area_id not in vocab["training_areas"]:
            report.error("UNKNOWN_AREA_ID", who, area_id)
    if "mesh" in muscle:
        _check_sides(muscle["mesh"]["value"], paired, who, report)
        _check_mesh(dataset, muscle["mesh"]["value"], who, report)


def _check_movement(joint, movement, vocab, where, report) -> None:
    if joint not in vocab["joints"]:
        report.error("UNKNOWN_JOINT", where, joint)
    if movement not in vocab["movements"]:
        report.error("UNKNOWN_MOVEMENT", where, movement)
    elif joint in vocab["joints"] and movement not in vocab["joints"][joint]:
        report.error("UNKNOWN_MOVEMENT", where, f"{movement} is not a movement of {joint}")


def _check_nerve_of(muscles: list[dict], report: Report) -> None:
    with_nerve = {m["id"] for m in muscles if "nerve" in m}
    parents = {m["id"]: m["parent"]["value"] for m in muscles if "parent" in m}
    for muscle in muscles:
        if "nerve_of" in muscle:
            target, node, seen = muscle["nerve_of"]["value"], muscle["id"], set()
            while (node := parents.get(node)) and node not in seen and node not in with_nerve:
                seen.add(node)
            if target != node or target not in with_nerve:
                report.error("BAD_NERVE_OF", muscle["id"], f"{target!r} is not its nearest parent with a nerve")


def _check_parents(muscles: list[dict], ids: set[str], report: Report) -> None:
    parents = {m["id"]: m["parent"]["value"] for m in muscles if "parent" in m}
    for child, parent in parents.items():
        if parent not in ids:
            report.error("DANGLING_PARENT", child, f"parent {parent!r} does not exist")
            continue
        seen, node = {child}, parent
        while node in parents:
            if node in seen:
                report.error("PARENT_CYCLE", child, "parent chain loops")
                break
            seen.add(node)
            node = parents[node]
        else:
            if node in seen:
                report.error("PARENT_CYCLE", child, "parent chain loops")


def read_canonical(path: Path, report: Report, regions: set[str] | None = None) -> tuple[list[str], set[str]]:
    """Every listed id, and those whose records are required (all, or the chosen regions)."""
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            # Only the id is checked against the data; other columns are the list's business.
            if "id" not in (reader.fieldnames or []):
                report.error("CANONICAL", path.name, "no id column")
                return [], set()
            if regions and "region" not in reader.fieldnames:
                report.error("CANONICAL", path.name, "no region column to filter on")
                return [], set()
            rows = list(reader)
            ids = [(row["id"] or "").strip() for row in rows]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        report.error("CANONICAL", str(path), str(exc))
        return [], set()
    if not ids:
        report.error("CANONICAL", path.name, "the list is empty")
    if "" in ids:
        report.error("CANONICAL", path.name, "a row has no id")
    seen = set()
    for muscle_id in ids:
        if muscle_id and muscle_id in seen:
            report.error("DUPLICATE_ID", path.name, f"{muscle_id} is listed twice")
        seen.add(muscle_id)
    listed = [i for i in dict.fromkeys(ids) if i]
    if not regions:
        return listed, set(listed)
    for region in sorted(regions - {r["region"] for r in rows}):
        report.error("CANONICAL", path.name, f"no muscle is listed in region {region!r}")
    return listed, {(r["id"] or "").strip() for r in rows if r["region"] in regions}


def _check_fixture_flags(report: Report, fixtures: bool) -> None:
    records = [(m["id"], m.get("fixture", False)) for m in report.muscles]
    records += [(f"source {k}", v.get("fixture", False)) for k, v in report.sources.items()]
    for who, flagged in records:
        looks_fixture = flagged or who.removeprefix("source ").startswith("fixture")
        if not fixtures and looks_fixture:
            report.error("FIXTURE_IN_REAL", who, "fixtures are not allowed in the real data set")
        elif fixtures and not (flagged and who.removeprefix("source ").startswith("fixture")):
            report.error("NOT_FIXTURE", who, "needs fixture: true and an id starting 'fixture'")


def _read_sources(dataset: Path, report: Report) -> None:
    single = dataset / "sources.json"
    if not single.is_file():
        report.error("MISSING_FIELD", str(dataset), "no sources.json")
    paths = [single] if single.is_file() else []
    for path in paths + sorted((dataset / "sources").glob("*.json")):
        document = _read_json(path, report)
        if document is None or not _check_schema(_schema("sources"), document, path.name, report):
            continue
        for key, value in document.items():
            # Two regions may cite the same page; they must describe it the same way.
            if report.sources.setdefault(key, value) != value:
                report.error("DUPLICATE_ID", path.name, f"source {key!r} is described differently elsewhere")


def validate(
    dataset: Path, canonical: Path, *, fixtures: bool = False, regions: set[str] | None = None
) -> Report:
    report = Report()
    vocab = load_vocab()
    if not (dataset / "muscles").is_dir():
        report.error("MISSING_FIELD", str(dataset), "no muscles/ folder")
        return report

    _read_sources(dataset, report)

    muscle_schema = _schema("muscle")
    seen: dict[str, str] = {}
    all_ids: set[str] = set()
    for path in sorted((dataset / "muscles").rglob("*.json")):
        name = path.relative_to(dataset).as_posix()
        document = _read_json(path, report)
        if document is None:
            continue
        muscle_id = document.get("id") if isinstance(document, dict) else None
        if isinstance(muscle_id, str):
            all_ids.add(muscle_id)
            if muscle_id in seen:
                report.error("DUPLICATE_ID", name, f"{muscle_id} is also in {seen[muscle_id]}")
                continue
            seen[muscle_id] = name
            if muscle_id != path.stem:
                report.error("FILENAME", name, f"file should be named {muscle_id}.json")
        _check_sources(document, name, report)
        if _check_schema(muscle_schema, document, name, report):
            report.muscles.append(document)
            _check_muscle(dataset, document, vocab, report)

    _check_parents(report.muscles, all_ids, report)
    _check_nerve_of(report.muscles, report)
    _check_skeleton_and_rig(dataset, vocab, report)
    _check_fixture_flags(report, fixtures)

    listed, required = read_canonical(canonical, report, regions)
    for muscle_id in listed:
        if muscle_id in required and muscle_id not in all_ids:
            report.error("ABSENT_MUSCLE", canonical.name, f"{muscle_id} has no record")
    for muscle_id in sorted(all_ids - set(listed)) if listed else []:
        report.warn("NOT_IN_CANONICAL", muscle_id, "not in the canonical list")

    for label, key in (("origin", "origins"), ("insertion", "insertions"), ("action", "actions")):
        count = sum(1 for m in report.muscles if not m[key])
        if count:
            report.warn("NO_DATA", "records", f"{count} with no {label} recorded")
    return report


def check_preview(dataset: Path) -> Report:
    """Check only what the shape preview shows: sources, bones and unlabelled shapes.

    Muscle records and the canonical list are not looked at, and passing this
    says nothing about them.
    """
    report = Report()
    vocab = load_vocab()
    for name in ("sources", "skeleton", "shapes"):
        if not (dataset / f"{name}.json").is_file():
            report.error("MISSING_FIELD", str(dataset), f"no {name}.json")
    if report.errors:
        return report
    document = _read_json(dataset / "sources.json", report)
    if document is not None and _check_schema(_schema("sources"), document, "sources.json", report):
        report.sources = document
    # Not the rig: it cites sources a shape set need not carry, and validate() checks it.
    _check_skeleton_and_rig(dataset, vocab, report, names=("skeleton",))
    shapes = _read_json(dataset / "shapes.json", report)
    if shapes is not None and _check_schema(_schema("shapes"), shapes, "shapes.json", report):
        report.shapes = shapes
        seen = set()
        for shape in shapes:
            if shape["file"] in seen:
                report.error("DUPLICATE_ID", "shapes.json", shape["file"])
            seen.add(shape["file"])
            if shape["release"] not in report.sources:
                report.error("UNKNOWN_SOURCE", "shapes.json", shape["release"])
            _check_mesh(dataset, {shape["side"]: shape["mesh"]}, f"shapes.json {shape['file']}", report)
    return report


def _check_skeleton_and_rig(dataset: Path, vocab: dict, report: Report,
                            names: tuple = ("skeleton", "rig")) -> None:
    shapes: set[str] = set()
    for name in names:
        path = dataset / f"{name}.json"
        if not path.is_file():
            continue
        document = _read_json(path, report)
        if document is None:
            continue
        _check_sources(document, path.name, report)
        if not _check_schema(_schema(name), document, path.name, report):
            continue
        setattr(report, name, document)
        if name == "rig":
            rig_checks.check(document, vocab, shapes, report)
            continue
        for i, item in enumerate(document):
            where = f"{path.name} {i}"
            if item["bone"] not in vocab["bones"]:
                report.error("UNKNOWN_BONE", where, item["bone"])
            _check_mesh(dataset, item["mesh"]["value"], where, report)
            for mesh in item["mesh"]["value"].values():
                shapes.update((item["bone"], f"{item['bone']}:{Path(mesh).stem}"))

