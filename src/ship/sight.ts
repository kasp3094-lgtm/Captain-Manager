/**
 * Which places show from where the captain stands: the one they are in, and whatever can be seen
 * through open doors, arches, windows and stairwells, each with the part of the picture it takes
 * up. Also how far away every place is on foot, which decides what is loaded.
 */
import { WALL, type Gate, type Place, type ShipMap } from './map';

/** Part of the picture: left, bottom, right, top, each from -1 to 1. */
export type Frame = readonly [number, number, number, number];

/** Where the eye is: on the plan, and its height. */
export interface Eye {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

const ALL: Frame = [-1, -1, 1, 1];
/** Things nearer than this in front of the eye are cut off. */
const NEAR = 0.05;
/** How many doorways deep a view can go. */
const DEEP = 8;

/**
 * `matrix` turns a place in the 3D world (x, height, y) into one on the picture (column by
 * column, as three.js keeps them); `open` says how far a way is open, 0 to 1.
 */
export function inSight(
  map: ShipMap,
  from: Place,
  eye: Eye,
  matrix: ArrayLike<number>,
  open: (gate: Gate) => number,
): Map<string, Frame> {
  const seen = new Map<string, Frame>();
  const look = (place: Place, frame: Frame, depth: number, came: Gate | null) => {
    const before = seen.get(place.id);
    if (before && covers(before, frame)) return;
    seen.set(place.id, before ? around(before, frame) : frame);
    if (depth === 0) return;
    for (const gate of place.gates) {
      if (gate === came) continue;
      const beyond = map.places.get(gate.a === place.id ? gate.b : gate.a);
      if (!beyond) continue;
      const share = open(gate);
      if (share < 0.01) continue;
      const out = gate.a === place.id ? 1 : -1;
      const along = ((eye.x - gate.x) * gate.nx + (eye.y - gate.y) * gate.ny) * out;
      if (along > WALL + 0.02 && !within(gate, eye)) continue; // it can only be seen from behind
      const part = within(gate, eye) ? frame : overlap(frame, opening(gate, share, matrix));
      if (part) look(beyond, part, depth - 1, gate);
    }
  };
  look(from, ALL, DEEP, null);
  return seen;
}

/** The eye is in the doorway itself, where it fills the picture. */
function within(gate: Gate, { x, y, z }: Eye): boolean {
  const along = (x - gate.x) * gate.nx + (y - gate.y) * gate.ny;
  const across = (x - gate.x) * gate.ny - (y - gate.y) * gate.nx;
  return (
    Math.abs(along) < WALL + 0.12 &&
    Math.abs(across) < gate.width / 2 + 0.05 &&
    z > gate.z + gate.sill &&
    z < gate.z + gate.top
  );
}

/** The rectangle on the picture an opening takes up; null if it is all behind the eye. */
function opening(gate: Gate, share: number, m: ArrayLike<number>): Frame | null {
  // Two leaves part in the middle; one slides away from the other side.
  const half = gate.width / 2;
  const from = gate.slide > 0 ? -half : gate.slide < 0 ? half - 2 * half * share : -half * share;
  const to = from + 2 * half * share;
  const corners: [number, number, number][] = [];
  for (const [side, height] of [
    [from, gate.sill],
    [to, gate.sill],
    [to, gate.top],
    [from, gate.top],
  ] as const) {
    const x = gate.x - gate.ny * side;
    const y = gate.y + gate.nx * side;
    const z = gate.z + height;
    corners.push([
      m[0]! * x + m[4]! * z + m[8]! * y + m[12]!,
      m[1]! * x + m[5]! * z + m[9]! * y + m[13]!,
      m[3]! * x + m[7]! * z + m[11]! * y + m[15]!,
    ]);
  }
  let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];
  const add = ([x, y, w]: readonly [number, number, number]) => {
    x0 = Math.min(x0, x / w);
    x1 = Math.max(x1, x / w);
    y0 = Math.min(y0, y / w);
    y1 = Math.max(y1, y / w);
  };
  corners.forEach((a, i) => {
    const b = corners[(i + 1) % 4]!;
    if (a[2] >= NEAR) add(a);
    if (a[2] >= NEAR === b[2] >= NEAR) return;
    // The edge passes the eye: only the part in front counts.
    const t = (NEAR - a[2]) / (b[2] - a[2]);
    add([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, NEAR]);
  });
  return x1 > x0 ? [x0, y0, x1, y1] : null;
}

function overlap(a: Frame, b: Frame | null): Frame | null {
  if (!b) return null;
  const out: Frame = [
    Math.max(a[0], b[0]),
    Math.max(a[1], b[1]),
    Math.min(a[2], b[2]),
    Math.min(a[3], b[3]),
  ];
  return out[2] > out[0] && out[3] > out[1] ? out : null;
}

function covers(a: Frame, b: Frame): boolean {
  return a[0] <= b[0] && a[1] <= b[1] && a[2] >= b[2] && a[3] >= b[3];
}

function around(a: Frame, b: Frame): Frame {
  return [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
}

/** Every place, nearest first, with how far it is to its nearest way in (metres, on foot). */
export function byNearness(map: ShipMap, from: Place, { x, y, z }: Eye): [string, number][] {
  const reach = new Map<Gate, number>();
  const near = new Map<string, number>([[from.id, 0]]);
  const queue: Gate[] = [];
  const arrive = (gate: Gate, distance: number) => {
    if (distance >= (reach.get(gate) ?? Infinity)) return;
    if (!reach.has(gate)) queue.push(gate);
    reach.set(gate, distance);
  };
  for (const gate of from.gates) arrive(gate, Math.hypot(gate.x - x, gate.y - y, gate.z - z));
  while (queue.length > 0) {
    let next = 0;
    for (let i = 1; i < queue.length; i++)
      if (reach.get(queue[i]!)! < reach.get(queue[next]!)!) next = i;
    const [gate] = queue.splice(next, 1);
    const distance = reach.get(gate!)!;
    for (const id of [gate!.a, gate!.b]) {
      if (near.has(id)) continue;
      const place = map.places.get(id);
      if (!place) continue;
      near.set(id, distance);
      for (const other of place.gates) {
        if (other === gate) continue;
        arrive(
          other,
          distance + Math.hypot(other.x - gate!.x, other.y - gate!.y, other.z - gate!.z),
        );
      }
    }
  }
  return [...near].sort((a, b) => a[1] - b[1]);
}

/** True when no wall or piece of furniture of a place stands between two points in it. */
export function clearBetween(place: Place, from: Eye, to: Eye): boolean {
  return place.solids.every((box) => !crosses(box, from, to));
}

function crosses([x0, y0, z0, x1, y1, z1]: Place['box'], a: Eye, b: Eye): boolean {
  let near = 0;
  let far = 1;
  const slab = (from: number, to: number, low: number, high: number): boolean => {
    const way = to - from;
    if (Math.abs(way) < 1e-6) return from > low && from < high;
    const t0 = (low - from) / way;
    const t1 = (high - from) / way;
    near = Math.max(near, Math.min(t0, t1));
    far = Math.min(far, Math.max(t0, t1));
    return near < far;
  };
  return slab(a.x, b.x, x0, x1) && slab(a.y, b.y, y0, y1) && slab(a.z, b.z, z0, z1);
}
