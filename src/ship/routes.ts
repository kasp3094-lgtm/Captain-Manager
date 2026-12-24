/**
 * How to walk from anywhere aboard to anywhere else: which doorways and stairs to take, then the
 * way through each room on its grid. People in the passages keep to the right. The crew leave the
 * lift to the captain, the stores and the stretchers.
 */
import { Grid, type Spot3 } from './grid';
import { WALL, type Gate, type Place, type ShipMap } from './map';

/** A walk: its points, and which of them are the doorways it goes through. */
export interface Route {
  readonly points: readonly Spot3[];
  /** Index of the point just before a doorway → the doorway. */
  readonly gates: ReadonlyMap<number, Gate>;
  readonly length: number;
}

/** Where the walk starts or ends. */
export interface End {
  readonly place: Place;
  readonly at: Spot3;
}

/** How far into a room the walk through its doorway starts. */
const INSIDE = 0.42;
/** How far right of the middle people walk in a passage. */
const LANE = 0.62;

export class Routes {
  private readonly grids = new Map<string, Grid>();
  /** Walks between two doorways of the same place, which never change. */
  private readonly between = new Map<string, readonly Spot3[] | null>();
  private readonly ways: readonly Gate[];

  constructor(readonly map: ShipMap) {
    this.ways = map.gates.filter((gate) => gate.kind === 'door' || gate.kind === 'arch');
  }

  grid(place: Place): Grid {
    let grid = this.grids.get(place.id);
    if (!grid) this.grids.set(place.id, (grid = new Grid(place)));
    return grid;
  }

  /** Where someone stands who is about to go through a doorway from one of its places. */
  inside(gate: Gate, place: Place): Spot3 {
    const s = gate.a === place.id ? -1 : 1;
    const deep = (WALL + INSIDE) * s;
    const at: Spot3 = [gate.x + gate.nx * deep, gate.y + gate.ny * deep, gate.z];
    if (this.grid(place).node(...at) >= 0) return at;
    return this.grid(place).nearest(...at, 1.2) ?? at;
  }

  /**
   * The shortest walk between two points. `lane` (-1 to 1) is how far this person strays from
   * the usual line in a passage. Null if there is no way.
   */
  find(from: End, to: End, lane = 0): Route | null {
    const gates = this.through(from, to);
    if (!gates) return null;
    const points: Spot3[] = [from.at];
    const crossings = new Map<number, Gate>();
    let place = from.place;
    let at = from.at;
    let before: Gate | null = null;
    const walk = (end: Spot3, after: Gate | null): boolean => {
      const part = this.inPlace(place, at, end, before, after, lane);
      if (!part) return false;
      points.push(...part.slice(1));
      return true;
    };
    for (const gate of gates) {
      if (!walk(this.inside(gate, place), gate)) return null;
      crossings.set(points.length - 1, gate);
      place = this.map.place(gate.a === place.id ? gate.b : gate.a);
      at = this.inside(gate, place);
      points.push(at);
      before = gate;
    }
    if (!walk(to.at, null)) return null;
    let length = 0;
    for (let i = 1; i < points.length; i++) length += apart(points[i - 1]!, points[i]!);
    return { points, gates: crossings, length };
  }

  /** About how far it is, without working out the walk. */
  distance(from: End, to: End): number {
    if (from.place === to.place) return along(from.at, to.at);
    const gates = this.through(from, to);
    if (!gates) return Infinity;
    let sum = 0;
    let at = from.at;
    for (const gate of gates) {
      sum += along(at, [gate.x, gate.y, gate.z]);
      at = [gate.x, gate.y, gate.z];
    }
    return sum + along(at, to.at);
  }

  private inPlace(
    place: Place,
    a: Spot3,
    b: Spot3,
    before: Gate | null,
    after: Gate | null,
    lane: number,
  ): readonly Spot3[] | null {
    if (place.kind === 'passage') return passage(place, a, b, lane);
    if (!before || !after) return this.grid(place).path(a, b);
    const key = `${before.id}>${after.id}>${place.id}`;
    let path = this.between.get(key);
    if (path === undefined) this.between.set(key, (path = this.grid(place).path(a, b)));
    return path;
  }

  /** Which doorways to take, in order: the shortest chain of places. */
  private through(from: End, to: End): Gate[] | null {
    if (from.place === to.place) return [];
    const { ways } = this;
    const cost = ways.map(() => Infinity);
    const came = ways.map(() => -1);
    const into = ways.map(() => ''); // the place a doorway has been gone through to
    const done = ways.map(() => false);
    ways.forEach((gate, i) => {
      if (gate.a !== from.place.id && gate.b !== from.place.id) return;
      cost[i] = along(from.at, [gate.x, gate.y, gate.z]);
      into[i] = gate.a === from.place.id ? gate.b : gate.a;
    });
    for (;;) {
      let best = -1;
      let least = Infinity;
      for (let i = 0; i < ways.length; i++) {
        if (done[i]) continue;
        const rest = into[i] === to.place.id ? along(at(ways[i]!), to.at) : 0;
        if (cost[i]! + rest < least) {
          least = cost[i]! + rest;
          best = i;
        }
      }
      if (best < 0) return null;
      done[best] = true;
      const here = into[best]!;
      if (here === to.place.id) {
        const out: Gate[] = [];
        for (let i = best; i >= 0; i = came[i]!) out.push(ways[i]!);
        return out.reverse();
      }
      ways.forEach((gate, i) => {
        if (done[i] || (gate.a !== here && gate.b !== here)) return;
        const total = cost[best]! + along(at(ways[best]!), at(gate)) + 0.5;
        if (total < cost[i]!) {
          cost[i] = total;
          came[i] = best;
          into[i] = gate.a === here ? gate.b : gate.a;
        }
      });
    }
  }
}

const at = (gate: Gate): Spot3 => [gate.x, gate.y, gate.z];

function apart(a: Spot3, b: Spot3): number {
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}

/** Roughly how far a walk between two points of a place is; stairs double back on themselves. */
function along(a: Spot3, b: Spot3): number {
  const up = Math.abs(a[2] - b[2]);
  return Math.hypot(a[0] - b[0], a[1] - b[1]) * 1.12 + (up > 1 ? up * 2.2 : 0);
}

/** Down a passage, keeping right. */
function passage(place: Place, a: Spot3, b: Spot3, lane: number): Spot3[] {
  const [, y0, , , y1] = place.box;
  const dx = b[0] - a[0];
  const far = Math.abs(dx);
  if (far < 2.2) return [a, b];
  // Going aft (+x), port (+y) is on the right hand.
  const s = Math.sign(dx);
  const y = (y0 + y1) / 2 + s * (LANE + lane * 0.28);
  const ease = Math.min(1.5, far * 0.35);
  return [a, [a[0] + s * ease, y, a[2]], [b[0] - s * ease, y, b[2]], b];
}
