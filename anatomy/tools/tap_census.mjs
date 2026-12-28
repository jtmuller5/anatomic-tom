// Which muscles can a tap reach? Looks at the body from eight sides, as the viewer picks.
//   npm run data && node --experimental-transform-types --no-warnings tools/tap_census.mjs
//
// Writes data/rig/tap-census.csv (every muscle shape) and data/atlas/views.json
// (the side each shape is best seen from, which the viewer turns to).
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { MeshoptDecoder } from "meshoptimizer";
import { Matrix4, Vector3 } from "three";
import { choose } from "../web/src/tap.ts";

const DATA = "data/atlas";
const PIXEL = 0.003;
const TURNS = [0, 45, 90, 135, 180, -135, -90, -45];
/** Fewer pixels than this, over all sides, is no target for a finger. */
const REACHABLE = 12;
const LAYERS = 8;

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ "meshopt.decoder": MeshoptDecoder });
const atlas = JSON.parse(readFileSync("web/public/data/atlas/atlas.json", "utf8"));
const through = JSON.parse(readFileSync("vocab/tap-through.json", "utf8"));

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

const parts = [];
for (const shape of atlas.shapes) parts.push({ shape, ...(await mesh(shape.mesh)) });
const muscleCount = parts.length;
for (const bone of atlas.skeleton) {
  for (const path of Object.values(bone.mesh.value)) parts.push({ shape: null, ...(await mesh(path)) });
}
const records = parts.map((p) => new Set(p.shape?.records ?? []));
const pairs = through.map((t) => [t.through, t.to]);
const reaches = (cover, under) => pairs.some(([a, b]) => records[cover].has(a) && records[under].has(b));

/** For every pixel of one side: the shapes along the line of sight, nearest first. */
function look(turn) {
  const t = (turn * Math.PI) / 180, sin = Math.sin(t), cos = Math.cos(t);
  const width = Math.ceil(2.2 / PIXEL), height = Math.ceil(2.0 / PIXEL);
  const ids = new Int16Array(width * height * LAYERS).fill(-1);
  const depths = new Float32Array(width * height * LAYERS).fill(Infinity);
  function keep(pixel, id, depth) {
    const base = pixel * LAYERS;
    let slot = -1;
    for (let i = 0; i < LAYERS; i++) {
      if (ids[base + i] === id) {
        if (depths[base + i] <= depth) return;
        slot = i;
        break;
      }
    }
    if (slot < 0) {
      if (depth >= depths[base + LAYERS - 1]) return;
      slot = LAYERS - 1;
    }
    for (; slot && depths[base + slot - 1] > depth; slot--) {
      ids[base + slot] = ids[base + slot - 1];
      depths[base + slot] = depths[base + slot - 1];
    }
    ids[base + slot] = id;
    depths[base + slot] = depth;
  }
  parts.forEach((part, id) => {
    const p = part.positions, points = p.length / 3;
    const x = new Float32Array(points), y = new Float32Array(points), z = new Float32Array(points);
    for (let v = 0; v < points; v++) {
      x[v] = (p[3 * v] * cos - p[3 * v + 2] * sin + 1.1) / PIXEL;
      y[v] = (p[3 * v + 1] + 0.1) / PIXEL;
      z[v] = -(p[3 * v] * sin + p[3 * v + 2] * cos);
    }
    for (let i = 0; i < part.index.length; i += 3) {
      const a = part.index[i], b = part.index[i + 1], c = part.index[i + 2];
      const area = (x[b] - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (y[b] - y[a]);
      if (!area) continue;
      for (let py = Math.ceil(Math.min(y[a], y[b], y[c]) - 0.5); py + 0.5 <= Math.max(y[a], y[b], y[c]); py++) {
        for (let px = Math.ceil(Math.min(x[a], x[b], x[c]) - 0.5); px + 0.5 <= Math.max(x[a], x[b], x[c]); px++) {
          const cx = px + 0.5, cy = py + 0.5;
          const wb = ((cx - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (cy - y[a])) / area;
          const wc = ((x[b] - x[a]) * (cy - y[a]) - (cx - x[a]) * (y[b] - y[a])) / area;
          if (wb < 0 || wc < 0 || wb + wc > 1 || px < 0 || py < 0 || px >= width || py >= height) continue;
          keep(py * width + px, id, z[a] + wb * (z[b] - z[a]) + wc * (z[c] - z[a]));
        }
      }
    }
  });
  return { ids, depths, pixels: width * height };
}

const tapped = parts.map(() => TURNS.map(() => 0));
/** Pixels in front of every bone: what shows when the muscles over it are hidden. */
const peeled = parts.map(() => TURNS.map(() => 0));
const least = parts.map(() => Infinity);
const covers = parts.map(() => new Map());
TURNS.forEach((turn, view) => {
  const { ids, depths, pixels } = look(turn);
  const hits = [];
  for (let pixel = 0; pixel < pixels; pixel++) {
    const base = pixel * LAYERS;
    if (ids[base] < 0) continue;
    hits.length = 0;
    for (let i = 0; i < LAYERS && ids[base + i] >= 0; i++) {
      hits.push({ shape: ids[base + i], distance: depths[base + i] });
    }
    const picked = choose(hits, reaches);
    tapped[picked][view]++;
    for (let i = 0; i < hits.length; i++) {
      const id = hits[i].shape;
      if (id >= muscleCount) break;
      peeled[id][view]++;
      if (id === picked) continue;
      // Skin of the body first: how few muscles lie over this one anywhere, and which.
      if (i < least[id]) least[id] = i;
      if (i) covers[id].set(hits[i - 1].shape, (covers[id].get(hits[i - 1].shape) ?? 0) + 1);
    }
  }
});

const sum = (list) => list.reduce((a, b) => a + b, 0);
const views = {};
const rows = ["shape,side,record,pixels_tapped,reachable,best_view,fewest_muscles_over,mostly_under,way"];
for (let id = 0; id < muscleCount; id++) {
  const { shape } = parts[id];
  const counts = sum(tapped[id]) >= REACHABLE ? tapped[id] : peeled[id];
  const most = Math.max(...counts);
  // The front, unless another side shows clearly more; then the back, then a side.
  const order = [0, 180, 90, -90, 45, -45, 135, -135];
  const best = order.find((turn) => counts[TURNS.indexOf(turn)] >= 0.8 * most);
  if (best) views[shape.file] = best;
  const cover = [...covers[id]].sort((a, b) => b[1] - a[1])[0];
  const reachable = sum(tapped[id]) >= REACHABLE;
  rows.push([`"${shape.name}"`, shape.side, shape.records[0] ?? "", sum(tapped[id]), reachable ? "yes" : "no", best,
    reachable ? 0 : Number.isFinite(least[id]) ? least[id] : "",
    reachable || !cover ? "" : `"${parts[cover[0]].shape.name}"`,
    // Under another muscle: hide what covers it. Under bone from every side: only search finds it.
    reachable ? "tap" : sum(peeled[id]) >= REACHABLE ? "hide what covers it" : "search only"].join(","));
}
writeFileSync("data/rig/tap-census.csv", rows.join("\n") + "\n");
writeFileSync(join(DATA, "views.json"), JSON.stringify(views) + "\n");
console.log(`${muscleCount} muscle shapes, ${rows.filter((r) => r.includes(",no,")).length} no tap reaches`);
