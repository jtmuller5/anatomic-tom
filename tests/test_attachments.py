"""The computed attachments (data/atlas/attachments.json), one test per muscle.

    uv run --group mesh pytest tests/test_attachments.py
"""

import collections
import json
import shutil
import subprocess
import warnings

import pytest

from atlas.paths import ATLAS, ROOT

trimesh = pytest.importorskip("trimesh", reason="needs `uv run --group mesh`")

import numpy as np  # noqa: E402

from scipy.spatial import cKDTree  # noqa: E402

from atlas import attach, attach_extent  # noqa: E402
from atlas.attach_geom import Meshes  # noqa: E402
from atlas.attachments import doubts  # noqa: E402

FILE = ATLAS / "attachments.json"
if not FILE.exists():
    pytest.skip("run tools/attach.py first", allow_module_level=True)
DATA = json.loads(FILE.read_text())
PATCHES: dict[str, list[dict]] = collections.defaultdict(list)
for _patch in DATA["patches"]:
    PATCHES[_patch["muscle"]].append(_patch)
NONE: dict[str, list[dict]] = collections.defaultdict(list)
for _row in DATA["none"]:
    NONE[_row["muscle"]].append(_row)
HERE = {path.stem: json.loads(path.read_text()) for path in (ATLAS / "muscles").rglob("*.json")}


def records_used() -> dict:
    """The records at the commits the file says it was made from (those here when a commit is gone)."""
    records = dict(HERE)
    for region, info in DATA["records"].items():
        try:
            names = attach.git("ls-tree", "-r", "--name-only", info["commit"], f"data/atlas/muscles/{region}")
        except subprocess.CalledProcessError:
            continue
        for name in names.split():
            records[name.rsplit("/", 1)[1][:-5]] = json.loads(attach.git("show", f"{info['commit']}:{name}"))
    return records


RECORDS = records_used()


@pytest.fixture(scope="module")
def atlas():
    if not shutil.which("node") or not (ROOT / "node_modules").is_dir():
        pytest.skip("needs node and `npm ci` to decode the meshes")
    return attach.Atlas(Meshes())     # only the bones are needed, so any set of shape links will do


def test_file_says_these_are_computed():
    assert "computed" in DATA["note"].lower() and "measured" in DATA["note"]
    source = json.loads((ATLAS / "sources" / "attachments.json").read_text())[DATA["source"]]
    assert "BodyParts3D" in source["attribution"] and "not measured" in source["title"]


@pytest.mark.parametrize("muscle", sorted(PATCHES))
def test_patches(atlas, muscle):
    sided: dict[tuple, dict] = collections.defaultdict(dict)
    for p in PATCHES[muscle]:
        where = f"{p['side']} {p['role']} {p['bone']}"
        # On the named bone, and on the right side.
        paths = [path for name in p["record_bones"] for path in atlas.resolve(name, p["side"])]
        path = next((path for path in paths if path.endswith(f"/{p['bone_fma']}.glb")), None)
        assert path, f"{where}: {p['bone_fma']} is not a shape of {p['record_bones']}"
        assert atlas.bone_of[path] == p["bone"], where
        vertices = np.array(p["vertices"])
        bone = atlas.meshes.load(path)
        patch = trimesh.Trimesh(vertices, p["triangles"], process=False)
        # Corners and insides alike: a triangle that cuts under a curved bone would be hidden by it.
        spread = np.vstack([vertices, patch.triangles_center, patch.sample(100)])
        assert trimesh.proximity.closest_point(bone, spread)[1].max() < 0.0005, f"{where}: off the bone"
        assert trimesh.proximity.closest_point(patch, [p["point"]])[1][0] < 0.001, f"{where}: point off patch"
        if p["side"] != "mid":
            assert p["point"][0] * (1 if p["side"] == "left" else -1) > -0.005, f"{where}: wrong side"
        # Doubtful ones are marked, with the reason.
        assert p["confidence"] in ("high", "medium", "low")
        assert p["confidence"] == "high" or p["why"], where
        if p["side"] != "mid" and (p.get("mirror_mm") is None or p["mirror_mm"] > attach.MIRROR * 1000):
            assert p["confidence"] == "low", f"{where}: left and right disagree"
        if any(c["mm"] > 15 for c in p["landmarks"]):
            assert p["confidence"] == "low", f"{where}: far from its landmark"
        sided[p["side"], p["bone_fma"]][p["role"]] = p
    for key, pair in sided.items():
        if len(pair) == 2:
            assert attach.overlap(pair["origin"], pair["insertion"]) <= 0.5, f"{key}: origin is the insertion"


@pytest.mark.parametrize("muscle", sorted(RECORDS))
def test_every_recorded_attachment_is_placed_or_explained(muscle):
    record = RECORDS[muscle]
    for side in ("left", "right") if record["paired"]["value"] else ("mid",):
        for role, key in attach.ROLES:
            for index, entry in enumerate(record[key]):
                placed = [p for p in PATCHES[muscle] if (p["side"], p["role"]) == (side, role)
                          and index in p["entries"]]
                explained = [n for n in NONE[muscle]
                             if (n["side"], n["role"], n["entry"]) == (side, role, index)]
                assert placed or explained, f"{side} {role} {index} is missing"
                assert all(entry["bone"]["value"] in p["record_bones"] for p in placed), f"{side} {role} {index}"


def test_warn_when_records_here_have_moved_on():
    ends = lambda r: [(key, e["bone"]["value"], (e.get("landmark") or {}).get("value"))
                      for _, key in attach.ROLES for e in r[key]]
    stale = sorted(i for i, record in HERE.items() if i not in RECORDS or ends(record) != ends(RECORDS[i]))
    if stale:
        warnings.warn(f"attachments.json and the records here differ for {len(stale)} muscles: "
                      f"run tools/attach.py ({stale[:5]})")


@pytest.mark.parametrize("muscle", sorted(PATCHES))
def test_left_and_right_agree(muscle):
    """A bone never has one colour on the left and the other on the right, and a mark on one side only
    says why the other side has none."""
    roles: dict[str, dict[str, set]] = collections.defaultdict(lambda: collections.defaultdict(set))
    for p in PATCHES[muscle]:
        roles[p["bone"]][p["side"]].add(p["role"])
    for bone, by_side in roles.items():
        left, right = by_side.get("left", set()), by_side.get("right", set())
        assert not (left - right and right - left), f"{bone}: left {sorted(left)}, right {sorted(right)}"
        for role in left ^ right:
            other = "right" if role in left else "left"
            assert any((n["side"], n["role"], n["bone"]) == (other, role, bone) for n in NONE[muscle]), \
                f"{bone}: {role} has no mark on the {other} and no reason"


@pytest.mark.parametrize("muscle", sorted(PATCHES))
def test_marks_stay_on_the_part_named(atlas, muscle):
    record = RECORDS[muscle]
    for p in PATCHES[muscle]:
        # A numbered rib or vertebra is one the record names, whatever the confidence.
        assert any(attach_extent.named_member(p["bone"], record[p["role"] + "s"][i]) for i in p["entries"]), \
            f"{p['side']} {p['role']} {p['bone']} is not named by the record"
        if p["confidence"] == "low":
            continue
        entries = [record[p["role"] + "s"][i] for i in p["entries"]]
        bone = next(atlas.meshes.fine(q) for paths in atlas.bones.values() for q in paths
                    if q.rsplit("/", 1)[1].startswith(p["bone_fma"] + "."))
        allowed, _ = attach_extent.inside(bone, p["bone"], entries)
        if allowed is None:
            continue
        points = trimesh.Trimesh(p["vertices"], p["triangles"], process=False).sample(200, seed=0)
        share = float((~allowed[cKDTree(bone.vertices).query(points)[1]]).mean())
        assert share <= 0.1, f"{p['side']} {p['role']} {p['bone']}: {share:.0%} outside the part the record names"


@pytest.mark.parametrize("words, bone, spans", [
    ("The outer knob at the top and the upper half to two thirds of the shaft.", "tibia", [(0.0, 2 / 3)]),
    ("Middle third of the back of the radius.", "radius", [(1 / 3, 2 / 3)]),
    ("Upper two thirds of the outer ridge above the elbow.", "humerus", None),
    ("Outer edge of the ridge down the back, in its upper half.", "femur", None),
])
def test_words_to_a_part_of_the_bone(words, bone, spans):
    found, lost = attach_extent.window(bone, "", words)
    assert lost == (spans is None)
    assert spans is None and found is None or np.allclose(found, spans)


@pytest.mark.parametrize("group, words, numbers", [
    ("ribs", "First rib at its junction with its cartilage.", {1}),
    ("ribs", "Lower nine or ten ribs.", set(range(3, 13))),
    ("ribs", "Ribs 3 to 5, upper edge.", {3, 4, 5}),
    ("ribs", "Long slip that skips a rib and reaches the second one below.", None),
    ("thoracic_vertebrae", "Side processes of T6 to T10.", set(range(6, 11))),
    ("thoracic_vertebrae", "T1 down to T5 or T6.", set(range(1, 7))),
    ("cervical_vertebrae", "Joint processes of the three vertebrae above C7.", {4, 5, 6}),
    ("cervical_vertebrae", "The lower six neck vertebrae.", set(range(2, 8))),
])
def test_words_to_members_of_a_group(group, words, numbers):
    assert attach_extent.members(group, "", words) == numbers


def test_every_approximate_patch_tells_the_reader_why():
    silent = sorted({p["why"] for p in DATA["patches"] if p["confidence"] == "low" and not doubts(p)})
    assert not silent, silent
