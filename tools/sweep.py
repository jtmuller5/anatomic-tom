"""List the records that may hide a second site or lack a one-sided action.

    uv run python tools/sweep.py                  # this checkout's records
    uv run python tools/sweep.py path/to/records  # another branch's

Both lists are leads for a person to settle against the passages, not faults:

1. attachment entries whose text may name two sites, while an entry holds one
   bone and one landmark;
2. Gray's sentences on an action with one or both sides working, or with a fixed
   end, next to the records of the muscles in that group. "lacks" marks a
   movement the script reads in the sentence and the record doesn't have.
"""

import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import crosscheck as cc  # noqa: E402
from atlas import passages, records, validate  # noqa: E402

JOINS = re.compile(r"\b(and|also|plus|as well|sometimes|at times|or)\b|;|\.\s+\S", re.I)
SIDED = re.compile(r"both sides|two sides|one side|same side|from above|from below|fixed|fixes|fixation|"
                   r"acting together|act together|acting alone|act alone|acting singly|simultaneous|"
                   r"conjointly|either side|other side|separately", re.I)


def load(folder: Path) -> dict[str, tuple[str, dict]]:
    return {p.stem: (p.parent.name, tomllib.loads(p.read_text(encoding="utf-8")))
            for p in sorted(folder.glob("*/*.toml"))}


def two_sites(found: dict, vocab: dict) -> list[str]:
    out = []
    for muscle, (region, record) in found.items():
        for side in ("origin", "insertion"):
            for entry in record.get(side, []):
                text = entry["text"]
                others = {b for b in cc.bones_in(text, vocab) if vocab["bones"].get(b) != "soft_tissue"}
                others -= {entry["bone"], cc.grouped(entry["bone"], vocab)}
                if JOINS.search(text) or others:
                    out.append(f"{region}/{muscle} {side}: {entry['bone']} | {entry['landmark']} | {text}")
    return out


def sided_actions(found: dict) -> list[str]:
    blocks = [(key, " ".join(text.split())) for key, text in sorted(passages.gray().items())]
    described = {}  # where Gray's description of each record's muscle stands
    for muscle, (_, record) in found.items():
        for entry in record.get("origin", []) + record.get("insertion", []):
            if ref := re.match(r"gray:(\d+):(\d+)$", entry["src"]):
                described.setdefault(muscle, set()).add((int(ref[1]), int(ref[2])))
    out, previous = [], (0, 0)
    for key, text in blocks:
        if not re.match(r"Actions?\b", text):
            continue
        group = {m for m, keys in described.items() if any(previous < k < key for k in keys)}
        previous = key
        for sentence in re.split(r"(?<=\.)\s+", text):
            if not SIDED.search(sentence):
                continue
            named = {m for m, (_, r) in found.items()
                     if any(n.lower()[:8] in sentence.lower() for n in r.get("search", []) if len(n) > 7)}
            out.append(f"\ngray:{key[0]}:{key[1]} {sentence[:400]}")
            moves = cc.movements_in(sentence)
            for muscle in sorted(group | named):
                region, record = found[muscle]
                have = [a["movement"] for a in record.get("action", [])]
                lacks = sorted(moves - set(have))
                out.append(f"  {region}/{muscle}: {', '.join(have) or 'no action'}"
                           + (f"  [lacks {', '.join(lacks)}]" if lacks else ""))
    return out


def main(args: list[str]) -> None:
    found = load(Path(args[0]) if args else records.RECORDS)
    vocab = validate.load_vocab()
    sites = two_sites(found, vocab)
    sided = sided_actions(found)
    print(f"records: {len(found)}")
    print(f"\n## attachment entries that may name two sites: {len(sites)}")
    print("\n".join(sites))
    print(f"\n## Gray's sentences on sides or a fixed end: {sum(x.startswith(chr(10)) for x in sided)}")
    print("\n".join(sided))


if __name__ == "__main__":
    main(sys.argv[1:])
