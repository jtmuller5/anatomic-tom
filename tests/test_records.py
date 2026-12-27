"""The canonical list, the records and what is generated from them.

Tests that read the saved sources skip where research/sources is absent.
All record text made up here is invented, not anatomy.
"""

import csv
import json
import os
import re
import sys
import tomllib

import pytest

from atlas import crosscheck
from atlas import checks, modern, records
from atlas import sources_text as st
from atlas.paths import ATLAS, CANONICAL, RECORDS, ROOT
from atlas.validate import load_vocab, validate

sys.path.insert(0, str(ROOT / "tools"))
import crosscheck as crosscheck_tool  # noqa: E402
import extract  # noqa: E402
import make_records  # noqa: E402

SOURCES = os.environ.get("ATLAS_SOURCES") or ROOT / "research" / "sources"
needs_sources = pytest.mark.skipif(not os.path.isdir(SOURCES), reason="saved sources are not on this checkout")
REGIONS = records.regions_with_records()


def rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))






@pytest.mark.parametrize("region", REGIONS)
def test_generated_files_match_the_records(region):
    files = records.generate(region)
    for relative, text in files.items():
        assert (ATLAS / relative).read_text(encoding="utf-8") == text, f"run tools/make_records.py {region}"
    assert records.stale(region, files) == []


def test_records_are_valid_and_finished_regions_are_complete():
    # A region with a COMPLETE file must have every listed record; others may be partial.
    complete = {p.parent.name for p in RECORDS.glob("*/COMPLETE")}
    assert {"shoulder", "arm"} <= complete
    report = validate(ATLAS, CANONICAL, regions=complete)
    assert report.errors == []


def test_full_list_is_still_required_without_a_region():
    missing = {r["id"] for r in rows(CANONICAL)} - {p.stem for p in (ATLAS / "muscles").rglob("*.json")}
    report = validate(ATLAS, CANONICAL)
    assert sum(p.code == "ABSENT_MUSCLE" for p in report.errors) == len(missing)


def test_unknown_region_is_an_error():
    assert "CANONICAL" in validate(ATLAS, CANONICAL, regions={"elbowish"}).codes()


def test_vocab_additions_merge_and_clashes_fail(tmp_path):
    (tmp_path / "bones.json").write_text('{"a": "bone"}')
    (tmp_path / "joints.json").write_text('{"j": ["flexion"]}')
    (tmp_path / "movements.json").write_text('["flexion"]')
    (tmp_path / "extra").mkdir()
    (tmp_path / "extra" / "one.json").write_text('{"joints": {"j": ["new_move"]}, "bones": {"a": "bone"}}')
    vocab = load_vocab(tmp_path)
    assert vocab["joints"]["j"] == ["flexion", "new_move"] and "new_move" in vocab["movements"]
    (tmp_path / "extra" / "two.json").write_text('{"bones": {"a": "cartilage"}}')
    with pytest.raises(ValueError, match="already a bone"):
        load_vocab(tmp_path)


def test_record_typos_are_refused():
    row = {"id": "m", "english_name": "M", "latin_name": "", "region": "arm", "paired": "true",
           "parent": "", "source": "term 1, PDF page 2"}
    with pytest.raises(records.RecordError, match="unknown key"):
        records.convert(row, {"orgin": []}, records._Build())
    with pytest.raises(records.RecordError, match="not a source reference"):
        records.source_of("gray:12")


def record_files():
    return sorted(RECORDS.glob("*/*.toml"))


@pytest.mark.parametrize("region", REGIONS)
def test_records_pass_every_check(region):
    assert make_records.problems_in(region, records.read_records(region)) == []


@needs_sources
@pytest.mark.parametrize("region", REGIONS)
def test_committed_cross_check_is_current_and_explained(region):
    text, problems = crosscheck_tool.report(region)
    assert problems == []
    assert (ROOT / "data" / "crosscheck" / f"{region}.md").read_text(encoding="utf-8") == text


@needs_sources
def test_extraction_finds_all_three_sources(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["extract", "supraspinatus_muscle"])
    extract.main()
    out = capsys.readouterr().out
    assert "[gray:440:" in out and "[openstax:m46495:" in out and "[wiki:Supraspinatus muscle@" in out


@needs_sources
@pytest.mark.parametrize("path", record_files(), ids=lambda p: p.stem)
def test_extraction_shows_every_passage_a_record_cites(path, capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["extract", path.stem])
    extract.main()
    out = capsys.readouterr().out
    missing = []
    for ref in set(checks.references(tomllib.loads(path.read_text(encoding="utf-8")))):
        # Wikipedia refs name a section; extract prints the page's reference.
        wanted = ref.split("#")[0] if ref.startswith("wiki:") else f"[{ref}]"
        if ref.split(":")[0] in modern.SITES:
            wanted = f"[{ref}]"
        if ref not in records.OUR_SOURCES and wanted not in out:
            missing.append(ref)
    assert missing == []


def test_wrist_abduction_is_read_as_deviation():
    mine = {"wrist flexion", "wrist radial_deviation"}
    a, b = crosscheck._comparable(mine, {"flexion", "abduction"}, "action", {})
    assert a == b
    # A muscle that also abducts something keeps the two apart.
    a, b = crosscheck._comparable(mine | {"thumb_carpometacarpal abduction"}, {"abduction"}, "action", {})
    assert b == {"abduction"}


def test_one_name_per_landmark():
    """Two records can't give one landmark two names; map it in vocab/landmarks.json."""
    sys.path.insert(0, str(records.ROOT / "tools"))
    import consistency

    assert consistency.two_names(consistency.load()) == []


def test_head_movements_on_the_head_joint():
    """atlanto_occipital needs a skull attachment, and a skull muscle that moves the neck moves the head."""
    sys.path.insert(0, str(records.ROOT / "tools"))
    import consistency

    assert consistency.head_joint(consistency.load()) == []
