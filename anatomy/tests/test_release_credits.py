"""Whoever passes a release folder on passes these names on with it."""

import re

from atlas import release

NAMES = ("Joe Muller", "The Database Center for Life Science", "Delp, Loan, Hoy", "Seth",
         "Rajagopal et al.", "Stanford University")


def test_the_release_folder_names_everyone_it_owes(tmp_path):
    credits = release.write(tmp_path) / "credits"
    text = "\n".join(p.read_text() for p in sorted(credits.rglob("*")) if p.is_file())
    missing = [name for name in NAMES if name not in text]
    assert not missing, f"not credited in the release folder: {missing}"
    for document in credits.glob("*.md"):
        for target in re.findall(r"\]\(([^)#:]+)\)", document.read_text()):
            assert (document.parent / target).exists(), f"{document.name} links to {target}"
