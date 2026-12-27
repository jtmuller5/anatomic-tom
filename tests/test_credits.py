"""Every source in the data and every library we use is named in the credits."""

import json
import re

import make_credits  # noqa: E402  (tools/ is put on the path by conftest)

ROOT = make_credits.ROOT


def cited(node, out: set) -> set:
    if isinstance(node, dict):
        if isinstance(node.get("source"), str) and " " not in node["source"]:
            out.add(node["source"])
        for value in node.values():
            cited(value, out)
    elif isinstance(node, list):
        for value in node:
            cited(value, out)
    return out


def test_every_source_a_record_cites_is_listed():
    used = set()
    for path in [*ROOT.glob("data/atlas/muscles/**/*.json"), ROOT / "data/atlas/rig.json"]:
        cited(json.loads(path.read_text()), used)
    listed = set(re.findall(r"^\| `([^`]+)` \|", (ROOT / "docs/SOURCES.md").read_text(), re.M))
    assert not used - listed and len(used) > 100


def test_every_library_is_named():
    text = (ROOT / "CREDITS.md").read_text()
    assert not [name for name in make_credits.dependencies() if f"| {name} |" not in text]


def test_the_credit_files_are_up_to_date():
    for path, text in make_credits.files().items():
        assert path.read_text() == text, path.name


def test_the_viewer_shows_the_credit():
    page = (ROOT / "web/index.html").read_text()
    assert "anatomic-tom by Joe Muller" in page and "© The Database Center for Life Science" in page
