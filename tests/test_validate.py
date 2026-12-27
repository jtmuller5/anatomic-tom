"""One test per rule: a clean data set, broken in one way, must report that code."""

import csv
import subprocess
import sys
import gzip
import json
import re
from pathlib import Path

import numpy as np
import pytest

from types import SimpleNamespace

from atlas import attachments
from atlas import rig as rig_checks
from atlas.__main__ import main
from atlas.link import check
from atlas.validate import load_vocab, validate

HEADER = "id,english_name,latin_name,region,paired,parent,source\n"


def s(value, source="test_source"):
    return {"value": value, "source": source}


def record(muscle_id="m_one", **changes):
    attachment = {"bone": s("humerus"), "landmark": s("landmark"), "text": s("text"),
                  "coordinates": s({"left": [0, 1, 0]})}
    out = {
        "id": muscle_id, "name": s("Name"), "latin_name": s("Nomen"), "region": s("arm"),
        "paired": s(True), "origins": [attachment], "insertions": [json.loads(json.dumps(attachment))],
        "actions": [{"joint": s("elbow"), "movement": s("flexion"), "role": s("unspecified")}],
        "mesh": s({"left": "meshes/a.glb"}), "training_areas": s(["biceps"]),
    }
    out.update(changes)
    return out


class Data:
    """A small valid data set on disk that a test can break."""

    def __init__(self, root: Path):
        self.root = root / "data"
        (self.root / "muscles").mkdir(parents=True)
        (self.root / "meshes").mkdir()
        (self.root / "meshes/a.glb").write_bytes(b"glTF")
        self.canonical = root / "canonical.csv"
        self.canonical.write_text(HEADER + "m_one,Name,Nomen,arm,true,,src\n")
        self.write("sources.json", {"test_source": {"title": "Test", "licence": "CC0"}})
        self.save(record())

    def write(self, path, value):
        (self.root / path).write_text(json.dumps(value))

    def save(self, muscle, filename=None):
        self.write(f"muscles/{filename or muscle['id']}.json", muscle)

    def codes(self, **kwargs):
        return validate(self.root, self.canonical, **kwargs).codes()


@pytest.fixture
def data(tmp_path):
    return Data(tmp_path)


def test_valid_data_passes(data):
    report = validate(data.root, data.canonical)
    assert report.errors == [] and report.warnings == []


@pytest.mark.parametrize("key", ["id", "name", "latin_name", "region", "paired", "origins",
                                 "insertions", "actions", "training_areas"])
def test_missing_required_field(data, key):
    muscle = record()
    del muscle[key]
    data.save(muscle, filename="m_one")
    assert "MISSING_FIELD" in data.codes()


@pytest.mark.parametrize("key", ["bone", "landmark", "text"])
def test_missing_attachment_field(data, key):
    muscle = record()
    del muscle["origins"][0][key]
    data.save(muscle)
    assert data.codes() == {"MISSING_FIELD"}


def _fields(node, path=()):
    """Paths of every {value, source} object in a record."""
    if isinstance(node, dict) and "source" in node:
        yield path
    elif isinstance(node, (dict, list)):
        for key, child in node.items() if isinstance(node, dict) else enumerate(node):
            yield from _fields(child, (*path, key))


@pytest.mark.parametrize("breakage", ["removed", "empty", "bare value"])
@pytest.mark.parametrize("path", list(_fields(record(parent=s("m_one"), nerve=s("n")))),
                         ids=lambda p: ".".join(map(str, p)))
def test_every_field_needs_a_source(data, path, breakage):
    muscle = record(parent=s("m_one"), nerve=s("n"))
    node = muscle
    for key in path[:-1]:
        node = node[key]
    if breakage == "removed":
        del node[path[-1]]["source"]
    elif breakage == "empty":
        node[path[-1]]["source"] = ""
    else:
        node[path[-1]] = node[path[-1]]["value"]
    data.save(muscle)
    assert "NO_SOURCE" in data.codes()


def test_unknown_source(data):
    data.save(record(name=s("Name", "nowhere")))
    assert data.codes() == {"UNKNOWN_SOURCE"}


@pytest.mark.parametrize("field,value,code", [
    ("bone", "funny_bone", "UNKNOWN_BONE"),
    ("joint", "elbows", "UNKNOWN_JOINT"),
    ("movement", "wiggle", "UNKNOWN_MOVEMENT"),
    ("movement", "pronation", "UNKNOWN_MOVEMENT"),  # real movement, wrong joint
    ("role", "boss", "UNKNOWN_ROLE"),
])
def test_unknown_vocabulary(data, field, value, code):
    muscle = record()
    target = muscle["origins"][0] if field == "bone" else muscle["actions"][0]
    target[field] = s(value)
    data.save(muscle)
    assert data.codes() == {code}


def test_unknown_region(data):
    data.save(record(region=s("elbowish")))
    assert data.codes() == {"UNKNOWN_REGION"}


def test_unknown_area_id(data):
    data.save(record(training_areas=s(["biceps", "wings"])))
    assert data.codes() == {"UNKNOWN_AREA_ID"}


def test_duplicate_id(data):
    (data.root / "muscles/sub").mkdir()
    data.save(record(), filename="sub/m_one")
    assert data.codes() == {"DUPLICATE_ID"}


def test_duplicate_id_in_canonical(data):
    data.canonical.write_text(data.canonical.read_text() + "m_one,Name,Nomen,arm,true,,src\n")
    assert data.codes() == {"DUPLICATE_ID"}


def test_duplicate_json_key(data):
    (data.root / "muscles/m_one.json").write_text('{"id": "m_one", "id": "m_one"}')
    assert "DUPLICATE_KEY" in data.codes()


def test_bad_json(data):
    (data.root / "muscles/m_one.json").write_text("{")
    assert "BAD_JSON" in data.codes()


def test_filename_must_match_id(data):
    (data.root / "muscles/m_one.json").rename(data.root / "muscles/other.json")
    assert data.codes() == {"FILENAME"}


def test_dangling_parent(data):
    data.save(record(parent=s("m_gone")))
    assert data.codes() == {"DANGLING_PARENT"}


def test_parent_cycle(data):
    data.save(record(parent=s("m_one")))
    assert data.codes() == {"PARENT_CYCLE"}


def test_missing_mesh_file(data):
    (data.root / "meshes/a.glb").unlink()
    assert data.codes() == {"MISSING_MESH"}


def test_mesh_outside_data_set(data):
    (data.root.parent / "out.glb").write_bytes(b"glTF")
    data.save(record(mesh=s({"left": "../out.glb"})))
    assert data.codes() == {"BAD_MESH_PATH"}


def test_side_mismatch(data):
    data.save(record(mesh=s({"mid": "meshes/a.glb"})))
    assert data.codes() == {"SIDE_MISMATCH"}


def test_nerve_of_must_point_at_the_parent_with_a_nerve(data):
    data.save(record(nerve_of=s("m_one")))  # not a parent, and it has no nerve
    assert data.codes() == {"BAD_NERVE_OF"}


def test_a_part_of_a_part_points_past_a_parent_without_a_nerve(data):
    data.canonical.write_text(data.canonical.read_text() +
                              "m_part,P,P,arm,true,m_one,src\nm_sub,S,S,arm,true,m_part,src\n")
    data.save(record(nerve=s("A nerve")))
    data.save(record("m_part", parent=s("m_one")))
    data.save(record("m_sub", parent=s("m_part"), nerve_of=s("m_one")))
    assert "BAD_NERVE_OF" not in data.codes()


def test_absent_canonical_muscle(data):
    data.canonical.write_text(data.canonical.read_text() + "m_two,Two,Duo,arm,true,,src\n")
    assert data.codes() == {"ABSENT_MUSCLE"}


@pytest.mark.parametrize("text", ["", "name\nx\n", HEADER])
def test_unusable_canonical_list(data, text):
    data.canonical.write_text(text)
    assert data.codes() == {"CANONICAL"}


def test_missing_canonical_file(data):
    data.canonical.unlink()
    assert data.codes() == {"CANONICAL"}


@pytest.mark.parametrize("change", ["record flag", "record id", "source flag"])
def test_fixtures_refused_in_real_data(data, change):
    if change == "record flag":
        data.save(record(fixture=True))
    elif change == "record id":
        (data.root / "muscles/m_one.json").unlink()
        data.save(record("fixture_x"))
    else:
        data.write("sources.json", {"test_source": {"title": "T", "licence": "x", "fixture": True}})
    assert "FIXTURE_IN_REAL" in data.codes()


def test_real_record_refused_as_fixture(data):
    assert data.codes(fixtures=True) == {"NOT_FIXTURE"}


def test_skeleton_and_rig_are_checked(data):
    data.write("skeleton.json", [{"bone": "funny_bone", "mesh": s({"mid": "meshes/no.glb"})}])
    step = {"chain": "a", "turn": s(1), "pivot": s({"mid": [0, 0, 0]}), "axis": s({"mid": [1, 0, 0]}, "")}
    data.write("rig.json", {"chains": {"a": s(["radius"])}, "unplayed": [], "movements": [
        {"joint": "elbow", "movement": "pronation", "range": None, "plays": {"value": 1, "unit": "deg", "source": "x"}, "sides": "bone", "steps": [step]}]})
    assert {"UNKNOWN_BONE", "MISSING_MESH", "NO_SOURCE"} <= data.codes()


def test_shipped_fixtures_pass_and_are_refused_as_real():
    root = Path(__file__).resolve().parent.parent / "data/fixtures"
    assert validate(root, root / "canonical.csv", fixtures=True).errors == []
    assert "FIXTURE_IN_REAL" in validate(root, root / "canonical.csv").codes()


def test_command_exit_codes_and_build(data, tmp_path, capsys):
    args = [str(data.root), str(data.canonical)]
    out = tmp_path / "out"
    assert main(["build", *args, "--out", str(out)]) == 0
    assert (out / "atlas.json").is_file()
    assert gzip.decompress((out / "muscles.pack.bin").read_bytes()) == b"glTF"
    data.save(record(region=s("x")))
    assert main(["validate", *args]) == 1
    assert "UNKNOWN_REGION" in capsys.readouterr().out


def test_build_will_not_delete_a_foreign_folder(data, tmp_path):
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep/file").write_text("x")
    with pytest.raises(ValueError):
        main(["build", str(data.root), str(data.canonical), "--out", str(tmp_path / "keep")])
    assert (tmp_path / "keep/file").exists()




def test_committed_rig_is_what_the_fit_script_builds():
    pytest.importorskip("scipy")
    pytest.importorskip("trimesh")
    root = Path(__file__).resolve().parent.parent
    run = subprocess.run([sys.executable, str(root / "tools/fit_rig.py"), "--check"],
                         cwd=root, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr


def test_the_big_joints_stay_together():
    """Limits on the committed joint check (tools/check_joints.py writes it)."""
    path = Path(__file__).resolve().parent.parent / "data/rig/joint-check.csv"
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    held = [r for r in rows if r["pair"] in ("hip", "shoulder", "elbow, ulna", "knee", "ankle", "finger base 2")]
    assert len(held) > 20
    for r in held:
        assert float(r["gap_mm"]) <= 5, r
        assert float(r["overlap_mm"]) <= 12, r


def test_muscles_hold_together_in_the_strength_movements():
    """Limits on the committed muscle check (tools/check_muscles.mjs writes it)."""
    path = Path(__file__).resolve().parent.parent / "data/rig/muscle-check.csv"
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 30
    for r in rows:
        assert float(r["torn_percent"]) < 2, r
        assert float(r["inside_percent"]) < 0.3, r


def test_no_movement_that_plays_holds_the_other_end_still():
    """The viewer moves the head, jaw or limb, never the trunk under it. A record that
    says an action works from above must therefore be one that does not play."""
    atlas = Path(__file__).resolve().parent.parent / "data/atlas"
    plays = {(m["joint"], m["movement"]) for m in json.loads((atlas / "rig.json").read_text())["movements"]}
    for path in (atlas / "muscles").rglob("*.json"):
        for action in json.loads(path.read_text())["actions"]:
            note = action.get("text", {}).get("value", "").lower()
            if "from above" in note or "head fixed" in note:
                assert (action["joint"]["value"], action["movement"]["value"]) not in plays, path.name


def test_attachment_patches_are_cut_up_per_muscle_and_checked(tmp_path):
    patch = {"muscle": "a", "side": "left", "role": "origin", "bone": "scapula", "bone_fma": "F1",
             "entries": [0], "confidence": "high", "point": [0, 0, 0],
             "vertices": [[0, 0, 0], [0, 1, 0], [1, 0, 0]], "triangles": [[0, 1, 2]], "why": "not needed"}
    document = {"source": "s", "note": "n", "patches": [patch], "none": []}
    (tmp_path / "attachments.json").write_text(json.dumps(document))
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(ValueError, match="not in the sources"):
        attachments.write(tmp_path, out, {"a", "b"}, {"scapula:F1"}, set())
    said = attachments.write(tmp_path, out, {"a", "b"}, {"scapula:F1"}, {"s"})
    assert said == {"source": "s", "note": "n", "muscles": ["a"]}
    written = json.loads((out / "attachments/a.json").read_text())
    assert written["patches"][0]["bone_fma"] == "F1" and "why" not in written["patches"][0]
    broken = document | {"patches": [patch | {"bone_fma": "F2", "triangles": [[0, 1, 9]]}]}
    assert len(attachments.problems(broken, {"a"}, {"scapula:F1"})) == 2


def test_a_value_of_our_own_needs_an_explanation():
    report = SimpleNamespace(sources={"own_x": {"title": "t"}}, found=[])
    report.error = lambda code, *_: report.found.append(code)
    rig_checks.check({"chains": {"a": {"value": ["radius"], "source": "own_x"}}, "movements": [], "unplayed": []},
                     {"bones": ["radius"], "joints": {}}, set(), report)
    assert report.found == ["NO_EXPLANATION"]


def test_every_everyday_name_finds_real_muscles():
    aliases = load_vocab()["aliases"]
    names = [name for alias in aliases for name in alias["names"]]
    assert len(names) == len(set(names))
    assert all(name == " ".join(name.lower().replace("_", " ").replace("-", " ").split()) for name in names)
    records = {m["id"]: m for f in (Path(__file__).parents[1] / "data/atlas/muscles").rglob("*.json")
               for m in [json.loads(f.read_text())]}
    for alias in aliases:
        ids = alias["muscles"]
        assert len(ids) == len(set(ids)), alias["names"]
        assert [i for i in ids if i not in records] == [], alias["names"]
        assert ids or alias["note"], alias["names"]


def test_training_area_names_find_every_muscle_tagged_with_them():
    vocab = load_vocab()
    by_name = {name: alias for alias in vocab["aliases"] for name in alias["names"]}
    records = [json.loads(f.read_text()) for f in (Path(__file__).parents[1] / "data/atlas/muscles").rglob("*.json")]
    for training_areas in vocab["training_areas"]:
        tagged = {m["id"] for m in records if training_areas in (m.get("training_areas", {}).get("value") or [])}
        assert tagged - set(by_name[training_areas.replace("_", " ")]["muscles"]) == set(), training_areas


def test_every_joint_has_a_phrase_in_plain_words():
    vocab = load_vocab()
    assert sorted(vocab["joint_phrases"]) == sorted(vocab["joints"])


def test_tap_through_names_muscles_we_have():
    ids = {f.stem for f in (Path(__file__).parents[1] / "data/atlas/muscles").rglob("*.json")}
    for pair in load_vocab()["tap-through"]:
        assert {pair["through"], pair["to"]} <= ids and pair["reason"]


def test_the_arms_hang_while_the_shoulder_girdle_moves():
    """A shrug is not a side raise: the upper arm keeps the way it points."""
    rig = json.loads((Path(__file__).parents[1] / "data/atlas/rig.json").read_text())
    girdle = [m for m in rig["movements"] if m["joint"] == "scapulothoracic" and m["steps"]]
    assert {m["movement"] for m in girdle} == {"elevation", "protraction", "retraction", "upward_rotation"}
    for move in girdle:
        for side in ("left", "right"):
            turned = np.eye(3)
            for step in move["steps"]:
                if "humerus" in _members(rig["chains"], step["chain"]):
                    turned = turned @ _turn(step["axis"]["value"][side], step["turn"]["value"])
            down = turned @ np.array([0.0, -1.0, 0.0])
            off = np.degrees(np.arccos(np.clip(-down[1], -1, 1)))
            assert off < 8, (move["movement"], side, off)


def _members(chains, name):
    value = chains[name]["value"]
    return [x for part in value for x in (_members(chains, part[1:]) if part.startswith("@") else [part])]


def _turn(axis, degrees):
    x, y, z = np.asarray(axis) / np.linalg.norm(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.radians(degrees)
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def test_shapes_are_counted_after_they_are_joined_to_the_records():
    """Not "339 with no 3D shape", which reads as if the body were missing."""
    root = Path(__file__).parents[1]
    report = check(root / "data/atlas", root / "data/canonical/muscles.csv", partial=True)
    said = [w.message for w in report.warnings if "no 3D shape" in w.message]
    records = len(list((root / "data/atlas/muscles").rglob("*.json")))
    assert len(said) == 1 and 0 < int(said[0].split()[0]) < records / 2
