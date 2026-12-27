// Load each GLB in three.js, play its animation and write where every node is at every key.
//   node tools/check_glb.mjs <out.json> <file.glb>...
import { readFile, writeFile } from "node:fs/promises";
import { AnimationMixer, LoopOnce, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

globalThis.self = globalThis;
const [out, ...files] = process.argv.slice(2);
const found = {};
for (const path of files) {
  const bytes = await readFile(path);
  const data = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const gltf = await new GLTFLoader().parseAsync(data, "");
  const clip = gltf.animations[0];
  const times = clip.tracks[0].times;
  const mixer = new AnimationMixer(gltf.scene);
  const action = mixer.clipAction(clip);
  action.setLoop(LoopOnce);
  action.clampWhenFinished = true;
  action.play();
  const json = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const names = json.skins[0].joints.map((i) => json.nodes[i].name);
  const nodes = names.map((n) => gltf.scene.getObjectByName(n));
  const at = new Vector3();
  const frames = Array.from(times, (t) => {
    mixer.setTime(t);
    gltf.scene.updateMatrixWorld(true);
    return nodes.map((n) => at.setFromMatrixPosition(n.matrixWorld).toArray());
  });
  let skinned = 0;
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) skinned++; });
  found[path] = { names, frames, duration: clip.duration, skinned };
}
await writeFile(out, JSON.stringify(found));
console.log(`three.js loaded ${files.length} files`);
