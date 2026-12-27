// The atlas GLBs as plain glTF: meshopt and quantisation taken out, node transforms baked in.
//   node tools/plain_glb.mjs <meshes folder> <out folder>
import { mkdir, readdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { clearNodeTransform, dequantize } from "@gltf-transform/functions";
import { MeshoptDecoder } from "meshoptimizer";

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder });

const [from, to] = process.argv.slice(2);
let count = 0;
for (const kind of ["bones", "muscles"]) {
  await mkdir(join(to, kind), { recursive: true });
  for (const name of (await readdir(join(from, kind))).filter((n) => n.endsWith(".glb")).sort()) {
    const document = await io.read(join(from, kind, name));
    await document.transform(dequantize());
    for (const node of document.getRoot().listNodes()) if (node.getMesh()) clearNodeTransform(node);
    for (const extension of document.getRoot().listExtensionsUsed()) extension.dispose();
    await writeFile(join(to, kind, name), await io.writeBinary(document));
    count++;
  }
}
console.log(`wrote ${count} meshes`);
