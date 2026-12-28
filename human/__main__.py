"""Check movements and make a page of each: python -m human examples/walk.toml [--figure SIZES.toml] [--out FOLDER]"""
import argparse
import os
import pathlib
import sys


def main():
    ap = argparse.ArgumentParser(prog="python -m human", description=__doc__)
    ap.add_argument("files", nargs="+", type=pathlib.Path)
    ap.add_argument("--figure", help="another figure: a copy of proportions.toml with your own sizes")
    ap.add_argument("--out", type=pathlib.Path, help="where the pages go (default: beside each file)")
    args = ap.parse_args()
    if args.figure:  # before the body is imported: it reads its size once
        os.environ["HUMAN_PROPORTIONS"] = args.figure
    from . import movement, view
    bad = 0
    for path in args.files:
        result = movement.load(path)
        page = (args.out or path.parent) / f"{path.stem}.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(view.page(result))
        print(f"{result.name}: {'ok' if not result.fails else 'FAIL'}  {page}")
        for fail in result.fails:
            print("   ", fail)
        bad += bool(result.fails)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
