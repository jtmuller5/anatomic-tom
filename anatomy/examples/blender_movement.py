"""Open an example movement in Blender.

    blender --background --python examples/blender_movement.py -- pull-up

or, with the `bpy` package in Python 3.11:  python examples/blender_movement.py pull-up
In Blender's own window you can also use File, Import, glTF. Set the scene to 30 fps first.
"""

import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
slug = args[0] if args else "pull-up"
path = Path(__file__).resolve().parents[1] / "data" / "examples" / "movements" / f"{slug}.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(path))

armature = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
first, last = (int(round(v)) for v in armature.animation_data.action.frame_range)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = first, last
print(f"{slug}: {len(armature.pose.bones)} bones, frames {first} to {last} at 30 fps")
