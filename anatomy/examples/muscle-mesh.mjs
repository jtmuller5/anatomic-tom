// Read a muscle's 3D shapes in JavaScript. Run `npm ci` first, then:
//     node examples/muscle-mesh.mjs [muscle_id]
import { readFile } from "node:fs/promises";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";

const data = new URL("../data/atlas/", import.meta.url);
const read = async (name) => JSON.parse(await readFile(new URL(name, data)));
const wanted = process.argv[2] ?? "brachialis_muscle";

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.decoder": MeshoptDecoder });
const matched = (await read("shape-matches.json")).matched[wanted];
if (!matched) throw new Error(`${wanted} has no shape of its own`);
const shapes = (await read("shapes.json")).filter((s) => matched.files.includes(s.file));

for (const shape of shapes) {
  const document = await io.read(new URL(shape.mesh, data).pathname);
  let vertices = 0, triangles = 0;
  const low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
  for (const node of document.getRoot().listNodes()) {
    const matrix = node.getWorldMatrix();
    for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
      const positions = primitive.getAttribute("POSITION");
      vertices += positions.getCount();
      triangles += primitive.getIndices().getCount() / 3;
      for (let i = 0; i < positions.getCount(); i++) {
        const [x, y, z] = positions.getElement(i, []);
        for (let k = 0; k < 3; k++) {
          const v = matrix[k] * x + matrix[k + 4] * y + matrix[k + 8] * z + matrix[k + 12];
          low[k] = Math.min(low[k], v);
          high[k] = Math.max(high[k], v);
        }
      }
    }
  }
  const size = high.map((v, k) => (v - low[k]).toFixed(3)).join(" x ");
  console.log(`${shape.name}: ${vertices} vertices, ${triangles} triangles, ${size} m (${shape.mesh})`);
}
