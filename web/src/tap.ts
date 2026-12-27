/**
 * Which shape a tap means. Shared by the viewer and tools/tap_census.mjs.
 *
 * A few muscles end in a flat tendon sheet that lies over another muscle. The
 * shapes give the sheet and the muscle one colour, so a tap "on" the muscle
 * underneath hits the sheet first. vocab/tap-through.json lists those pairs.
 */
export interface Hit<T> {
  shape: T;
  distance: number;
}

/** How far behind the sheet the muscle it covers may lie, in metres. */
const SHEET_DEPTH = 0.04;

/** hits run from the nearest; through maps a covering shape to the shapes a tap reaches through it. */
export function choose<T>(hits: Hit<T>[], through: (cover: T, under: T) => boolean): T | null {
  const top = hits[0];
  if (!top) return null;
  const under = hits.find((h) => h.distance - top.distance <= SHEET_DEPTH && through(top.shape, h.shape));
  return (under ?? top).shape;
}
