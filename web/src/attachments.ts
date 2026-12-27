/** Where a muscle meets bone: patches computed by us, one small file per muscle, loaded when asked. */
import { dataUrl, type Atlas, type Side, type Vec3 } from "./data";

export interface Patch {
  side: Side;
  role: "origin" | "insertion";
  bone: string;
  /** The mesh of the one bone shape it lies on. */
  bone_fma: string;
  /** Which of the record's origins or insertions it shows. */
  entries: number[];
  confidence: "high" | "medium" | "low";
  /** On a low confidence patch: why, in a few words. */
  doubts?: string[];
  point: Vec3;
  vertices: Vec3[];
  triangles: [number, number, number][];
}
export interface NoPatch {
  side: Side;
  role: "origin" | "insertion";
  entry: number;
  reason: string;
}
export interface Marks {
  patches: Patch[];
  none: NoPatch[];
  /** The patches are those of the muscle's parts; its own record has none. */
  fromParts?: boolean;
}

const cache = new Map<string, Promise<Marks>>();

function fetchOne(id: string): Promise<Marks> {
  let found = cache.get(id);
  if (!found) {
    found = fetch(`${dataUrl()}attachments/${id}.json`).then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json() as Promise<Marks>;
    });
    // A failed load is tried again next time.
    found.catch(() => cache.delete(id));
    cache.set(id, found);
  }
  return found;
}

/** A muscle's marks: its own, or else those of its parts. Null when the data has none. */
export async function loadMarks(atlas: Atlas, id: string): Promise<Marks | null> {
  const has = new Set(atlas.attachments?.muscles);
  if (has.has(id)) {
    const own = await fetchOne(id);
    if (own.patches.length) return own;
  }
  const parts: string[] = [];
  const below = (parent: string) => {
    for (const m of atlas.muscles) {
      if (m.parent?.value !== parent) continue;
      if (has.has(m.id)) parts.push(m.id);
      else below(m.id);
    }
  };
  below(id);
  if (parts.length) {
    const all = await Promise.all(parts.map(fetchOne));
    const patches = all.flatMap((m) => m.patches);
    if (patches.length) return { patches, none: [], fromParts: true };
  }
  return has.has(id) ? fetchOne(id) : null;
}
