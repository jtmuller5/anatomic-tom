/**
 * Makes the muscle batches follow the bones: gives each muscle its bone weights
 * the first time a movement needs them, hands the pose to the shader, and finds
 * the muscle under a tap while posed. The sums are in skin.ts.
 */
import * as THREE from "three";
import { BoneField, dualQuat, INFLUENCES, SKIN_GLSL, skinPoint, weigh, type Weights } from "./skin";

/** What Follow needs to know about one shape in a batch. */
export interface Followed {
  geometry: number;
  instance: number;
  box: THREE.Box3;
}

const BONES = 256;
const NEAR = 0.01;
/** Milliseconds of weighing between two frames. */
const SLICE = 12;
/** The same while Play is held, still short enough to answer a tap. */
const WAITED_SLICE = 120;

/** A geometry's attributes before it joins a batch: all must have the same ones. */
export function addSkinAttributes(geometry: THREE.BufferGeometry): void {
  const count = geometry.attributes.position!.count;
  geometry.setAttribute("skinBones", new THREE.BufferAttribute(new Uint8Array(count * INFLUENCES), INFLUENCES));
  geometry.setAttribute("skinShares",
    new THREE.BufferAttribute(new Uint8Array(count * INFLUENCES), INFLUENCES, true));
}

/** One geometry out of a batch, with its indices counted from its own first point. */
function slice(batch: THREE.BatchedMesh, geometry: number) {
  const range = batch.getGeometryRangeAt(geometry)!;
  const positions = batch.geometry.attributes.position!.array as Float32Array;
  const index = batch.geometry.index!.array;
  return {
    start: range.vertexStart,
    positions: positions.subarray(range.vertexStart * 3, (range.vertexStart + range.vertexCount) * 3),
    index: Uint32Array.from({ length: range.indexCount }, (_, i) => index[range.indexStart + i]! - range.vertexStart),
  };
}

export class Follow {
  private poses = new Float32Array(BONES * 8);
  private texture = new THREE.DataTexture(this.poses, 2, BONES, THREE.RGBAFormat, THREE.FloatType);
  private field: BoneField | null = null;
  private weights = new Map<Followed, Weights>();
  private posed = false;
  private urgent: Followed[] = [];
  /** Bones off rest in the pose held now, and the bones each set of weights follows. */
  private shifted = new Set<number>();
  private holds = new WeakMap<Weights, Set<number>>();
  /** Time spent working out weights, for the measurements. */
  milliseconds = 0;

  constructor(private muscles: THREE.BatchedMesh[], private parts: Followed[],
    private boneBatch: THREE.BatchedMesh, private bones: Followed[]) {
    this.rest();
    for (const batch of muscles) {
      const material = batch.material as THREE.Material;
      material.onBeforeCompile = (shader) => {
        shader.uniforms.bonePoses = { value: this.texture };
        shader.vertexShader = SKIN_GLSL.head + shader.vertexShader
          .replace("#include <beginnormal_vertex>",
            `#include <beginnormal_vertex>\n${SKIN_GLSL.blend}\n${SKIN_GLSL.normal}`)
          .replace("#include <begin_vertex>", `#include <begin_vertex>\n${SKIN_GLSL.position}`);
      };
      material.needsUpdate = true;
    }
  }

  private rest(): void {
    this.poses.fill(0);
    for (let bone = 0; bone < BONES; bone++) this.poses[bone * 8 + 3] = 1;
    this.texture.needsUpdate = true;
  }

  /**
   * Take up a pose. matrices holds each bone's, in the order of `bones`; `ends`
   * holds them at the far end of the movement, to see which muscles it can move.
   * Muscles not weighed yet go to the front of the queue and join as they are.
   */
  pose(matrices: THREE.Matrix4[] | null, ends: () => THREE.Matrix4[]): void {
    this.posed = matrices !== null;
    // Posed muscles leave their resting bounds, which culling would go by.
    for (const batch of this.muscles) batch.perObjectFrustumCulled = !matrices;
    if (!matrices) {
      this.urgent = [];
      return this.rest();
    }
    this.urgent = this.ready ? [] : this.wanted(ends());
    const still = new THREE.Matrix4();
    this.shifted = new Set(matrices.flatMap((m, bone) => (m.equals(still) ? [] : [bone])));
    matrices.forEach((m, bone) => dualQuat(m, this.poses, bone * 8));
    this.texture.needsUpdate = true;
  }

  /** Muscles without weights that lie near a bone this movement moves. */
  private wanted(ends: THREE.Matrix4[]): Followed[] {
    const still = new THREE.Matrix4();
    const moving = this.bones.filter((_, i) => !ends[i]!.equals(still))
      .map((b) => b.box.clone().expandByScalar(NEAR));
    return this.parts.filter((p) => !this.weights.has(p) && moving.some((b) => b.intersectsBox(p.box)));
  }

  /**
   * Work out every muscle's weights, a few at a time between frames, the ones a
   * movement is waiting for first. `changed` is called when one of those is done.
   */
  async warmUp(changed: () => void): Promise<void> {
    while (!this.ready) {
      await new Promise((done) => setTimeout(done));
      const from = performance.now();
      // While a movement waits, the body stands still: longer turns and no redrawing get it moving sooner.
      const waited = this.waiting() > 0;
      do {
        const next = this.urgent.pop() ?? this.parts.find((p) => !this.weights.has(p));
        if (!next) break;
        if (this.weights.has(next)) continue;
        this.weighParts([next]);
        if (this.posed && !waited) changed();
      } while (performance.now() - from < (waited ? WAITED_SLICE : SLICE));
      if (waited && !this.waiting()) changed();
    }
  }

  /** Weigh now what the movement needs, for pictures and tests that can't wait. */
  finish(ends: THREE.Matrix4[]): void {
    this.weighParts(this.wanted(ends));
  }

  get ready(): boolean {
    return this.weights.size === this.parts.length;
  }

  private weighParts(wanted: Followed[]): void {
    if (!wanted.length) return;
    const from = performance.now();
    this.field ??= this.boneField();
    for (const part of wanted) {
      const shape = slice(this.muscles[0]!, part.geometry);
      const weights = weigh(shape.positions, shape.index, this.field);
      this.weights.set(part, weights);
      for (const batch of this.muscles) {
        const { vertexStart } = batch.getGeometryRangeAt(part.geometry)!;
        for (const [name, values] of [["skinBones", weights.bones], ["skinShares", weights.shares]] as const) {
          const attribute = batch.geometry.attributes[name] as THREE.BufferAttribute;
          (attribute.array as Uint8Array).set(values, vertexStart * INFLUENCES);
          attribute.addUpdateRange(vertexStart * INFLUENCES, values.length);
          attribute.needsUpdate = true;
        }
      }
    }
    this.milliseconds += performance.now() - from;
  }

  private boneField(): BoneField {
    const field = new BoneField();
    this.bones.forEach((bone, i) => {
      const shape = slice(this.boneBatch, bone.geometry);
      field.add(i, shape.positions, shape.index);
    });
    return field;
  }

  /** How many muscles of the movement held now don't know their bones yet. */
  waiting(): number {
    return this.urgent.filter((part) => !this.weights.has(part)).length;
  }

  /** Whether a posed muscle is drawn away from where the batch thinks it is. */
  moved(part: Followed): boolean {
    if (!this.posed) return false;
    const weights = this.weights.get(part);
    if (!weights) return false;
    let held = this.holds.get(weights);
    if (!held) this.holds.set(weights, (held = new Set(weights.bones.filter((_, i) => weights.shares[i]))));
    for (const bone of held) if (this.shifted.has(bone)) return true;
    return false;
  }

  /** How far along the ray a posed muscle is, or null. */
  hit(part: Followed, ray: THREE.Ray): number | null {
    const shape = slice(this.muscles[0]!, part.geometry);
    const weights = this.weights.get(part)!;
    const points: THREE.Vector3[] = [];
    for (let v = 0; v < shape.positions.length / 3; v++) {
      points.push(skinPoint(new THREE.Vector3().fromArray(shape.positions, v * 3), weights, v, this.poses));
    }
    let nearest: number | null = null;
    const at = new THREE.Vector3();
    for (let t = 0; t < shape.index.length; t += 3) {
      const found = ray.intersectTriangle(points[shape.index[t]!]!, points[shape.index[t + 1]!]!,
        points[shape.index[t + 2]!]!, true, at);
      if (found) nearest = Math.min(nearest ?? Infinity, ray.origin.distanceTo(found));
    }
    return nearest;
  }
}
