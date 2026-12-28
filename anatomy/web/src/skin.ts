/**
 * How muscles follow bones. No DOM and no drawing: the viewer, the picking
 * while posed and tools/check_muscles.mjs all use this.
 *
 * Each muscle point follows the bone it lies closest to. Where two bones are
 * about as close, as at a joint, it follows both; the shares are then evened
 * out along the muscle's surface, so neighbouring points move alike and nothing
 * tears. Poses are blended as dual quaternions, which keep a bent muscle from
 * pinching the way blended matrices do.
 */
import { Matrix4, Quaternion, Vector3 } from "three";

/** Bones each muscle point follows at most. */
export const INFLUENCES = 4;
/** A muscle point this near a bone (metres) is held by it, and not evened out. */
const TOUCH = 0.006;
/** Spacing of the points that stand for a bone's surface. */
const SPACING = 0.006;
/** How sharply the nearer bone wins. */
const SHARPNESS = 6;
/** Passes of evening out along the surface. */
const SWEEPS = 30;
const LEAF = 12;
/** A bone with less than this share of the nearest one's pull is left out. */
const FAINT = 0.02;
const REACH = FAINT ** (-1 / SHARPNESS);
/** Nearer than this, a bone's pull grows no stronger. */
const FLOOR = 0.002;

export interface Weights {
  /** INFLUENCES bone numbers per point. */
  bones: Uint8Array;
  /** Their shares out of 255, matching `bones`. */
  shares: Uint8Array;
}

interface Node {
  from: number;
  to: number;
  axis: number;
  split: number;
  low?: Node;
  high?: Node;
}

/** The bone surfaces as points in a tree, to ask which bones are nearest a place. */
export class BoneField {
  private points: number[] = [];
  private labels: number[] = [];
  private order: Int32Array | null = null;
  private root: Node | null = null;
  // The points again, in tree order, so that a leaf reads one stretch of memory.
  private at = new Float64Array(0);
  private of = new Uint8Array(0);

  /** Add one bone, as triangles. `bone` is its number in the pose, under 256. */
  add(bone: number, positions: ArrayLike<number>, index: ArrayLike<number>): void {
    const a = new Vector3(), b = new Vector3(), c = new Vector3(), p = new Vector3();
    const at = (v: Vector3, i: number) => v.set(positions[3 * i]!, positions[3 * i + 1]!, positions[3 * i + 2]!);
    const seen = new Set<string>();
    for (let t = 0; t < index.length; t += 3) {
      at(a, index[t]!);
      at(b, index[t + 1]!);
      at(c, index[t + 2]!);
      const longest = Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a));
      const n = Math.max(1, Math.ceil(longest / SPACING));
      for (let i = 0; i <= n; i++) {
        for (let j = 0; j <= n - i; j++) {
          p.copy(a).multiplyScalar(1 - (i + j) / n).addScaledVector(b, i / n).addScaledVector(c, j / n);
          // One point per small cell is enough.
          const cell = `${Math.round(p.x / 0.003)} ${Math.round(p.y / 0.003)} ${Math.round(p.z / 0.003)}`;
          if (seen.has(cell)) continue;
          seen.add(cell);
          this.points.push(p.x, p.y, p.z);
          this.labels.push(bone);
        }
      }
    }
    this.root = null;
  }

  private build(from: number, to: number): Node {
    const order = this.order!;
    if (to - from <= LEAF) return { from, to, axis: -1, split: 0 };
    let axis = 0, wide = -1;
    for (let k = 0; k < 3; k++) {
      let low = Infinity, high = -Infinity;
      for (let i = from; i < to; i++) {
        const value = this.points[order[i]! * 3 + k]!;
        low = Math.min(low, value);
        high = Math.max(high, value);
      }
      if (high - low > wide) [axis, wide] = [k, high - low];
    }
    order.subarray(from, to).sort((x, y) => this.points[x * 3 + axis]! - this.points[y * 3 + axis]!);
    const middle = (from + to) >> 1;
    return { from, to, axis, split: this.points[order[middle]! * 3 + axis]!,
      low: this.build(from, middle), high: this.build(middle, to) };
  }

  /**
   * The `count` nearest different bones to a place, as [bone, distance], nearest
   * first, leaving out any too far to matter beside the nearest.
   */
  nearest(x: number, y: number, z: number, count = INFLUENCES): [number, number][] {
    if (!this.root) {
      this.order = Int32Array.from(this.labels, (_, i) => i);
      this.root = this.build(0, this.labels.length);
      this.at = new Float64Array(this.labels.length * 3);
      this.of = new Uint8Array(this.labels.length);
      this.order.forEach((n, i) => {
        for (let k = 0; k < 3; k++) this.at[i * 3 + k] = this.points[n * 3 + k]!;
        this.of[i] = this.labels[n]!;
      });
    }
    const found: [number, number][] = [];
    const place = [x, y, z];
    const points = this.at, of = this.of;
    // Squared distance beyond which nothing is wanted. It shrinks as bones turn up.
    let worst = Infinity;
    const keep = (bone: number, d: number) => {
      let had = 0;
      while (had < found.length && found[had]![0] !== bone) had++;
      if (had < found.length && d >= found[had]![1]) return;
      let slot = had;
      while (slot && found[slot - 1]![1] > d) {
        found[slot] = found[slot - 1]!;
        slot--;
      }
      found[slot] = [bone, d];
      if (found.length > count) found.pop();
      const reach = (REACH * Math.max(Math.sqrt(found[0]![1]), FLOOR)) ** 2;
      worst = found.length < count ? reach : Math.min(reach, found[count - 1]![1]);
    };
    const visit = (node: Node) => {
      if (node.axis < 0) {
        for (let i = node.from * 3, end = node.to * 3; i < end; i += 3) {
          const u = points[i]! - x, v = points[i + 1]! - y, w = points[i + 2]! - z;
          const d = u * u + v * v + w * w;
          if (d < worst) keep(of[i / 3]!, d);
        }
        return;
      }
      const off = place[node.axis]! - node.split;
      visit(off < 0 ? node.low! : node.high!);
      if (off * off < worst) visit(off < 0 ? node.high! : node.low!);
    };
    visit(this.root);
    return found.filter(([, d]) => d <= worst).map(([bone, d]) => [bone, Math.sqrt(d)]);
  }
}

/** Neighbours of every point along the surface. */
function neighbours(count: number, index: ArrayLike<number>) {
  const sets: Set<number>[] = Array.from({ length: count }, () => new Set());
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = [index[t]!, index[t + 1]!, index[t + 2]!];
    sets[a]!.add(b).add(c);
    sets[b]!.add(a).add(c);
    sets[c]!.add(a).add(b);
  }
  return sets.map((s) => Int32Array.from(s));
}

export function weigh(positions: ArrayLike<number>, index: ArrayLike<number>, field: BoneField): Weights {
  const count = positions.length / 3;
  const pulls: [number, number][][] = [];
  const free: number[] = [];
  const found = new Set<number>();
  for (let v = 0; v < count; v++) {
    const near = field.nearest(positions[3 * v]!, positions[3 * v + 1]!, positions[3 * v + 2]!);
    const closest = Math.max(near[0]![1], FLOOR);
    const pull = near.map(([bone, d]) => [bone, (closest / Math.max(d, FLOOR)) ** SHARPNESS] as [number, number])
      .filter(([, w]) => w > FAINT);
    const total = pull.reduce((sum, [, w]) => sum + w, 0);
    pulls.push(pull.map(([bone, w]) => [bone, w / total]));
    for (const [bone] of pull) found.add(bone);
    if (near[0]![1] > TOUCH) free.push(v);
  }

  const bones = [...found];
  const column = new Map(bones.map((b, i) => [b, i]));
  const k = bones.length;
  const share = new Float32Array(count * k);
  for (let v = 0; v < count; v++) for (const [bone, w] of pulls[v]!) share[v * k + column.get(bone)!] = w;
  // Even the free points out with their neighbours.
  if (k > 1) {
    const next = neighbours(count, index);
    const sum = new Float32Array(k);
    for (let sweep = 0; sweep < SWEEPS; sweep++) {
      for (const v of free) {
        const around = next[v]!;
        if (!around.length) continue;
        sum.fill(0);
        for (const n of around) for (let b = 0; b < k; b++) sum[b]! += share[n * k + b]!;
        for (let b = 0; b < k; b++) share[v * k + b] = (share[v * k + b]! + sum[b]! / around.length) / 2;
      }
    }
  }

  const out: Weights = { bones: new Uint8Array(count * INFLUENCES), shares: new Uint8Array(count * INFLUENCES) };
  const order: number[] = [];
  for (let v = 0; v < count; v++) {
    order.length = 0;
    for (let b = 0; b < k; b++) if (share[v * k + b]! > 0.004) order.push(b);
    order.sort((a, b) => share[v * k + b]! - share[v * k + a]!);
    order.length = Math.min(order.length, INFLUENCES);
    const total = order.reduce((t, b) => t + share[v * k + b]!, 0) || 1;
    order.forEach((b, i) => {
      out.bones[v * INFLUENCES + i] = bones[b]!;
      out.shares[v * INFLUENCES + i] = Math.round((255 * share[v * k + b]!) / total);
    });
  }
  return out;
}

/** A rigid matrix as a dual quaternion: eight numbers, rotation then translation part. */
export function dualQuat(matrix: Matrix4, out: Float32Array, at: number): void {
  const q = new Quaternion().setFromRotationMatrix(matrix);
  const e = matrix.elements;
  const d = new Quaternion(e[12]! / 2, e[13]! / 2, e[14]! / 2, 0).multiply(q);
  out.set([q.x, q.y, q.z, q.w, d.x, d.y, d.z, d.w], at);
}

/**
 * Move one point by its blend of poses. `poses` holds eight numbers per bone.
 * The same sum is written in SKIN_GLSL for the graphics chip.
 */
export function skinPoint(point: Vector3, weights: Weights, v: number, poses: Float32Array): Vector3 {
  const b = [0, 0, 0, 0, 0, 0, 0, 0];
  let first = -1;
  for (let i = 0; i < INFLUENCES; i++) {
    let share = weights.shares[v * INFLUENCES + i]! / 255;
    if (!share) continue;
    const at = weights.bones[v * INFLUENCES + i]! * 8;
    if (first < 0) first = at;
    // q and -q are one rotation: add them the same way round.
    let dot = 0;
    for (let j = 0; j < 4; j++) dot += poses[at + j]! * poses[first + j]!;
    if (dot < 0) share = -share;
    for (let j = 0; j < 8; j++) b[j]! += share * poses[at + j]!;
  }
  if (first < 0) return point;
  const length = Math.hypot(b[0]!, b[1]!, b[2]!, b[3]!);
  for (let j = 0; j < 8; j++) b[j]! /= length;
  const [x, y, z, w, dx, dy, dz, dw] = b as [number, number, number, number, number, number, number, number];
  const r = new Vector3(x, y, z);
  const d = new Vector3(dx, dy, dz);
  const shift = d.clone().multiplyScalar(w).addScaledVector(r, -dw).add(new Vector3().crossVectors(r, d))
    .multiplyScalar(2);
  return point.applyQuaternion(new Quaternion(x, y, z, w)).add(shift);
}

/** The vertex shader half of skinPoint. `bonePoses` is two texels per bone. */
export const SKIN_GLSL = {
  head: `
uniform sampler2D bonePoses;
attribute vec4 skinBones;
attribute vec4 skinShares;
vec4 skinReal;
vec4 skinDual;
vec3 turnBy(vec4 q, vec3 v) {
  return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v);
}
`,
  blend: `
{
  skinReal = vec4(0.0);
  skinDual = vec4(0.0);
  vec4 first = vec4(0.0);
  for (int i = 0; i < ${INFLUENCES}; i++) {
    float share = skinShares[i];
    if (share == 0.0) continue;
    int bone = int(skinBones[i] + 0.5);
    vec4 real = texelFetch(bonePoses, ivec2(0, bone), 0);
    if (first == vec4(0.0)) first = real;
    if (dot(real, first) < 0.0) share = -share;
    skinReal += share * real;
    skinDual += share * texelFetch(bonePoses, ivec2(1, bone), 0);
  }
  if (first == vec4(0.0)) skinReal = vec4(0.0, 0.0, 0.0, 1.0);
  float size = length(skinReal);
  skinReal /= size;
  skinDual /= size;
}
`,
  normal: `objectNormal = turnBy(skinReal, objectNormal);`,
  position: `transformed = turnBy(skinReal, transformed)
  + 2.0 * (skinReal.w * skinDual.xyz - skinDual.w * skinReal.xyz + cross(skinReal.xyz, skinDual.xyz));`,
};
