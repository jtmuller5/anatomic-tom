"""uv run python -m atlas validate|build DATA_DIR CANONICAL_CSV [--fixtures] [--region R]...
uv run python -m atlas preview DATA_DIR      (check the bone and muscle shapes only)
uv run python -m atlas manifest|release      (see atlas/release.py)"""

import argparse
import csv
import sys
from pathlib import Path

from . import release
from .build import build
from .link import check
from .paths import ATLAS
from .validate import check_preview

MAX_SHOWN = 50


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (["manifest"], ["release"]):
        return release.main(argv)
    parser = argparse.ArgumentParser(prog="atlas", description=__doc__)
    parser.add_argument("command", choices=["validate", "build", "preview"])
    parser.add_argument("dataset", type=Path, help="data set folder, e.g. data/atlas")
    parser.add_argument("canonical", type=Path, nargs="?", help="canonical muscle list (CSV)")
    parser.add_argument("--fixtures", action="store_true", help="the data set is made-up test data")
    parser.add_argument("--out", type=Path, default=Path("web/public/data"), help="build output")
    parser.add_argument("--partial", action="store_true",
                        help="muscles not yet written are no error, for the viewer while records are being written")
    parser.add_argument("--region", action="append",
                        help="require records for this region only (repeatable); default is the whole list")
    args = parser.parse_args(argv)

    preview = args.command == "preview"
    if preview:
        report = check_preview(args.dataset)
    elif args.canonical is None:
        parser.error(f"{args.command} needs the canonical list")
    else:
        report = check(args.dataset, args.canonical, fixtures=args.fixtures,
                       regions=set(args.region or ()) or None, partial=args.partial)
        if args.command == "validate" and args.dataset.resolve() == ATLAS:
            for code, where, message in release.check():
                report.error(code, where, message)
    for problem in report.warnings[:MAX_SHOWN]:
        print(f"warning {problem}")
    for problem in report.errors[:MAX_SHOWN]:
        print(f"error   {problem}")
    if len(report.errors) > MAX_SHOWN:
        print(f"... and {len(report.errors) - MAX_SHOWN} more errors")
    if report.errors:
        print(f"FAILED: {len(report.errors)} errors, {len(report.muscles)} readable records")
        return 1
    if preview:
        print(f"OK for preview: {len(report.skeleton)} bone and {len(report.shapes)} muscle shapes, "
              "no muscle records checked")
    else:
        scope = f", region {' and '.join(args.region)} only" if args.region else ""
        print(f"OK: {len(report.muscles)} records{scope}")
    if args.command == "build":
        with args.canonical.open(newline="", encoding="utf-8-sig") as handle:
            listed = sum(1 for _ in csv.DictReader(handle))
        build(args.dataset, report, args.out, fixtures=args.fixtures, listed=listed)
        print(f"built {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
