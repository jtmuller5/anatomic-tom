// Where web/src/pose.ts puts every bone during each movement, for tools/check_joints.py.
//   node --experimental-transform-types tools/pose_matrices.mjs <data folder> <out.json>
import { readFile, writeFile } from "node:fs/promises";
import { basename, join } from "node:path";
import { Poser } from "../web/src/pose.ts";

const [data, out] = process.argv.slice(2);
const read = async (name) => JSON.parse(await readFile(join(data, name), "utf8"));
const poser = new Poser(await read("rig.json"));
const shapes = (await read("skeleton.json")).flatMap((entry) => Object.entries(entry.mesh.value)
  .map(([side, path]) => ({ bone: entry.bone, side, mesh: basename(path, ".glb") })));

const still = JSON.stringify([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
const moves = poser.rig.movements.filter((m) => !m.reverse_of).map((move) => ({
  joint: move.joint,
  movement: move.movement,
  sides: move.sides,
  frames: [0, 0.25, 0.5, 0.75, 1].map((progress) => Object.fromEntries(shapes.flatMap((shape) => {
    // Both limbs at once; a spine or jaw movement as the left muscle makes it.
    const matrix = poser.matrix(move, progress, move.sides === "bone" ? "both" : "left", shape);
    const values = matrix.elements.map((v) => Math.round(v * 1e6) / 1e6 + 0);
    return JSON.stringify(values) === still ? [] : [[`${shape.side}:${shape.mesh}`, values]];
  }))),
}));
await writeFile(out, JSON.stringify(moves));
