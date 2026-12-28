"""How long and thick the figure's parts are. HUMAN_PROPORTIONS names another file than proportions.toml."""
import os
import pathlib
import tomllib


def load(path=None):
    path = path or os.environ.get("HUMAN_PROPORTIONS") or pathlib.Path(__file__).with_name("proportions.toml")
    return tomllib.loads(pathlib.Path(path).read_text())
