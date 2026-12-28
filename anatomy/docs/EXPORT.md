# The example movements

The movements folder (`examples/movements/`, under `data/` in the repository) holds a squat, a pull-up and a row. We wrote each movement by hand as a description and
posed it on the atlas man's own bone lengths. The program that exports them is not part of this
repository.

| file | holds |
|---|---|
| `<name>.glb` | 22 joints named by skeleton joint id, VRM names in `asset.extras.vrm`, a plain skinned body, one looped animation at 30 fps |
| `<name>.json` | contacts with times, props and grips per frame, muscles worked, licence, what is unknown |
| `<name>.bvh` | the same joints and motion |

Metres, +Y up, +Z front, +X the body's left (glTF's own frame). The GLB's rest pose is standing, limbs straight,
arms hanging. It is not a T-pose. `data/skeleton/skeleton.json` has the T-pose.

Hands and feet are solved to their places. A hand on a bar beyond the
atlas man's reach eases to straight and stops short, and `adapted.out_of_reach_mm` in the JSON says by how much.

The files cannot say how the forearm is turned, how the wrist twists, what the fingers do, how the head turns
about its own axis or how the foot rolls.

## Loading

- Blender: File, Import, glTF. Set the scene to 30 fps first. The repository has a script for it, `blender_movement.py`, in its examples folder.
- three.js: `GLTFLoader`, then play `animations[0]` in a loop.
- Unity and Unreal: not tried.
