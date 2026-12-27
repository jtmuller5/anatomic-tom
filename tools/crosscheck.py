"""Write data/crosscheck/<region>.md from the records and a second saved source.

    uv run python tools/make_records.py arm
    uv run python tools/crosscheck.py arm

Every disagreement needs a reason in data/crosscheck/<region>.toml:

    [deltoid_muscle]
    action_OpenStax = "why this source differs and which we follow"
    origin = "one reason for every source that differs and adds nothing to ours"

The script fails while a reason is missing, or is left over.
"""

import json
import sys
import tomllib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import checks  # noqa: E402
from atlas import crosscheck as cc  # noqa: E402
from atlas import records, sources_text as st  # noqa: E402
from atlas.paths import ATLAS, ROOT  # noqa: E402
from atlas.validate import load_vocab  # noqa: E402

OUT = ROOT / "data" / "crosscheck"


def short(piece: str) -> str:
    """A page's own words, cut below the length that counts as copying."""
    words = piece.split()
    return piece if len(words) < checks.RUN else " ".join(words[:checks.RUN - 1]) + " ..."


def report(region: str) -> tuple[str, list[str]]:
    """The Markdown report and what is wrong with the reasons file."""
    vocab, rows = load_vocab(), records.canonical_rows()
    pages, alias, _ = st.wikipedia()
    coverage = st.coverage()
    reasons_path = OUT / f"{region}.toml"
    reasons = tomllib.loads(reasons_path.read_text(encoding="utf-8")) if reasons_path.is_file() else {}
    used, problems, totals, lines = set(), [], Counter(), []
    found = records.read_records(region)
    for muscle_id in found:
        record = json.loads((ATLAS / "muscles" / region / f"{muscle_id}.json").read_text(encoding="utf-8"))
        others = cc.seconds(muscle_id, found, pages, alias, coverage, rows, vocab)
        lines += [f"\n## {muscle_id}\n"]
        for result in cc.compare(record, others, vocab):
            field, status = result["field"], result["status"]
            totals[status] += 1
            if not result["second"]:
                lines.append(f"- {field}: no second source (ours: {', '.join(result['ours_only']) or 'nothing'})")
                continue
            line = f"- {field} against {result['second']} ({result['where']}): {status}"
            if status in ("disagree", "unread"):
                key = f"{field}_{result['second']}" + ("_unread" if status == "unread" else "")
                line += "".join(
                    f"; {label}: {', '.join(map(short, result[k]))}"
                    for label, k in (("both", "both"), ("only ours", "ours_only"),
                                     ("only theirs" if status == "disagree" else "words not read", "theirs_only"))
                    if result[k])
                # One reason may cover a field only while no source adds anything to ours.
                if key not in reasons.get(muscle_id, {}) and status == "disagree" and not result["theirs_only"]:
                    key = field
                reason = reasons.get(muscle_id, {}).get(key)
                used.add((muscle_id, key))
                if not reason:
                    problems.append(f"{muscle_id}.{key} is not explained")
                line += f"\n  - {reason or 'NOT EXPLAINED'}"
            else:
                line += f" ({', '.join(result['both'])})"
            lines.append(line)
    for muscle_id, entries in reasons.items():
        for key in entries:
            if muscle_id != "notes" and (muscle_id, key) not in used:
                problems.append(f"{muscle_id}.{key} explains nothing; remove it")
    theirs = checks.shared_text()
    problems += checks.check_wording({f"crosscheck/{region}.toml": reasons}, theirs)
    head = [f"# Cross-check: {region}", "",
            "Written by `tools/crosscheck.py`. Bones and movements are compared, not landmarks, nerves or roles.", "",
            "| Comparison | Count |", "|---|---|"]
    head += [f"| {name} | {totals[name]} |" for name in ("agree", "disagree", "unread", "no second source")]
    if notes := reasons.get("notes"):
        head += ["", "## Seen by reading, beyond what the script compares", ""]
        head += [f"- {key}: {value}" for key, value in notes.items()]
    return "\n".join(head + lines) + "\n", problems


def main(regions: list[str]) -> int:
    failed = []
    for region in regions or records.regions_with_records():
        text, problems = report(region)
        (OUT / f"{region}.md").write_text(text, encoding="utf-8")
        counts = " ".join(text.split("|---|---|\n")[1].split("\n\n")[0].replace("|", " ").split())
        print(f"{region}: {counts}")
        failed += problems
    print("\n".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
