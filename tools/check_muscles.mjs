// Do the muscles survive the strength movements? Runs the viewer's own pose.ts and skin.ts.
//   node --experimental-transform-types --no-warnings tools/check_muscles.mjs [out.csv]
//
// For each movement at the start, middle and end:
//   stretch: edge length against rest, the 99.9th percentile over all muscle edges that moved;
//   torn: share of those edges longer than twice their rest length plus 5 mm;
//   inside: share of moved muscle points more than 8 mm deeper inside a bone than at rest.
import { readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";
import { Matrix4, Vector3 } from "three";
import { Poser } from "../web/src/pose.ts";
import { BoneField, dualQuat, skinPoint, weigh } from "../web/src/skin.ts";

const DATA = "data/atlas";
const MOVES = [
  ["hip", "extension"], ["knee", "extension"], ["elbow", "flexion"], ["elbow", "extension"],
  ["glenohumeral", "horizontal_abduction"], ["glenohumeral", "extension"], ["glenohumeral", "abduction"],
  ["scapulothoracic", "retraction"], ["scapulothoracic", "elevation"], ["lumbar_spine", "extension"], ["ankle", "plantarflexion"],
  // Not among the ten, but the deepest bends there are.
  ["hip", "flexion"], ["knee", "flexion"], ["glenohumeral", "flexion"], ["lumbar_spine", "flexion"],
];
const DEPTH = 0.008;

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder });
const read = (name) => JSON.parse(readFileSync(join(DATA, name), "utf8"));

async function mesh(path) {
  const document = await io.read(join(DATA, path));
  const positions = [], index = [];
  for (const node of document.getRoot().listNodes()) {
    const m = new Matrix4().fromArray(node.getWorldMatrix());
    for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
      const first = positions.length / 3;
      const points = primitive.getAttribute("POSITION");
      const at = new Vector3();
      for (let i = 0; i < points.getCount(); i++) {
        positions.push(...at.fromArray(points.getElement(i, [])).applyMatrix4(m).toArray());
      }
      for (const i of primitive.getIndices().getArray()) index.push(first + i);
    }
  }
  return { positions: Float32Array.from(positions), index: Uint32Array.from(index) };
}

const bones = [];
for (const entry of read("skeleton.json")) {
  for (const [side, path] of Object.entries(entry.mesh.value)) {
    bones.push({ bone: entry.bone, side, mesh: basename(path, ".glb"), ...(await mesh(path)) });
  }
}
const muscles = [];
for (const shape of read("shapes.json")) muscles.push({ name: shape.name, ...(await mesh(shape.mesh)) });

let clock = performance.now();
const field = new BoneField();
bones.forEach((b, i) => field.add(i, b.positions, b.index));
for (const muscle of muscles) muscle.weights = weigh(muscle.positions, muscle.index, field);
const weighing = performance.now() - clock;
if (process.env.WEIGH_ONLY) { console.log(weighing); process.exit(0); }
const points = muscles.reduce((n, m) => n + m.positions.length / 3, 0);
console.log(`${muscles.length} muscles, ${points} points, weights in ${(weighing / 1000).toFixed(1)} s`);

// Each bone as surface points with outward directions, to tell how deep a point is inside.
const surface = bones.map((b) => {
  const out = [];
  const [a, c, d, n, p] = [0, 1, 2, 3, 4].map(() => new Vector3());
  for (let t = 0; t < b.index.length; t += 3) {
    a.fromArray(b.positions, b.index[t] * 3);
    c.fromArray(b.positions, b.index[t + 1] * 3);
    d.fromArray(b.positions, b.index[t + 2] * 3);
    n.subVectors(c, a).cross(p.subVectors(d, a)).normalize();
    const steps = Math.max(1, Math.ceil(Math.max(a.distanceTo(c), c.distanceTo(d), d.distanceTo(a)) / 0.006));
    for (let i = 0; i <= steps; i++) {
      for (let j = 0; j <= steps - i; j++) {
        p.copy(a).multiplyScalar(1 - (i + j) / steps).addScaledVector(c, i / steps).addScaledVector(d, j / steps);
        out.push([p.clone(), n.clone()]);
      }
    }
  }
  return out;
});

const CELL = 0.02;
function depthFinder(matrices) {
  const cells = new Map();
  const key = (v) => `${Math.floor(v.x / CELL)} ${Math.floor(v.y / CELL)} ${Math.floor(v.z / CELL)}`;
  surface.forEach((list, bone) => {
    for (const [point, normal] of list) {
      const p = point.clone().applyMatrix4(matrices[bone]);
      const n = normal.clone().transformDirection(matrices[bone]);
      const k = key(p);
      if (!cells.has(k)) cells.set(k, []);
      cells.get(k).push([p, n]);
    }
  });
  const at = new Vector3();
  return (v) => {
    let best = CELL * CELL, depth = 0;
    for (let i = -1; i <= 1; i++) {
      for (let j = -1; j <= 1; j++) {
        for (let k = -1; k <= 1; k++) {
          for (const [p, n] of cells.get(key(at.set(v.x + i * CELL, v.y + j * CELL, v.z + k * CELL))) ?? []) {
            const d = p.distanceToSquared(v);
            if (d < best) [best, depth] = [d, -at.subVectors(v, p).dot(n)];
          }
        }
      }
    }
    return depth;
  };
}

const still = new Matrix4();
const restDepth = depthFinder(bones.map(() => still));
const rest = muscles.map((m) => Array.from({ length: m.positions.length / 3 },
  (_, v) => restDepth(new Vector3().fromArray(m.positions, v * 3))));

const poser = new Poser(read("rig.json"));
const rows = ["joint,movement,at,stretch_999,shrink_001,torn_percent,inside_percent,worst_inside_muscle,least_volume,least_volume_muscle"];
const poses = new Float32Array(bones.length * 8);
for (const [joint, movement] of MOVES) {
  const move = poser.find(joint, movement);
  if (!move) throw new Error(`no movement ${joint} ${movement}`);
  for (const [label, at] of [["start", 0], ["middle", 0.5], ["end", 1]]) {
    const matrices = bones.map((b) => poser.matrix(move, at, move.sides === "bone" ? "both" : "left", b));
    matrices.forEach((m, i) => dualQuat(m, poses, i * 8));
    const depth = depthFinder(matrices);
    const stretches = [];
    let edges = 0, torn = 0, moved = 0, inside = 0, worst = [0, ""], thinnest = [1, ""];
    muscles.forEach((muscle, i) => {
      const count = muscle.positions.length / 3;
      const posed = [], shifted = new Uint8Array(count);
      let here = 0;
      for (let v = 0; v < count; v++) {
        const from = new Vector3().fromArray(muscle.positions, v * 3);
        posed.push(skinPoint(from.clone(), muscle.weights, v, poses));
        if (posed[v].distanceTo(from) > 0.001) {
          shifted[v] = 1;
          moved++;
          if (depth(posed[v]) - Math.max(0, rest[i][v]) > DEPTH) here++;
        }
      }
      // The space a muscle encloses, against rest: a muscle that collapses loses it.
      if (shifted.includes(1)) {
        // Measured from the muscle's own middle, so a small hole in a mesh does not count.
        const volume = (at) => {
          const middle = new Vector3();
          const points = muscle.positions.length / 3;
          for (let v = 0; v < points; v++) middle.add(at(v));
          middle.divideScalar(points);
          let sum = 0;
          for (let t = 0; t < muscle.index.length; t += 3) {
            const [a, b, c] = [0, 1, 2].map((k) => at(muscle.index[t + k]).clone().sub(middle));
            sum += a.dot(b.cross(c));
          }
          return Math.abs(sum) / 6;
        };
        const before = volume((v) => new Vector3().fromArray(muscle.positions, v * 3));
        // Slivers and thin sheets have no volume to speak of.
        const ratio = before > 5e-6 ? volume((v) => posed[v]) / before : 1;
        if (ratio < thinnest[0]) thinnest = [ratio, muscle.name];
      }
      inside += here;
      if (here > worst[0]) worst = [here, muscle.name];
      for (let t = 0; t < muscle.index.length; t += 3) {
        for (let k = 0; k < 3; k++) {
          const a = muscle.index[t + k], b = muscle.index[t + ((k + 1) % 3)];
          if (!shifted[a] && !shifted[b]) continue;
          const before = Math.hypot(...[0, 1, 2].map((x) => muscle.positions[a * 3 + x] - muscle.positions[b * 3 + x]));
          const after = posed[a].distanceTo(posed[b]);
          edges++;
          if (after > 2 * before + 0.005) torn++;
          if (before > 0.001) stretches.push(after / before);
        }
      }
    });
    stretches.sort((a, b) => a - b);
    const percent = (n, of) => (of ? (100 * n) / of : 0).toFixed(2);
    rows.push([joint, movement, label, (stretches[Math.floor(stretches.length * 0.999)] ?? 1).toFixed(2),
      (stretches[Math.floor(stretches.length * 0.001)] ?? 1).toFixed(2),
      percent(torn, edges), percent(inside, moved), worst[1], thinnest[0].toFixed(2), thinnest[1]].join(","));
    console.log(rows.at(-1));
  }
}
writeFileSync(process.argv[2] ?? "data/rig/muscle-check.csv", rows.join("\n") + "\n");
