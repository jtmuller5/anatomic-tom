# Muscle atlas

A human body's bones and muscles as meshes, with sourced facts per muscle, computed attachment areas, a
movement rig and a skeleton definition. Version in `VERSION`; what changed in `CHANGELOG.md`.

## Limits

- **One body**: an adult male (BodyParts3D). Nothing here describes anyone else's proportions or variation.
- **Attachments are computed** from the bone shapes and what the sources say in words. Nobody measured them.
  Check `confidence` on each.
- **No medical use.** Not for diagnosis, treatment or surgical planning. It has not been reviewed by a clinician.
- **No forces.** No muscle volumes fit for mechanics, no fibre lengths, no strengths, no moment arms.
- **Licence**: CC BY 4.0, both the meshes (BodyParts3D) and our own records, attachments, rig and skeleton.
  Credit both, see `CREDITS.md`. What we cite keeps its own licence (`data/sources.json`).

## Frame and units

Metres. +Y up, +Z front, +X the body's left. Quaternions x, y, z, w, relative to the parent. Degrees.

## Load a muscle

```bash
python examples/load_muscle.py brachialis_muscle
```

No packages needed. It reads:

| you want | file | how |
|---|---|---|
| the facts | `data/muscles.json` | list of records; `id`; each value has a `source`, a key of `data/sources.json` |
| its shapes | `data/shape-matches.json`, `data/shapes.json` | `matched[id].files` are keys of `file`; `mesh` is the GLB |
| its attachments | `data/attachments.json` | `patches` with `muscle`, `side`, `role`, `point`, `vertices`, `triangles` |
| the bones | `data/bones.json` | `mesh.value` per side |
| movements | `data/rig.json` | which bones each movement turns, about what, how far |
| the skeleton | `data/skeleton/skeleton.json` | joints, axes, limits, links; see `SKELETON.md` |

## Movements

`examples/movements/` holds a squat, a pull-up and a row, on the atlas man: `.glb` (skeleton, plain body,
looped at 30 fps), `.json` (contacts, props, muscles worked, what is unknown) and `.bvh`. See `EXPORT.md`.
The movements are CC BY 4.0: credit anatomic-tom by Joe Muller, and BodyParts3D for the bone lengths.

Meshes are plain GLB (float positions, no extensions). Not every muscle has a shape or an attachment.

`manifest.json` lists every file here with its sources, licence, changes, unit and SHA-256.

JSON schemas, by the file they check:

| schema in `schema/` | file |
|---|---|
| `manifest` | `manifest.json` |
| `muscle` | each entry of `data/muscles.json` |
| `skeleton` | `data/bones.json` (the bone list) |
| `skeleton-definition` | `data/skeleton/skeleton.json` |
| `shapes` | `data/shapes.json` |
| `attachments` | `data/attachments.json` |
| `rig` | `data/rig.json` |
| `sources` | `data/sources.json` |
