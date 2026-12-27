# anatomic-tom

An open body model: 339 muscle records with their attachments and actions, a 3D body, a skeleton with 108 joints
and three example movements. You can browse it in a web viewer on a phone or a computer.

![The viewer with one muscle picked](docs/images/viewer.png)

This is a working draft made with AI help, and no anatomist has read it. Don't use it for medical decisions.

## Contents

| | |
|---|---|
| Muscle records | 339: 249 muscles and 90 heads and parts, with 1226 attachments and 773 actions. Each field names its source. |
| Shapes | 243 bones and 424 muscle shapes from BodyParts3D, as GLB files |
| Attachment areas | Where muscle meets bone, computed from the shapes (not measured) |
| Skeleton | 108 joints with axes, named movements and limits, VRM names and a T-pose |
| Movements | A squat, a pull-up and a row as GLB, JSON and BVH |
| Viewer | TypeScript and three.js |

## Uses

- Look up a muscle: its attachments, actions, nerve and sources.
- Rig and dress characters: joint names, axes, limits and VRM names.
- Animate: the movements open in Blender and three.js.
- Plan for robots: the skeleton gives joint axes and ranges for a human body. The skeleton has no masses, inertias or
  motor data, and nothing here has been tried on a robot.

One use we have in mind: the muscle map behind the figure in a workout app.

## Try it

You need Node 22.12 or newer, Python 3 and [uv](https://docs.astral.sh/uv/).

```bash
npm ci && uv sync
npm run site && npm run serve      # the viewer, on http://127.0.0.1:4173
```

### Python: look up a muscle

```bash
python3 examples/muscle.py brachialis_muscle
```

### JavaScript: read its shape

```bash
node examples/muscle-mesh.mjs brachialis_muscle
```

### Blender: open a movement

```bash
uv run --no-project --python 3.11 --with 'bpy==4.5.*' python examples/blender_movement.py pull-up
```

That command uses Blender as a Python package. The script is also written to run inside an installed Blender
(`blender --background --python examples/blender_movement.py -- pull-up`), which we have not tried.
On a bare Linux (a container or a server) the Blender package also needs some X libraries. On Debian:
`apt-get install libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libsm6 libxkbcommon0`.

The muscle and bone GLB files under `data/atlas/meshes/` are compressed with meshopt, which Blender cannot read.
`uv run python -m atlas release` writes a folder with plain GLB files in `release/`.

## Tests

```bash
npx playwright install --with-deps chromium    # once
npm test
```

Stop `npm run serve` before `npm test`.

## Sources and method

The shapes come from BodyParts3D release 3.0. We turned them into our own frame, reduced the triangles and
computed joint centres and attachment areas from them.

The records were written by AI agents (Anthropic's Claude) from saved passages of anatomy books, university
pages, Wikipedia and studies, in our own words. [docs/SOURCES.md](docs/SOURCES.md) lists every source. The
movements were written by hand as descriptions, with AI help, and posed by our own tools.

## Checks so far

- Automated tests check the format of every record, that the files match their checksums, and that an attachment
  area that differs between left and right is marked low confidence. When the records were written, the tools also checked that no run of seven words was copied from
  the saved books and pages. Those saved texts aren't in this repository, and you can't rerun that check.
- Separate AI agents checked samples of the records against the sources. They did not check every record.
- No person with anatomy training has read them.
- The browser tests check that each movement in the viewer goes the way its name says.
- [data/consistency.md](data/consistency.md) lists pairs that look alike and may need a second look.

## Limits

- Not medical advice, and not for diagnosis or treatment.
- The body is one man's.
- Attachment areas are computed guesses. Each one carries a confidence.
- Where no source said something, the field is empty. 540 of 773 actions have no role (prime mover or helper).
- Some muscles have no shape: 210 records have their own, 18 are covered through their parts, the rest have none.
- Muscles bend with the bones but don't contract or slide over each other. Around a raised arm and a deeply
  bent knee some of them stretch or thin out in ways a real muscle doesn't.
- The shoulder blade on the ribs is the weakest joint.
- Speed on a real phone has not been measured.

## Licence and credit

Code: [MIT](LICENSE). Data, shapes, skeleton and movements: [CC BY 4.0](LICENSE-DATA). Third-party parts keep
their own licences: [CREDITS.md](CREDITS.md).
Which folder is under which licence: [LICENSES.md](LICENSES.md).

If you use it, copy this line:

> anatomic-tom by Joe Muller (CC BY 4.0). Contains BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International, changed.

The shapes come from BodyParts3D. BodyParts3D asks for its credit in these words (the database's own page and its licence page differ):

- BodyParts3D, Copyright© The Database Center for Life Science, licensed under CC BY 4.0
- BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International

To cite the project, see [CITATION.cff](CITATION.cff).

## Mistakes and improvements

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Folder layout

| Path | Holds |
|---|---|
| `data/records/` | the hand-edited records, one TOML file per muscle |
| `data/atlas/` | shapes, generated records, attachment areas, movement rig |
| `data/skeleton/` | skeleton and character, see [docs/SKELETON.md](docs/SKELETON.md) |
| `data/examples/movements/` | the three movements, see [docs/EXPORT.md](docs/EXPORT.md) |
| `data/canonical/` | the muscle list |
| `schema/`, `vocab/` | JSON Schema and the allowed words |
| `atlas/`, `tools/` | checker, builder, release and import tools (Python) |
| `web/` | the viewer |
