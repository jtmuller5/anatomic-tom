/**
 * Where every bone is while a movement plays. No DOM and no drawing, so the
 * viewer, the direction test and the joint surface check all run this code.
 *
 * A movement is a list of steps, proximal first. Each step turns or slides a
 * chain of shapes, with its pivot and axis written in the rest pose. A shape's
 * matrix is the product, in order, of the steps whose chain holds it.
 */
import { Matrix4, Vector3 } from "three";

export type Vec = [number, number, number];
export type BodySide = "left" | "right" | "mid";
/** The side the person chose: one side of a limb, or both at once. */
export type PlayedSide = "left" | "right" | "both";

export interface Value<T> {
  value: T;
  source: string;
}

export interface Step {
  chain: string;
  /** Degrees about axis through pivot, at the end of the movement. */
  turn?: Value<number>;
  /** Millimetres along axis, at the end of the movement. */
  slide?: Value<number>;
  pivot?: Value<Partial<Record<BodySide, Vec>>>;
  axis: Value<Partial<Record<BodySide, Vec>>>;
  /** [progress, share of the amount] points, for a step that does not move evenly. */
  curve?: Value<[number, number][]>;
  /**
   * Set on a step that turns a limb already held in the start pose: the axis is
   * fixed to the body, and the pivot travels with this bone.
   */
  after_start?: string;
}

export interface Movement {
  joint: string;
  movement: string;
  /** The range the source gives, which can differ from what the steps play. */
  range: { value: number; unit: string; source: string } | null;
  /**
   * "bone": pivot and axis are picked by the bone's side, and only the chosen
   * side moves. "muscle": they are picked by the muscle's side and every listed
   * bone moves (spine, head, jaw).
   */
  /** How far the steps take it here. */
  plays: { value: number; unit: "deg" | "mm"; source: string };
  sides: "bone" | "muscle";
  note?: string;
  reverse_of?: string;
  start?: { joint: string; movement: string; amount: Value<number> };
  steps: Step[];
}

export interface RigData {
  /** Shape keys: a bone id, or "bone:mesh name" for one of several shapes with that id. */
  chains: Record<string, Value<string[]>>;
  movements: Movement[];
  /** Movements with nothing to show on the skeleton, and why. */
  unplayed: { joint: string; movement: string; reason: string; range?: NonNullable<Movement["range"]> }[];
}

export interface Shape {
  bone: string;
  /** Mesh file name without folder or ending. */
  mesh: string;
  side: BodySide;
}

export const movementKey = (m: { joint: string; movement: string }) => `${m.joint} ${m.movement}`;

export class Poser {
  private byKey: Map<string, Movement>;
  private chains: Map<string, Set<string>>;

  constructor(readonly rig: RigData) {
    this.byKey = new Map(rig.movements.map((m) => [movementKey(m), m]));
    // "@name" in a chain takes in that whole chain.
    const members = (name: string): string[] => rig.chains[name]!.value
      .flatMap((m) => (m.startsWith("@") ? members(m.slice(1)) : [m]));
    this.chains = new Map(Object.keys(rig.chains).map((name) => [name, new Set(members(name))]));
  }

  find(joint: string, movement: string): Movement | undefined {
    return this.byKey.get(movementKey({ joint, movement }));
  }

  /** The movement whose steps are played, and where along them `progress` falls. */
  resolve(move: Movement, progress: number): { move: Movement; at: number } {
    if (!move.reverse_of) return { move, at: progress };
    const other = this.find(move.joint, move.reverse_of);
    if (!other || other.reverse_of) throw new Error(`cannot reverse ${movementKey(move)}`);
    return { move: other, at: 1 - progress };
  }

  private holds(chain: string, shape: Shape): boolean {
    const members = this.chains.get(chain)!;
    return members.has(shape.bone) || members.has(`${shape.bone}:${shape.mesh}`);
  }

  /** The matrix for one shape at `progress` (0 to 1) through a movement. */
  matrix(move: Movement, progress: number, side: PlayedSide, shape: Shape, out = new Matrix4()): Matrix4 {
    const played = this.resolve(move, progress);
    out.identity();
    // The key that picks pivot and axis, or null when this shape stays put.
    const pick = (m: Movement, bone: BodySide): BodySide | null => {
      if (m.sides === "muscle") return side === "right" ? "right" : "left";
      return side === "both" || bone === side || bone === "mid" ? bone : null;
    };
    const start = played.move.start;
    if (start) {
      const held = this.find(start.joint, start.movement);
      if (!held || held.start || held.reverse_of) throw new Error(`bad start pose in ${movementKey(move)}`);
      this.apply(held, start.amount.value, pick(held, shape.side), shape, out);
    }
    const own = pick(played.move, shape.side);
    if (own === null) return out;
    for (const step of played.move.steps) {
      if (!this.holds(step.chain, shape)) continue;
      if (step.after_start) {
        const carried = this.matrix(this.find(start!.joint, start!.movement)!, start!.amount.value, side,
          { bone: step.after_start, mesh: "", side: own });
        const pivot = new Vector3(...step.pivot!.value[own]!).applyMatrix4(carried);
        out.premultiply(stepMatrix(step, own, played.at, pivot));
      } else {
        out.multiply(stepMatrix(step, own, played.at));
      }
    }
    return out;
  }

  private apply(move: Movement, at: number, key: BodySide | null, shape: Shape, out: Matrix4): void {
    if (key === null) return;
    for (const step of move.steps) {
      if (this.holds(step.chain, shape)) out.multiply(stepMatrix(step, key, at));
    }
  }
}

/** Share of a step's amount reached at this progress. */
export function share(step: Step, progress: number): number {
  const points = step.curve?.value;
  if (!points) return progress;
  if (progress <= points[0]![0]) return points[0]![1];
  for (let i = 1; i < points.length; i++) {
    const [x1, y1] = points[i]!;
    const [x0, y0] = points[i - 1]!;
    if (progress <= x1) return y0 + ((y1 - y0) * (progress - x0)) / (x1 - x0);
  }
  return points[points.length - 1]![1];
}

function stepMatrix(step: Step, key: BodySide, progress: number, at?: Vector3): Matrix4 {
  const axis = step.axis.value[key];
  if (!axis) return new Matrix4();
  const direction = new Vector3(...axis).normalize();
  if (step.slide) {
    return new Matrix4().makeTranslation(direction.multiplyScalar((step.slide.value / 1000) * share(step, progress)));
  }
  const pivot = at ?? new Vector3(...step.pivot!.value[key]!);
  const angle = (step.turn!.value * share(step, progress) * Math.PI) / 180;
  return new Matrix4()
    .makeTranslation(pivot)
    .multiply(new Matrix4().makeRotationAxis(direction, angle))
    .multiply(new Matrix4().makeTranslation(-pivot.x, -pivot.y, -pivot.z));
}
