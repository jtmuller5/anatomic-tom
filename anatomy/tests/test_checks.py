"""One test per check, each fed the kind of wrong work that once passed.

Every text here is invented, not anatomy.
"""

import os
import sys

import pytest

from atlas import checks, crosscheck, passages, records
from atlas import sources_text as st
from atlas.paths import ROOT
from atlas.validate import load_vocab

sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402

VOCAB = load_vocab()
SOURCES = os.environ.get("ATLAS_SOURCES") or ROOT / "research" / "sources"
needs_sources = pytest.mark.skipif(not os.path.isdir(SOURCES), reason="saved sources are not on this checkout")


@pytest.fixture
def saved(monkeypatch):
    """A made-up Wikipedia page and Gray passage stand in for the saved ones."""
    page = st.Page("Zed", 7, "", "Lead words.\n== Function ==\nThe zed flexes the knob.\n", "f.json")
    monkeypatch.setattr(passages, "wikipedia", lambda: {"Zed": page})
    monkeypatch.setattr(passages, "gray", lambda: {(1, 2): "The Zed arises from the round knob of the bone."})


def test_a_section_the_saved_page_does_not_have_fails(saved):
    good = {"m": {"action": [{"src": "wiki:Zed@7#Function"}]}}
    assert checks.check_refs(good) == []
    for ref in ("wiki:Zed@7#Nonsense", "wiki:Zed@8#Function", "gray:1:3"):
        assert checks.check_refs({"m": {"action": [{"src": ref}]}}), ref


@pytest.mark.parametrize("field", ["nerve", "origin", "training_areas_why", "except"])
def test_a_lifted_sentence_fails_in_every_field(field):
    sentence = "the zed is a small and curious band of fibres"
    record = {"nerve": {"nerve": {"text": sentence, "src": "gray:1:2"}},
              "origin": {"origin": [{"landmark": sentence, "src": "gray:1:2"}]},
              "training_areas_why": {"training_areas_why": sentence},
              "except": {"except": [{"reason": sentence}]}}[field]
    assert checks.check_wording({"m": record}, checks.runs(sentence))
    assert checks.check_wording({"m": {"nerve": {"text": "Zed nerve (C5, C6)"}}}, checks.runs(sentence)) == []


def test_a_landmark_the_cited_passage_does_not_word_is_flagged(saved):
    item = {"landmark": "round knob", "src": "gray:1:2"}
    assert checks.check_landmarks({"m": {"origin": [item]}}) == []
    wrong = item | {"landmark": "square knob"}
    assert "square" in checks.check_landmarks({"m": {"origin": [wrong]}})[0]
    assert checks.check_landmarks({"m": {"origin": [wrong | {"landmark_note": "why"}]}}) == []


def test_a_bone_the_cited_passage_does_not_name_is_flagged(monkeypatch):
    monkeypatch.setattr(passages, "gray", lambda: {(1, 2): "The zed arises from a knob.", (1, 3): "A knob of the ulna."})
    item = {"bone": "ulna", "src": "gray:1:2"}
    assert "does not name" in checks.check_bones({"m": {"origin": [item]}}, VOCAB)[0]
    assert checks.check_bones({"m": {"origin": [item | {"bone_src": "gray:1:3"}]}}, VOCAB) == []


def test_a_nerve_resting_on_two_passages_cites_both():
    build = records._Build()
    source_id = build.both("nerve_z", "gray:1:2", "loyola:scm#nerve")
    assert "loyola:scm#nerve" in build.sources[source_id]["note"] and "Gray" in build.sources[source_id]["title"]


def test_copied_page_words_are_cut_in_the_cross_check():
    import crosscheck as tool
    cut = tool.short("one two three four five six seven eight")
    assert cut == "one two three four five six ..." and tool.short("lateral epicondyle") == "lateral epicondyle"


def test_words_the_cross_check_cannot_read_are_unread_not_silent():
    found, unread = crosscheck.read_value("origin", "The frobnicator of the gizmo", VOCAB)
    assert found == set() and unread
    record = {"origins": [], "insertions": [], "actions": []}
    others = [("Wikipedia", "page", {"origin": set()}, {"origin": unread}, set())]
    assert [r["status"] for r in crosscheck.compare(record, others, VOCAB) if r["field"] == "origin"] == ["unread"]
    assert crosscheck.read_value("origin", "Atlas", VOCAB) == ({"vertebrae"}, [])
    assert crosscheck.read_value("insertion", "Distal phalanx", VOCAB) == ({"phalanges"}, [])


def test_a_second_block_may_not_leave_claims_out(monkeypatch):
    monkeypatch.setattr(passages, "openstax", lambda: {("m1", "p1"): "The zed flexes and abducts the knob."})
    names = extract.pattern(["zed"])
    short = {"second": [{"src": "openstax:m1:p1", "action": ["flexion"]}]}
    assert "abduction" in checks.check_second("z", short, names, VOCAB, False)[0]
    assert checks.check_second("z", {}, names, VOCAB, False)  # leaving the block out is no way round
    full = {"second": [short["second"][0] | {"not_claimed": {"abduction": "why"}}]}
    assert checks.check_second("z", full, names, VOCAB, False) == []


def _head_case(head, whole):
    rows = {"m": {"parent": ""}, "m_head": {"parent": "m"}}
    return checks.check_heads(rows, {"m": {"action": whole}, "m_head": head})


def test_heads_and_muscles_share_actions_and_roles():
    flex = {"joint": "elbow", "movement": "flexion", "role": "prime_mover"}
    assert _head_case({"action": [flex]}, [flex]) == []
    assert "lacks its muscle's" in _head_case({}, [flex])[0]
    assert "its muscle lacks" in _head_case({"action": [flex]}, [])[0]
    assert "another role" in _head_case({"action": [flex | {"role": "synergist"}]}, [flex])[0]
    excused = {"except": [{"joint": "elbow", "movement": "flexion", "reason": "why"}]}
    assert _head_case(excused, [flex]) == []
    assert "excuses nothing" in _head_case(excused | {"action": [flex]}, [flex])[0]


@pytest.mark.parametrize("heading", ["Nerves. ^The others", "Nerves.— The others", "Nerves. — The others"])
def test_group_paragraphs_are_printed_when_they_do_not_name_the_muscle(heading):
    texts = ["The Zed is small.", "The Other is large.", heading + " are supplied.", "Actions.— They act.",
             "III. THE NEXT GROUP", "Nerves. — Not ours."]
    blocks = [st.Block(1, i, i, text) for i, text in enumerate(texts)]
    got = [b.text for b in extract.gray_passages(blocks, extract.pattern(["Zed"]))]
    assert heading + " are supplied." in got and "Actions.— They act." in got
    assert "Nerves. — Not ours." not in got


def test_the_ocr_spellings_of_ae_are_found():
    assert extract.pattern(["Anconeus"]).search("The Anconseus is small")
    assert extract.pattern(["Subanconaeus"]).search("The SubanconaBUS draws")


@needs_sources
@pytest.mark.parametrize("name, words", [
    ("Rectus capitis anterior", "Rectus capitis anterior and the Rectus capitis lateralis are supplied"),
    ("Sternocleidomastoideus", "accessory nerve"),
    ("Extensor digiti quinti proprius", "deep radial nerve"),
])
def test_gray_nerve_paragraphs_that_were_once_hidden(name, words):
    got = extract.gray_passages(st.gray_blocks(), extract.pattern([name]))
    assert any(words in b.text for b in got)


def test_numbered_bones_belong_to_their_group():
    for bone, group in VOCAB["bone_groups"].items():
        assert bone in VOCAB["bones"] and group in VOCAB["bones"]
    assert VOCAB["bone_groups"]["metacarpal_2"] == "metacarpals"
    assert crosscheck.grouped("cervical_vertebra_1", VOCAB) == "vertebrae"
    assert records.slug("uw:x") == "uw_x"
