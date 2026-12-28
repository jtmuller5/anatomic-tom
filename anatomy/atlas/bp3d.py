"""Read BodyParts3D release 3.0 from DBCLS's archive and say what each file is.

3.0 (2011) rather than 4.0 (2013): 4.0 lacks many large muscles (latissimus
dorsi, rectus abdominis, the face), and the two are different versions of the
body, so their meshes don't fit together as they are.
"""

import csv
import hashlib
import re
import urllib.request
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .bonemap import unsided

ARCHIVE = "https://dbarchive.biosciencedbc.jp/data/bodyparts3d"
MAX_MEMBER = 200_000_000


@dataclass(frozen=True)
class Download:
    name: str
    url: str
    sha256: str


@dataclass(frozen=True)
class Release:
    key: str
    title: str
    page: str
    attribution: str  # the wording that release's licence page asks for
    files: tuple[Download, ...]


@dataclass
class Part:
    file: str  # the source's element file id
    fma: str
    name: str
    release: str
    kind: str  # "muscle", "bone" (any hard part), "tooth" or "other"
    member: str  # path inside the zip


# The archive's own licence page covers the database as a whole and words the credit its way.
ARCHIVE_LICENCE_PAGE = "https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html"
ARCHIVE_ATTRIBUTION = ("BodyParts3D, © The Database Center for Life Science "
                       "licensed under CC Attribution 4.0 International")


def releases() -> dict[str, Release]:
    three = f"{ARCHIVE}/20110915"
    return {
        "bp3d_3_0": Release(
            "bp3d_3_0", "BodyParts3D release 3.0 (99% reduction)",
            f"{three}/README_e.html",
            "BodyParts3D, Copyright© The Database Center for Life Science, licensed under CC BY 4.0",
            (
                Download("bp3d_v3_obj_99.zip", f"{three}/BodyParts3D_3.0_obj_99.zip",
                         "5ca7f9c4e1663174dfedc8d5a4e8f7efdc7779fd3df307c2c85a4f768ccc5edc"),
                Download("parts_list_e.txt", f"{three}/parts_list_e.txt",
                         "824a34ed939a53375037d0d68b88ad2b63b1f0ae15a585632af2a63c2ab2e4af"),
                Download("composite_parts.txt", f"{three}/composite_parts.txt",
                         "17cd3611eb6b46558f983f890273fdb19f93806150ed95f6611acf4b81e90bc2"),
            ),
        ),
    }


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def fetch(folder: Path, download: Download) -> None:
    """Download one file, unless a verified copy is already there."""
    target = folder / download.name
    if not target.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        print(f"downloading {download.url}")
        partial = target.with_suffix(".part")
        with urllib.request.urlopen(download.url, timeout=300) as response, partial.open("wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
        partial.rename(target)


def verify(folder: Path, download: Download) -> Path:
    path = folder / download.name
    if not path.is_file():
        raise SystemExit(f"missing {path} (run with --fetch, or copy it there)")
    actual = sha256(path)
    if actual != download.sha256:
        raise SystemExit(f"{path} has sha256 {actual}, expected {download.sha256}")
    return path


def _rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle, delimiter="\t"))[1:]


def members(archive: zipfile.ZipFile) -> dict[str, str]:
    """File id -> member name, for every OBJ. Members are read, never extracted."""
    out = {}
    for info in archive.infolist():
        if info.filename.endswith(".obj"):
            if info.file_size > MAX_MEMBER:
                raise SystemExit(f"{info.filename} is implausibly large")
            out[Path(info.filename).stem] = info.filename
    return out


HEART = re.compile(r"papillary")
NOT_A_MUSCLE = re.compile(
    r"\b(tendon|aponeurosis|retinaculum|ligament|tract|raphe|membrane|tendinous arch|fascia)\b(?! latae)")
# 3.0's muscular system list leaves this muscle out.
ALSO_MUSCLES = {"diaphragm"}


def read_3_0(folder: Path, archive: zipfile.ZipFile, is_bone) -> list[Part]:
    """Muscles are the single meshes of the release's 'muscular system'."""
    names = {row[0]: row[1] for row in _rows(folder / "parts_list_e.txt")}
    composite: dict[str, set[str]] = defaultdict(set)
    listed: dict[str, str] = {}
    for whole, _, part, part_name in _rows(folder / "composite_parts.txt"):
        composite[whole].add(part)
        listed[part] = part_name
    muscular = composite["FMA72954"]
    # The list sometimes names a muscle ("rectus abdominis") but not its left and right files.
    muscular_names = {unsided(listed[p]) for p in muscular}
    skeletal = composite["FMA23881"] | composite["FMA7591"]  # skeleton and costal cartilage
    parts = []
    for file, member in sorted(members(archive).items()):
        name = names.get(file, "")
        if not name or file in composite:
            continue  # unnamed, or a merge of other files
        lower = name.lower()
        if (file in muscular or unsided(name) in muscular_names or lower in ALSO_MUSCLES) \
                and not NOT_A_MUSCLE.search(lower) and not HEART.search(lower):
            kind = "muscle"
        elif lower.endswith("tooth"):
            kind = "tooth"
        elif (file in skeletal or is_bone(name)) and not NOT_A_MUSCLE.search(lower):
            kind = "bone"
        else:
            kind = "other"
        parts.append(Part(file, file, name, "bp3d_3_0", kind, member))
    return parts
