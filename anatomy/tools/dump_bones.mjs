// Decode the committed bone GLBs for tools/fit_rig.py, which cannot read meshopt.
//   node tools/dump_bones.mjs <data folder> <out folder>
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";

const [data, out] = process.argv.slice(2);
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder });

const skeleton = JSON.parse(await readFile(join(data, "skeleton.json"), "utf8"));
const shapes = [];
const chunks = [];
for (const entry of skeleton) {
  for (const [side, path] of Object.entries(entry.mesh.value)) {
    const document = await io.read(join(data, path));
    const positions = [];
    const triangles = [];
    for (const node of document.getRoot().listNodes()) {
      // Quantised positions are scaled back by the node's own transform.
      const m = node.getWorldMatrix();
      for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
        const first = positions.length / 3;
        const points = primitive.getAttribute("POSITION");
        for (let i = 0; i < points.getCount(); i++) {
          const [x, y, z] = points.getElement(i, []);
          for (let row = 0; row < 3; row++) {
            positions.push(m[row] * x + m[4 + row] * y + m[8 + row] * z + m[12 + row]);
          }
        }
        const indices = primitive.getIndices();
        for (let i = 0; i < indices.getCount(); i++) triangles.push(first + indices.getScalar(i));
      }
    }
    shapes.push({
      bone: entry.bone, name: entry.name.value, side,
      mesh: path.split("/").pop().replace(/\.glb$/, ""),
      vertices: positions.length / 3, triangles: triangles.length / 3,
    });
    chunks.push(Buffer.from(new Float32Array(positions).buffer), Buffer.from(new Uint32Array(triangles).buffer));
  }
}
await writeFile(join(out, "bones.json"), JSON.stringify(shapes));
await writeFile(join(out, "bones.bin"), Buffer.concat(chunks));
