"""The figures in docs/ATTACHMENTS.md are the data's."""

import json

from scripts.check_attachments_doc import DOC, ROOT, check


def test_the_report_quotes_the_data():
    assert check() == []


def test_a_wrong_figure_fails():
    data = json.loads((ROOT / "data/atlas/attachments.json").read_text())
    data["patches"] = data["patches"][1:]
    assert any("counts" in problem for problem in check(DOC.read_text(), data))
