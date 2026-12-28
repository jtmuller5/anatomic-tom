"""The manifest and the release folder."""

import json
import re
import shutil
import subprocess
import sys

import pytest
from jsonschema import Draft202012Validator

from atlas import release
from atlas.paths import ROOT


@pytest.fixture
def tree(tmp_path):
    """A small repository: one record, one vocabulary file and their sources."""
    for path, value in {
        "VERSION": "0.1.0",
        "data/atlas/sources.json": {"book": {"title": "A book", "licence": "Public domain"}},
        "data/atlas/sources/release.json": {"atlas_own": {"title": "Ours", "licence": "none yet"}},
        "data/atlas/muscles/a.json": {"id": "a", "name": {"value": "A", "source": "book"}},
        "vocab/roles.json": ["agonist"],
    }.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(value if isinstance(value, str) else json.dumps(value))
    (tmp_path / release.MANIFEST).write_text(release.text(release.make(tmp_path)))
    return tmp_path


def codes(root):
    return {(code, where) for code, where, _ in release.check(root)}


def test_a_fresh_manifest_passes(tree):
    assert codes(tree) == set()


def test_a_file_with_no_entry_fails(tree):
    (tree / "vocab/new.json").write_text("[]")
    assert codes(tree) == {("NOT_IN_MANIFEST", "vocab/new.json")}


@pytest.mark.parametrize("field, value, code", [("sources", [], "NO_SOURCE"), ("licence", "", "NO_LICENCE"),
                                                ("sources", ["nobody"], "UNKNOWN_SOURCE")])
def test_a_missing_source_or_licence_fails(tree, field, value, code):
    manifest = json.loads((tree / release.MANIFEST).read_text())
    manifest["parts"][0][field] = value
    (tree / release.MANIFEST).write_text(release.text(manifest))
    assert code in {c for c, _ in codes(tree)}


def test_a_record_citing_nothing_gets_no_source(tree):
    (tree / "data/atlas/muscles/a.json").write_text('{"id": "a"}')
    (tree / release.MANIFEST).write_text(release.text(release.make(tree)))
    assert ("NO_SOURCE", "data/atlas/muscles/a.json") in codes(tree)


def test_a_part_keeps_its_version_until_it_changes(tree):
    (tree / "VERSION").write_text("0.2.0")
    (tree / "vocab/roles.json").write_text('["agonist", "synergist"]')
    versions = {e["path"]: e["version"] for e in release.make(tree)["parts"]}
    assert versions["vocab/roles.json"] == "0.2.0" and versions["data/atlas/muscles/a.json"] == "0.1.0"


def test_the_committed_manifest_is_current():
    assert release.check() == []
    assert (ROOT / release.MANIFEST).read_text() == release.text(release.make())


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return [release.write(tmp_path_factory.mktemp(name)) for name in ("one", "two")]


def test_the_same_input_gives_the_same_release(built):
    one, two = ({p.relative_to(f).as_posix(): release.digest(p) for p in f.rglob("*") if p.is_file()}
                for f in built)
    assert one == two


def test_the_release_lists_every_file_it_holds(built):
    folder = built[0]
    listed = {e["path"]: e for e in json.loads((folder / "manifest.json").read_text())["parts"]}
    held = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} - {"manifest.json"}
    assert set(listed) == held
    known = json.loads((folder / "data/sources.json").read_text())
    for name, entry in listed.items():
        assert entry["licence"] and entry["sources"] and set(entry["sources"]) <= set(known), name
        assert entry["sha256"] == release.digest(folder / name)


@pytest.mark.parametrize("schema, document", [("manifest", "manifest.json"), ("attachments", "data/attachments.json"),
                                              ("skeleton-definition", "data/skeleton/skeleton.json")])
def test_the_release_fits_its_schema(built, schema, document):
    checker = Draft202012Validator(json.loads((built[0] / "schema" / f"{schema}.schema.json").read_text()))
    assert not list(checker.iter_errors(json.loads((built[0] / document).read_text())))[:3]


def test_the_example_runs_from_the_release_folder_alone(built, tmp_path):
    folder = shutil.copytree(built[0], tmp_path / "elsewhere")
    done = subprocess.run([sys.executable, "-I", "examples/load_muscle.py", "brachialis_muscle"], cwd=folder,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "origin: humerus" in done.stdout and "attachment left" in done.stdout and "vertices" in done.stdout


@pytest.mark.parametrize("schema, document", [("muscle", "data/muscles.json"), ("skeleton", "data/bones.json"),
                                              ("shapes", "data/shapes.json"), ("rig", "data/rig.json"),
                                              ("sources", "data/sources.json")])
def test_the_older_schemas_fit_the_release_files_named_in_its_readme(built, schema, document):
    checker = Draft202012Validator(json.loads((built[0] / "schema" / f"{schema}.schema.json").read_text()))
    value = json.loads((built[0] / document).read_text())
    for one in value if schema == "muscle" else [value]:
        assert not list(checker.iter_errors(one))[:3]


def test_release_meshes_are_plain_gltf(built):
    data = next((built[0] / "meshes/bones").glob("*.glb")).read_bytes()
    head = data[20:20 + int.from_bytes(data[12:16], "little")]
    assert "extensionsUsed" not in json.loads(head)


# ---- terms that are not settled must not be passed on

def shipped(folder):
    return json.loads((folder / "manifest.json").read_text())["parts"]


def test_the_release_holds_nothing_with_unsettled_terms(built):
    folder = built[0]
    known = release.sources()
    named = json.loads((folder / "data/sources.json").read_text())
    for entry in shipped(folder):
        texts = [entry["licence"]] + [known[s].get(k, "") for s in entry["sources"] for k in ("licence", "note")]
        assert not any("not settled" in t.lower() for t in texts), entry["path"]
    assert (folder / "data/skeleton/characters/atlas_man.json").is_file()


def test_the_released_documents_name_only_files_that_are_there(built):
    folder = built[0]
    for document in folder.rglob("*.md"):
        for path in re.findall(r"`((?:data|meshes|examples|schema)/[^`<>* ]+)`", document.read_text()):
            assert (folder / path).exists(), f"{document.name} names {path}"


@pytest.fixture
def copy(tmp_path):
    """Our own repository, as far as a release reads it."""
    for name in ("data", "docs", "vocab", "schema"):
        shutil.copytree(ROOT / name, tmp_path / "repo" / name)
    for name in ("VERSION", "CHANGELOG.md", "LICENSE-DATA"):
        shutil.copyfile(ROOT / name, tmp_path / "repo" / name)
    return tmp_path / "repo"


@pytest.mark.parametrize("field", ["licence", "note"])
def test_a_source_with_unsettled_terms_stops_the_release(copy, tmp_path, field):
    path = copy / "data/atlas/sources/release.json"
    known = json.loads(path.read_text())
    known["ta2_terms"][field] = "Reuse terms not settled"
    path.write_text(json.dumps(known))
    (copy / release.MANIFEST).write_text(release.text(release.make(copy)))
    with pytest.raises(SystemExit, match="data/muscle-list.csv"):
        release.write(tmp_path / "out", copy)
    assert not list((tmp_path / "out").iterdir())


def test_a_manifest_entry_with_unsettled_terms_stops_the_release(copy, tmp_path):
    manifest = json.loads((copy / release.MANIFEST).read_text())
    next(e for e in manifest["parts"] if e["path"] == "data/rig/movements.csv")["licence"] = release.UNSETTLED
    (copy / release.MANIFEST).write_text(release.text(manifest))
    with pytest.raises(SystemExit, match="data/movements.csv"):
        release.write(tmp_path / "out", copy)
