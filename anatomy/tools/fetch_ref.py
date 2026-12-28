"""Save a modern reference page under research/modern-refs/.

    uv run python tools/fetch_ref.py uw:biceps-brachii loyola:bb

The first fetch of a page is kept and never overwritten; each one is listed in
MANIFEST.tsv with its address, time and sha256. Public pages only: a page that
asks for a CAPTCHA or a login is left alone.
"""

import hashlib
import re
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from atlas import modern  # noqa: E402

BLOCKED = re.compile(r"captcha|cf-challenge|are you a robot|<input[^>]+type=.password", re.I)


def fetch(ref: str) -> str:
    folder = modern.folder()
    if have := modern.saved(ref):
        return f"{ref}: already saved as {have.name}"
    url = modern.url(ref)
    request = urllib.request.Request(url, headers={"User-Agent": "atlas-reference-fetch/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            body, status = reply.read(), reply.status
    except urllib.error.URLError as exc:
        return f"{ref}: {url} not saved ({exc})"
    if BLOCKED.search(body.decode("utf-8", "replace")):
        return f"{ref}: {url} not saved, it asks for a CAPTCHA or a login"
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    name = f"{now:%Y%m%dT%H%M%S%f}_{re.sub(r'[^A-Za-z0-9]+', '_', ref)}.html"
    with (folder / name).open("xb") as handle:
        handle.write(body)
    with (folder / "MANIFEST.tsv").open("a", encoding="utf-8") as handle:
        handle.write(f"{now:%Y-%m-%dT%H:%M:%SZ}\t{ref}\t{url}\t{status}\t{len(body)}\t"
                     f"{hashlib.sha256(body).hexdigest()}\t{name}\n")
    return f"{ref}: saved {name} ({len(body)} bytes)"


if __name__ == "__main__":
    for item in sys.argv[1:]:
        print(fetch(item))
