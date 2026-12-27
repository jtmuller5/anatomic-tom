"""Import GLB (and BVH) files into Blender and write where the bones are at every frame.

    <python with bpy> tools/blender_check.py <out.json> <file.glb|file.bvh>...

Blender turns the scene Z up: positions are written back as glTF's (+Y up, +Z front).
"""

import json
import sys

import bpy


def positions(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    if path.endswith(".bvh"):
        bpy.ops.import_anim.bvh(filepath=path, axis_up="Y", axis_forward="-Z", update_scene_fps=False,
                                update_scene_duration=True)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    armature = next(o for o in scene.objects if o.type == "ARMATURE")
    first, last = (int(round(v)) for v in armature.animation_data.action.frame_range)
    names = [b.name for b in armature.pose.bones]
    frames = []
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        heads = [armature.matrix_world @ armature.pose.bones[n].head for n in names]
        frames.append([[p.x, p.z, -p.y] for p in heads])
    meshes = sum(o.type == "MESH" for o in scene.objects)
    return {"names": names, "frames": frames, "meshes": meshes, "blender": bpy.app.version_string}


out, files = sys.argv[1], sys.argv[2:]
found = {path: positions(path) for path in files}
with open(out, "w") as f:
    json.dump(found, f)
print(f"Blender loaded {len(files)} files")
