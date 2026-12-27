/** Shapes of web/public/data/atlas.json, written by `python -m atlas build`. */

import type { RigData } from "./pose";

export interface Sourced<T> {
  value: T;
  source: string;
}
export type Side = "left" | "right" | "mid";
export type Sides<T> = Partial<Record<Side, T>>;
export type Vec3 = [number, number, number];

export interface Attachment {
  bone: Sourced<string>;
  landmark: Sourced<string | null>;
  text: Sourced<string>;
  coordinates?: Sourced<Sides<Vec3>>;
}
export interface Action {
  joint: Sourced<string>;
  movement: Sourced<string>;
  role: Sourced<string>;
  /** When the action depends on a side or on which end is held still. */
  text?: Sourced<string>;
}
export interface Muscle {
  id: string;
  name: Sourced<string>;
  latin_name: Sourced<string | null>;
  region: Sourced<string>;
  paired: Sourced<boolean>;
  parent?: Sourced<string>;
  origins: Attachment[];
  insertions: Attachment[];
  actions: Action[];
  nerve?: Sourced<string>;
  mesh?: Sourced<Sides<string>>;
  /** Ids of the shapes that are this muscle. Added by the build. */
  shapes: string[];
  /** Set when a shape is more than this muscle, e.g. "the whole multifidus". */
  covers_more?: string;
  training_areas: Sourced<string[]>;
}
export interface Source {
  title: string;
  licence: string;
  licence_url?: string;
  attribution?: string;
  url?: string;
  note?: string;
}
/** One muscle mesh. The fixtures' shapes have no source name, id or release of their own. */
export interface Shape {
  file: string;
  name: string;
  side: Side;
  mesh: string;
  /** Muscle records that are this shape; empty when nobody has written it yet. */
  records: string[];
  fma?: string;
  side_from?: "name" | "geometry";
  release?: string;
  /** Which way to turn the body to see it best, in degrees. None: from the front. */
  turn?: number;
}
export interface Pack {
  file: string;
  /** mesh path -> [offset, length] */
  entries: Record<string, [number, number]>;
}
export interface Bone {
  bone: string;
  name?: Sourced<string>;
  mesh: Sourced<Sides<string>>;
}
export interface Atlas {
  fixtures: boolean;
  /** Muscles and parts in the canonical list, written or not. */
  listed: number;
  muscles: Muscle[];
  shapes: Shape[];
  packs: { bones: Pack; muscles: Pack };
  sources: Record<string, Source>;
  skeleton: Bone[];
  rig: RigData;
  /** Which muscles have computed attachment patches, and where those come from. */
  attachments?: { source: string; note: string; muscles: string[] };
  regions: string[];
  /** Everyday and gym names, each with its muscles, the main ones first. */
  aliases: Alias[];
  /** Pairs of records: a tap on the first goes through to the second where it lies beneath. */
  through: [string, string][];
  /** Each joint as a phrase after a movement: "of the shoulder blade (scapulothoracic)". */
  joints: Record<string, string>;
}

export interface Alias {
  names: string[];
  muscles: string[];
  note?: string;
}

/** Which built data set to show: the real atlas, or ?data=fixtures. */
export function dataUrl(): string {
  const asked = new URLSearchParams(location.search).get("data");
  return `data/${asked === "fixtures" ? "fixtures" : "atlas"}/`;
}

export async function loadAtlas(): Promise<Atlas> {
  const response = await fetch(`${dataUrl()}atlas.json`);
  if (!response.ok) throw new Error(`atlas.json: HTTP ${response.status}`);
  return (await response.json()) as Atlas;
}

/** "lateral_rotation" -> "Lateral rotation" */
export function label(id: string): string {
  const words = id.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** Lower case without accents, so "levator" finds "Levātor". */
export function fold(text: string): string {
  return text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
}

export function matches(muscle: Muscle, query: string): boolean {
  const names = fold(`${muscle.name.value} ${muscle.latin_name.value ?? ""}`);
  return fold(query).split(/\s+/).every((word) => names.includes(word));
}

const plain = (text: string) => fold(text).replace(/[\s_-]+/g, " ").trim();

/**
 * What a search finds. An everyday name gives its muscles first, in the order
 * listed, then any others whose formal name holds the words.
 */
export function search(atlas: Atlas, query: string): { muscles: Muscle[]; note?: string } {
  const typed = plain(query);
  const alias = atlas.aliases.find((a) => a.names.includes(typed));
  const named = (alias?.muscles ?? []).map((id) => atlas.muscles.find((m) => m.id === id)!);
  const rest = atlas.muscles.filter((m) => !named.includes(m) && matches(m, query));
  return { muscles: [...named, ...rest], note: alias?.note };
}

/** The muscle and every head or part below it. */
export function family(muscles: Muscle[], id: string): Set<string> {
  const ids = new Set([id]);
  let size = 0;
  while (ids.size !== size) {
    size = ids.size;
    for (const m of muscles) if (m.parent && ids.has(m.parent.value)) ids.add(m.id);
  }
  return ids;
}

/** The shapes to light for a muscle: its own and its parts'. With none of those, its parent's. */
export function shapesOf(muscles: Muscle[], id: string): { files: Set<string>; fromParent?: Muscle } {
  const kin = family(muscles, id);
  const files = new Set(muscles.filter((m) => kin.has(m.id)).flatMap((m) => m.shapes));
  let muscle = muscles.find((m) => m.id === id);
  while (!files.size && muscle?.parent) {
    muscle = muscles.find((m) => m.id === muscle!.parent!.value);
    if (muscle?.shapes.length) return { files: new Set(muscle.shapes), fromParent: muscle };
  }
  return { files };
}
