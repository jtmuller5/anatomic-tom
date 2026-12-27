/**
 * Every movement goes the way its name says, on the left and on the right.
 * Positions come from the viewer's own pose code, on the real skeleton.
 * Expectations are written from the body (up, front, away from the middle),
 * never from the axes in rig.json.
 */
import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";

type Point = [number, number, number];
type Side = "left" | "right";
/** A bone, or a bone and a rest offset from its middle (x counted away from the body). */
type Probe = string | [string, Point];
interface Look {
  /** +1 on the left, -1 on the right. */
  sign: number;
  rest: Point;
  moved: Point;
  /** The middle of the wrist on this side, at rest. */
  wrist: Point;
}
/** The third entry is how far through the movement to look (the end, if not given). */
type Expect = [Probe, (l: Look) => number, number?];

const up = (l: Look) => l.moved[1] - l.rest[1];
const down = (l: Look) => l.rest[1] - l.moved[1];
const forward = (l: Look) => l.moved[2] - l.rest[2];
const back = (l: Look) => l.rest[2] - l.moved[2];
const outward = (l: Look) => l.sign * (l.moved[0] - l.rest[0]);
const inward = (l: Look) => -outward(l);

const toWrist = (l: Look) => {
  const away = (p: Point) => Math.hypot(...p.map((v, i) => v - l.wrist[i]!));
  return away(l.rest) - away(l.moved);
};

const hand = "capitate";
const fingertip = "hand_distal_phalanx_3";
const thumbtip = "hand_distal_phalanx_1";
const foot = "calcaneus";
const toes = "foot_distal_phalanx_1";
const ahead: Point = [0, 0, 0.2];

/** Each movement that plays: the points to watch, and how each must have gone (metres, positive). */
const EXPECT: Record<string, Expect[]> = {
  "glenohumeral flexion": [[hand, forward], [hand, up]],
  "glenohumeral extension": [[hand, back]],
  "glenohumeral abduction": [[hand, outward], [hand, up]],
  "glenohumeral adduction": [[hand, inward], [hand, down]],
  // Turning the arm in carries whatever is in front of it toward the middle.
  "glenohumeral medial_rotation": [[["ulna", ahead], inward]],
  "glenohumeral lateral_rotation": [[["ulna", ahead], outward]],
  // From straight ahead, the raised arm opens out and back.
  "glenohumeral horizontal_abduction": [[hand, back], [hand, outward]],
  "scapulothoracic elevation": [["humerus", up]],
  "scapulothoracic protraction": [["humerus", forward]],
  "scapulothoracic retraction": [["humerus", back]],
  "scapulothoracic upward_rotation": [[["scapula", [0, -0.08, 0]], outward]],
  "scapulothoracic downward_rotation": [[["scapula", [0, -0.08, 0]], inward]],
  "elbow flexion": [[hand, up], [hand, forward]],
  "elbow extension": [[hand, down], [hand, back]],
  // The thumb starts on the outer side of the hand and ends on the inner side.
  "radioulnar pronation": [["metacarpal_1", inward]],
  "radioulnar supination": [["metacarpal_1", outward]],
  "wrist flexion": [[fingertip, forward]],
  "wrist extension": [[fingertip, back]],
  "wrist radial_deviation": [[fingertip, outward]],
  "wrist ulnar_deviation": [[fingertip, inward]],
  "metacarpophalangeal flexion": [[fingertip, forward], [thumbtip, inward]],
  "metacarpophalangeal extension": [[fingertip, back], [thumbtip, outward]],
  // The tip goes forward at first, and ends nearer the wrist than it began.
  "interphalangeal_hand flexion": [[fingertip, forward, 0.3], [fingertip, toWrist]],
  "interphalangeal_hand extension": [[fingertip, back]],
  "thumb_carpometacarpal flexion": [[thumbtip, inward]],
  "thumb_carpometacarpal extension": [[thumbtip, outward]],
  "thumb_carpometacarpal abduction": [[thumbtip, forward]],
  "thumb_carpometacarpal adduction": [[thumbtip, back]],
  "hip flexion": [[foot, forward], [foot, up]],
  "hip extension": [[foot, back]],
  "hip abduction": [[foot, outward]],
  "hip adduction": [[foot, inward]],
  "hip medial_rotation": [[["tibia", ahead], inward]],
  "hip lateral_rotation": [[["tibia", ahead], outward]],
  "knee flexion": [[foot, back], [foot, up]],
  "knee extension": [[foot, forward], [foot, down]],
  // Played bent: the front of the shin then faces down and a little forward.
  "knee medial_rotation": [[["tibia", ahead], inward]],
  "knee lateral_rotation": [[["tibia", ahead], outward]],
  "ankle dorsiflexion": [[toes, up]],
  "ankle plantarflexion": [[toes, down]],
  // The sole turns toward the middle: a point under the heel goes inward.
  "subtalar inversion": [[["calcaneus", [0, -0.1, 0]], inward]],
  "subtalar eversion": [[["calcaneus", [0, -0.1, 0]], outward]],
  "metatarsophalangeal extension": [[toes, up]],
};

/** Spine, head and jaw: one side's muscle, watched at the midline. "outward" is toward its side. */
const chin: Probe = ["mandible", [0, 0, 0.05]];
// A nod carries the chin back, so bending is watched at the top of the head.
const crown: Probe = ["frontal", [0, 0.1, 0]];
const spine = (): Record<string, Expect[]> => Object.fromEntries(
  ["cervical_spine", "lumbar_spine", "thoracic_spine", "atlanto_occipital"].flatMap((joint) => [
    [`${joint} flexion`, [[crown, forward]]],
    [`${joint} extension`, [[crown, back]]],
    [`${joint} lateral_flexion`, [[crown, outward]]],
    [`${joint} ipsilateral_rotation`, [[chin, outward]]],
    [`${joint} contralateral_rotation`, [[chin, inward]]],
  ] as [string, Expect[]][]));

const MIDLINE: Record<string, Expect[]> = {
  ...spine(),
  "temporomandibular depression": [[chin, down]],
  "temporomandibular elevation": [[chin, up]],
  "temporomandibular protrusion": [[chin, forward]],
  "temporomandibular retrusion": [[chin, back]],
  // A pterygoid pushes the jaw to the other side.
  "temporomandibular lateral_excursion": [[chin, inward]],
  "mouth opening": [[chin, down]],
  "mouth closing": [[chin, up]],
};

interface Entry {
  joint: string;
  movement: string;
  sides: "bone" | "muscle";
  reverse_of?: string;
}
const rig = JSON.parse(readFileSync("data/atlas/rig.json", "utf8")) as { movements: Entry[] };

const call = <T>(page: Page, name: string, args: unknown[]) => page.evaluate(
  ([n, a]) => (window as unknown as { atlasDebug: Record<string, (...x: unknown[]) => unknown> })
    .atlasDebug[n as string]!(...(a as unknown[])), [name, args] as const) as Promise<T>;

test("every movement that plays has a direction to check", () => {
  const listed = [...Object.keys(EXPECT), ...Object.keys(MIDLINE)];
  const missing = rig.movements.map((m) => `${m.joint} ${m.movement}`).filter((k) => !listed.includes(k));
  expect(missing).toEqual([]);
});

test("bones move the way the movement's name says, left and right", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "the maths does not depend on the screen");
  await page.goto("/");
  await page.waitForFunction(
    () => (window as { atlasDebug?: { ready(): boolean } }).atlasDebug?.ready(), null, { timeout: 90_000 });
  const wrong: string[] = [];
  for (const move of rig.movements) {
    const key = `${move.joint} ${move.movement}`;
    const limb = move.sides === "bone";
    for (const side of ["left", "right"] as Side[]) {
      const sign = side === "left" ? 1 : -1;
      for (const [probe, way, until = 1] of (limb ? EXPECT : MIDLINE)[key]!) {
        const [bone, offset] = typeof probe === "string" ? [probe, undefined] : probe;
        const boneSide = limb ? side : "mid";
        await call(page, "pose", [move.joint, "no such movement", 0, side]);
        const middle = await call<Point | null>(page, "where", [bone, boneSide]);
        expect(middle, `${bone} ${boneSide}`).not.toBeNull();
        const point = offset
          ? [middle![0] + (limb ? sign : 1) * offset[0], middle![1] + offset[1], middle![2] + offset[2]] : middle;
        // Amount runs along the steps, so a movement played backwards starts at 1 here too.
        await call(page, "pose", [move.joint, move.movement, 0, side]);
        const rest = await call<Point>(page, "where", [bone, boneSide, point]);
        await call(page, "pose", [move.joint, move.movement, until, side]);
        const moved = await call<Point>(page, "where", [bone, boneSide, point]);
        await call(page, "pose", [move.joint, "no such movement", 0, side]);
        const wrist = await call<Point>(page, "where", [hand, side]);
        const gone = way({ sign, rest, moved, wrist });
        if (!(gone > 0.002)) wrong.push(`${side} ${key}: ${bone} ${way.name || ""} ${(gone * 1000).toFixed(1)} mm`);
      }
    }
  }
  expect(wrong).toEqual([]);
});
