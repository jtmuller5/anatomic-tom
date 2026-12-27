"""The import's own checks, on tiny made-up shapes. None of this needs the download."""

import json
import shutil
from pathlib import Path

import pytest

trimesh = pytest.importorskip("trimesh", reason="needs: uv sync --group mesh")
np = pytest.importorskip("numpy")

from atlas import bp3d
from atlas.bonemap import bone_id, side_of
from atlas.meshio import components, distance, read_obj
from atlas.reduce import reduce
from atlas.validate import check_preview, load_vocab, validate
from tools.import_bp3d import ROTATE, check_sides, pick_side

ROOT = Path(__file__).resolve().parent.parent


def obj(mesh) -> bytes:
    lines = ["mtllib /etc/passwd", "# Concept ID : FMA1"]
    lines += [f"v {x} {y} {z}" for x, y, z in mesh.vertices]
    lines += [f"f {a + 1}//1 {b + 1}//1 {c + 1}//1" for a, b, c in mesh.faces]
    return "\n".join(lines).encode()


def test_read_obj_takes_only_geometry():
    mesh = read_obj(obj(trimesh.creation.box()))
    assert (len(mesh.vertices), len(mesh.faces)) == (8, 12)


@pytest.mark.parametrize("text", [b"", b"v 0 0 0\nf 1 2 3\n", b"v nan 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"])
def test_read_obj_refuses_bad_geometry(text):
    with pytest.raises(ValueError):
        read_obj(text)


def test_rotation_does_not_mirror():
    assert np.linalg.det(ROTATE) == pytest.approx(1)
    # Source up (+Z) becomes +Y, source front (-Y) becomes +Z, left (+X) stays.
    assert (ROTATE @ [0, 0, 1]).tolist() == [0, 1, 0]
    assert (ROTATE @ [0, -1, 0]).tolist() == [0, 0, 1]
    assert (ROTATE @ [1, 0, 0]).tolist() == [1, 0, 0]


def test_reduce_keeps_a_thin_strand_and_every_piece():
    strand = trimesh.creation.capsule(height=0.3, radius=0.0012, count=[48, 48])
    speck = trimesh.creation.icosphere(subdivisions=3, radius=0.004)
    speck.apply_translation([0.05, 0, 0])
    both = trimesh.util.concatenate([strand, speck])
    out = reduce(both, 0.0006)
    assert len(out.mesh.faces) < len(both.faces)
    assert components(out.mesh) == 2
    assert out.error <= 0.0006 and distance(both, out.mesh) <= 0.0006


def test_distance_sees_a_vanished_piece():
    a = trimesh.creation.box()
    b = a.copy()
    b.apply_translation([5, 0, 0])
    assert distance(trimesh.util.concatenate([a, b]), a) > 3


@pytest.mark.parametrize("name,bone", [
    ("Right femur", "femur"), ("Left fifth rib", "rib_5"), ("Atlas", "cervical_vertebra_1"),
    ("Twelfth thoracic vertebra", "thoracic_vertebra_12"), ("Body of sternum", "sternum"),
    ("Distal phalanx of left big toe", "foot_distal_phalanx_1"),
    ("Proximal phalanx of right thumb", "hand_proximal_phalanx_1"),
    ("Left third metacarpal bone", "metacarpal_3"), ("Left medial cuneiform bone", "medial_cuneiform"),
    ("Right hip bone", "hip_bone"), ("Frontal bone", "frontal"), ("Left triquetral", "triquetrum"),
    ("Left corniculate cartilage", None), ("Spleen", None), ("Skin", None), ("Eyeball", None), ("Right upper first molar tooth", None),
])
def test_bone_names(name, bone):
    assert bone_id(name, load_vocab()["bones"]) == bone


def test_every_numbered_bone_has_a_shape():
    skeleton = json.loads((ROOT / "data/atlas/skeleton.json").read_text())
    groups = load_vocab()["bone_groups"]
    assert set(groups) <= {b["bone"] for b in skeleton}
    assert not set(groups.values()) & {b["bone"] for b in skeleton}


def test_sides():
    assert side_of("Long head of left biceps brachii") == "left"
    assert side_of("Diaphragm") is None
    assert pick_side("Diaphragm", {"bbox": [[-0.1, 0, 0], [0.1, 1, 1]]}) == ("mid", "geometry")
    assert pick_side("Intercostal", {"bbox": [[0.02, 0, 0], [0.1, 1, 1]]}) == ("left", "geometry")


def _pairs(flip=()):
    out = []
    for i in range(120):
        for side, x in (("left", 0.1), ("right", -0.1)):
            x = -x if i in flip else x
            out.append({"release": "r", "kind": "muscle", "name": f"{side} m{i}", "side": side,
                        "side_from": "name", "centre": [x, 0, 0]})
    return out


def test_side_check_passes_and_catches_a_swap():
    assert check_sides(_pairs())["pairs"] == 120
    with pytest.raises(SystemExit):
        check_sides(_pairs(flip={7}))
    with pytest.raises(SystemExit):
        check_sides(_pairs()[:10])  # too few pairs to prove anything

def test_changed_download_is_refused(tmp_path):
    (tmp_path / "x").write_bytes(b"changed")
    with pytest.raises(SystemExit, match="sha256"):
        bp3d.verify(tmp_path, bp3d.Download("x", "", "0" * 64))


def test_shipped_shapes_pass_preview_and_real_validation_stays_strict(tmp_path):
    atlas = ROOT / "data/atlas"
    report = check_preview(atlas)
    assert report.errors == []
    assert len(report.shapes) > 300 and len(report.skeleton) > 150
    kinds = load_vocab()["bones"]
    assert {kinds[b["bone"]] for b in report.skeleton} == {"bone", "cartilage"}
    canonical = tmp_path / "c.csv"
    canonical.write_text("id\nsome_muscle\n")
    assert {"ABSENT_MUSCLE", "UNKNOWN_ID"} >= validate(atlas, canonical).codes() >= {"ABSENT_MUSCLE"}


@pytest.mark.parametrize("breakage,code", [
    ("mesh", "MISSING_MESH"), ("source", "UNKNOWN_SOURCE"), ("extra", "SCHEMA"),
])
def test_preview_check_catches_broken_shapes(tmp_path, breakage, code):
    data = tmp_path / "atlas"
    shutil.copytree(ROOT / "data/atlas", data)
    shapes = json.loads((data / "shapes.json").read_text())
    if breakage == "mesh":
        (data / shapes[0]["mesh"]).unlink()
    elif breakage == "source":
        shapes[0]["release"] = "nowhere"
    else:
        shapes[0]["origin"] = "made up"
    (data / "shapes.json").write_text(json.dumps(shapes))
    assert code in check_preview(data).codes()


def test_attribution_is_the_same_everywhere():
    sources = json.loads((ROOT / "data/atlas/sources.json").read_text())
    readme = (ROOT / "README.md").read_text()
    credits = {key: release.attribution for key, release in bp3d.releases().items()}
    credits["bp3d_archive"] = bp3d.ARCHIVE_ATTRIBUTION
    assert {key: s["attribution"] for key, s in sources.items()} == credits
    assert all(text in readme for text in credits.values())


def test_canonical_matching_never_guesses(tmp_path):
    from tools.match_canonical import main

    shapes = [{"file": f, "name": n} for f, n in (
        ("a", "Long head of left biceps brachii"), ("b", "Long head of right biceps brachii"),
        ("c", "Left sartorius"), ("d", "Vertical intermediate part of left longus colli"),
        ("e", "Left soleus"),
        ("f", "Left lateral crico-arytenoid"), ("g", "Set of lumbricals of right hand"),
        ("h", "Left flexor accessorius"), ("i", "Vocalis"))]
    shapes[-1]["fma"] = "FMA1"
    (tmp_path / "s.json").write_text(json.dumps(shapes))
    (tmp_path / "c.csv").write_text(
        "id,english_name,parent,fma_id,english_synonyms\n"
        "biceps_brachii,Biceps brachii,\n"
        "biceps_long,Long head of biceps brachii,biceps_brachii\n"
        "sartorius,Tailor's muscle,\n"
        "longus_colli_vertical,Vertical part of longus colli,\n"
        "masseter,Masseter,\n"
        "lateral_cricoarytenoid,Lateral cricoarytenoid,\n"
        "lumbricals,Lumbrical muscles of hand,\n"
        "quadratus_plantae,Quadratus plantae,,,Flexor accessorius muscle\n"
        "vocal_cord_muscle,Muscle of the vocal cord,,FMA1,\n")
    out = tmp_path / "out.json"
    assert main([str(tmp_path / "c.csv"), "--shapes", str(tmp_path / "s.json"), "--out", str(out),
                 "--decisions", str(tmp_path / "none.json")]) == 0
    result = json.loads(out.read_text())
    assert result["matched"]["biceps_long"]["files"] == ["a", "b"]
    assert result["matched"]["sartorius"]["by"] == "id"
    assert result["covered_by_parts_only"] == ["biceps_brachii"]
    assert result["matched"]["lateral_cricoarytenoid"]["files"] == ["f"]
    assert [r["id"] for r in result["review"]] == ["longus_colli_vertical", "lumbricals"]
    assert result["no_shape"] == ["masseter"]
    assert result["matched"]["quadratus_plantae"]["by"] == "synonym"
    assert result["matched"]["vocal_cord_muscle"]["by"] == "fma_id"
    assert "soleus" in result["shapes_not_matched"]


def test_every_uncertain_match_is_decided_with_a_reason():
    matches = json.loads((ROOT / "data/atlas/shape-matches.json").read_text())
    decisions = json.loads((ROOT / "data/atlas/shape-decisions.json").read_text())
    assert matches["review"] == []
    assert sorted(matches["shapes_not_matched"]) == sorted(decisions["shapes_left_unlinked"])
    assert all(d["reason"] for d in decisions["rows"].values())
