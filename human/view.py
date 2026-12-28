"""One page that shows a movement, with everything in it: no server, no downloads."""
import html
import json
import pathlib

from . import body, movement
from . import skeleton as sk


def page(result):
    data = {"name": result.name, "fps": movement.FPS, "loop": result.loop, "names": sk.NAMES, "ankle": sk.ANKLE_Y,
            "radius": {name: [r0, r1] for name, (_, _, r0, r1) in body.LIMBS.items()},
            "pos": result.motion["pos"].round(4).tolist(), "hands": result.motion["hands"].round(3).tolist(),
            "poses": result.poses, "boxes": result.boxes, "fails": result.fails}
    text = pathlib.Path(__file__).with_name("view.html").read_text()
    text = text.replace("__TITLE__", html.escape(result.name))
    return text.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
