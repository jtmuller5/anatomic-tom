// Decode the atlas GLBs (meshopt, quantised) into plain numbers for Python.
//   node tools/dump_meshes.mjs <data set> <out.bin> <out.json>
// The .bin holds float64 positions then uint32 indices per file; the .json says where.
import { readdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder });

const [dataset, binPath, indexPath] = process.argv.slice(2);
const chunks = [];
const index = {};
let offset = 0;
const push = (array) => {
  const at = offset;
  const bytes = Buffer.from(array.buffer, array.byteOffset, array.byteLength);
  const pad = Buffer.alloc((8 - (bytes.length % 8)) % 8);
  chunks.push(bytes, pad);
  offset += bytes.length + pad.length;
  return at;
};
for (const kind of ["bones", "muscles"]) {
  const folder = join(dataset, "meshes", kind);
  for (const name of (await readdir(folder)).filter((n) => n.endsWith(".glb")).sort()) {
    const document = await io.read(join(folder, name));
    const positions = [];
    const indices = [];
    for (const node of document.getRoot().listNodes()) {
      const mesh = node.getMesh();
      if (!mesh) continue;
      const m = node.getWorldMatrix();
      for (const primitive of mesh.listPrimitives()) {
        const base = positions.length / 3;
        const attribute = primitive.getAttribute("POSITION");
        const v = [0, 0, 0];
        for (let i = 0; i < attribute.getCount(); i++) {
          attribute.getElement(i, v);
          positions.push(
            m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12],
            m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13],
            m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14]);
        }
        const source = primitive.getIndices();
        for (let i = 0; i < source.getCount(); i++) indices.push(base + source.getScalar(i));
      }
    }
    index[`meshes/${kind}/${name}`] = {
      positions: [push(new Float64Array(positions)), positions.length / 3],
      indices: [push(new Uint32Array(indices)), indices.length / 3],
    };
  }
}
await writeFile(binPath, Buffer.concat(chunks));
await writeFile(indexPath, JSON.stringify(index));
console.log(`decoded ${Object.keys(index).length} meshes`);
