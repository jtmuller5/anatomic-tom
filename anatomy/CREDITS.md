# Credits

## The line to copy

If you show the model, or anything made from its data, paste this:

> anatomic-tom by Joe Muller (CC BY 4.0). Contains BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International, changed.

## The 3D shapes: BodyParts3D

> BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International

- Creator: The Database Center for Life Science (DBCLS), Japan.
- Source: <https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html>, release 3.0 (the files with 99% polygon reduction).
  The required wording above is from <https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html>, last updated 2025/02/27.
- Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Downloaded on 25 December 2026 from the LSDB Archive under CC BY 4.0. Copies released earlier carried CC BY-SA 2.1
  Japan.
- What we changed: turned and moved the shapes into our own frame, scaled millimetres to metres, reduced the
  triangles, and compressed them as GLB. We also computed joint centres, axes and attachment areas from them.

Everything computed from the shapes carries the same credit.

## Muscle facts

The records state what muscles attach to and what they do. Each field names the source it was read from, and
[docs/SOURCES.md](docs/SOURCES.md) lists every one with its licence or terms and how it was used. No figures or passages from
a book or paper are passed on. Some cross-check notes quote a few words, with the source named.

## Names and ids

- Terminologia Anatomica 2nd edition (TA2), FIPAT: Latin and English names, term numbers and page numbers.
  Cite it as:

  "FIPAT. Terminologia Anatomica. 2nd ed. FIPAT.library.dal.ca. Federative International Programme for Anatomical
  Terminology, 2019"

  FIPAT publishes its document under CC BY-ND 4.0 and states that the
  individual terms are in the public domain. We pass on individual terms and numbers, not FIPAT's tables.
- Foundational Model of Anatomy (FMA): identifiers only, as BodyParts3D gives them.

data/crosscheck/attachments-models.md reports distances between our computed attachment areas and the muscle paths
of other models: the two above, arm26 (CC BY 3.0, its authors, <https://github.com/opensim-org/opensim-models>) and
MyoTorso from MyoSim (Apache 2.0, <https://github.com/MyoHub/myo_sim>). No file of those models is included.

## Exercise names

free-exercise-db by yuhonas and contributors, <https://github.com/yuhonas/free-exercise-db>, Unlicense (public
domain). Exercise names and muscle roles start there, and we matched them to our muscles. None of its
photographs or instructions are included.

## Joint ranges and movement data

The source of every range is in [docs/SOURCES.md](docs/SOURCES.md) (ids that start with `mv_`). Two OpenSim
models contribute numbers that are in our data:

- Gait 2392 (Delp, Loan, Hoy, Zajac, Topp, Rosen, Thelen, Anderson, Seth and others), from <https://github.com/opensim-org/opensim-models>, CC BY 3.0. We took axis
  values and used them on our own skeleton. [Licence and authors](third_party/opensim-gait2392-CC-BY-3.0.txt).
- Rajagopal full body model (Rajagopal et al., IEEE TBME 63(10), 2016, doi:10.1109/TBME.2016.2586891), from
  <https://simtk.org/projects/full_body>, MIT.
  We took angle values and used them on our own skeleton. [Licence](third_party/opensim-rajagopal-MIT.txt).

## Our own parts

Code: MIT, see [LICENSE](LICENSE). Records, computed data, skeleton and movements: CC BY 4.0 by Joe Muller, see
[LICENSE-DATA](LICENSE-DATA). Which folder is under which: [LICENSES.md](LICENSES.md). AI tools (Anthropic's Claude) helped to write the records, the code and the movements.

## Libraries

| name | by | licence | in the built viewer | source |
|---|---|---|---|---|
| @gltf-transform/core | Don McCurdy | MIT | no | <https://github.com/donmccurdy/glTF-Transform> |
| @gltf-transform/extensions | Don McCurdy | MIT | no | <https://github.com/donmccurdy/glTF-Transform> |
| @gltf-transform/functions | Don McCurdy | MIT | no | <https://github.com/donmccurdy/glTF-Transform> |
| @playwright/test | Microsoft Corporation | Apache-2.0 | no | <https://github.com/microsoft/playwright> |
| @types/node | DefinitelyTyped contributors | MIT | no | <https://github.com/DefinitelyTyped/DefinitelyTyped> |
| @types/three | DefinitelyTyped contributors | MIT | no | <https://github.com/DefinitelyTyped/DefinitelyTyped> |
| fast-simplification | PyVista developers | MIT | no | <https://github.com/pyvista/fast-simplification> |
| gltf-validator | The Khronos Group | Apache-2.0 | no | <https://github.com/KhronosGroup/glTF-Validator> |
| jsonschema | Julian Berman | MIT | no | <https://github.com/python-jsonschema/jsonschema> |
| meshoptimizer | Arseny Kapoulkine | [MIT](third_party/meshoptimizer-MIT.txt) | yes, the decoder | <https://github.com/zeux/meshoptimizer> |
| numpy | NumPy Developers | BSD-3-Clause and others for bundled parts | no | <https://github.com/numpy/numpy> |
| pytest | Holger Krekel and others | MIT | no | <https://github.com/pytest-dev/pytest> |
| rtree | Sean Gillies and contributors | MIT | no | <https://github.com/Toblerity/rtree> |
| scipy | SciPy Developers | BSD-3-Clause | no | <https://github.com/scipy/scipy> |
| three | three.js authors | [MIT](third_party/three-MIT.txt) | yes | <https://github.com/mrdoob/three.js> |
| trimesh | Michael Dawson-Haggerty | MIT | no | <https://github.com/mikedh/trimesh> |
| typescript | Microsoft | Apache-2.0 | no | <https://github.com/microsoft/TypeScript> |
| vite | Evan You and Vite contributors | MIT | no | <https://github.com/vitejs/vite> |

We did not change any of these libraries. The viewer uses the system's fonts and no icon set.
