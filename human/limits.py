"""The numbers in limits.toml, by table."""
import pathlib
import tomllib

ALL = tomllib.loads(pathlib.Path(__file__).with_name("limits.toml").read_text())
MAX, POSTURE, TRUNK, ARM = (ALL[k] for k in ("max", "posture", "trunk", "arm"))
