// Compress GLB files in place: drop normals (the viewer computes them), quantise, meshopt.
//   node tools/pack_meshes.mjs <folder>...
import { readdir } from "node:fs/promises";
import { join } from "node:path";
import { Logger, NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { dedup, meshopt, prune } from "@gltf-transform/functions";
import { MeshoptEncoder } from "meshoptimizer";

await MeshoptEncoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.encoder": MeshoptEncoder });

let count = 0;
for (const folder of process.argv.slice(2)) {
  for (const name of (await readdir(folder)).filter((n) => n.endsWith(".glb")).sort()) {
    const path = join(folder, name);
    const document = await io.read(path);
    document.setLogger(new Logger(Logger.Verbosity.WARN));
    for (const mesh of document.getRoot().listMeshes()) {
      for (const primitive of mesh.listPrimitives()) {
        for (const semantic of primitive.listSemantics()) {
          if (semantic !== "POSITION") primitive.setAttribute(semantic, null);
        }
        primitive.setMaterial(null);
      }
    }
    await document.transform(prune(), dedup(), meshopt({ encoder: MeshoptEncoder, level: "medium" }));
    await io.write(path, document);
    count++;
  }
}
console.log(`packed ${count} files`);
