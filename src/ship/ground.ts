/**
 * Where feet can go: walls, doorways, furniture, steps and stairs, for the captain walking about.
 * Bodies are upright circles that slide along whatever they meet.
 */
import { CLIMB, STEP, WALL, heightOn, type Gate, type Place, type ShipMap } from './map';

/** Where someone stands. */
export interface Stand {
  x: number;
  y: number;
  /** Height of their feet. */
  z: number;
  place: Place;
}

/** Something round in the way, such as a person. */
export interface Round {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly radius: number;
}

/** How tall a body is for bumping into things. */
const HEAD = 1.72;
/** Nobody steps down further than this. */
const DROP = 0.5;
/** Feet move at most this far before looking where they are again. */
const STRIDE = 0.07;
const EASE = 0.02;

type Rect = readonly [number, number, number, number];

export class Ground {
  constructor(
    private readonly map: ShipMap,
    /** Whether a way is open: the lift's doors are shut while its car is elsewhere. */
    private readonly open: (gate: Gate) => boolean = (gate) => gate.kind !== 'lift',
  ) {}

  /** The floor under a point for feet at height z: the highest within a step; null if none. */
  floor(place: Place, x: number, y: number, z: number): number | null {
    let best: number | null = null;
    for (const sheet of place.sheets) {
      if (x < sheet.x0 - EASE || x > sheet.x1 + EASE) continue;
      if (y < sheet.y0 - EASE || y > sheet.y1 + EASE) continue;
      const h = heightOn(sheet, x, y);
      if (h <= z + STEP + 0.02 && (best === null || h > best)) best = h;
    }
    return best;
  }

  /** Walks someone along by (dx, dy), sliding along walls and furniture. */
  walk(at: Stand, dx: number, dy: number, radius: number, others: readonly Round[] = []): void {
    const far = Math.hypot(dx, dy);
    const n = Math.max(1, Math.ceil(far / STRIDE));
    for (let i = 0; i < n; i++) this.step(at, dx / n, dy / n, radius, others);
  }

  private step(at: Stand, dx: number, dy: number, radius: number, others: readonly Round[]): void {
    if (this.go(at, at.x + dx, at.y + dy, radius, others)) return;
    // Something in the way: try along it, the longer way first.
    const first = Math.abs(dx) > Math.abs(dy);
    if (this.go(at, at.x + (first ? dx : 0), at.y + (first ? 0 : dy), radius, others)) return;
    this.go(at, at.x + (first ? 0 : dx), at.y + (first ? dy : 0), radius, others);
  }

  private go(at: Stand, x: number, y: number, radius: number, others: readonly Round[]): boolean {
    const ways = at.place.gates.filter(
      (gate) => gate.kind !== 'pane' && Math.abs(gate.z - at.z) < DROP && this.open(gate),
    );
    const near = ways.filter((gate) => Math.hypot(gate.x - x, gate.y - y) < gate.width / 2 + 1);
    let px = x;
    let py = y;
    for (let k = 0; k < 5; k++) {
      [px, py] = this.within(at.place, near, px, py, radius);
      const [qx, qy] = this.clear(at, near, px, py, radius, others);
      const moved = Math.hypot(qx - px, qy - py);
      px = qx;
      py = qy;
      if (moved < 1e-4) break;
      if (k === 4) return false;
    }
    // Never further back than they came, or a corner could throw them about.
    if (Math.hypot(px - at.x, py - at.y) > Math.hypot(x - at.x, y - at.y) + 0.03) return false;
    const place = this.side(at.place, near, px, py);
    const h = this.level(at.place, place, near, px, py, at.z);
    if (h === null || h < at.z - DROP) return false;
    at.x = px;
    at.y = py;
    at.z = h;
    at.place = place;
    return true;
  }

  /** The nearest point inside the walls, or in a doorway. */
  private within(
    place: Place,
    ways: readonly Gate[],
    x: number,
    y: number,
    radius: number,
  ): [number, number] {
    let best: [number, number] = [x, y];
    let least = Infinity;
    const consider = ([x0, y0, x1, y1]: Rect) => {
      const cx = Math.min(Math.max(x, x0), Math.max(x0, x1));
      const cy = Math.min(Math.max(y, y0), Math.max(y0, y1));
      const d = Math.hypot(cx - x, cy - y);
      if (d < least) {
        least = d;
        best = [cx, cy];
      }
    };
    consider(inner(place, radius));
    for (const gate of ways) {
      consider(threshold(gate, radius));
      const beyond = this.map.places.get(gate.a === place.id ? gate.b : gate.a);
      if (beyond && inThreshold(gate, x, y)) consider(inner(beyond, radius));
    }
    return best;
  }

  /** Pushed out of furniture, rails and people. */
  private clear(
    at: Stand,
    ways: readonly Gate[],
    x: number,
    y: number,
    radius: number,
    others: readonly Round[],
  ): [number, number] {
    const high = at.z + HEAD;
    const push = (place: Place) => {
      const low = at.z + (onStairs(place, x, y, at.z) ? CLIMB : STEP);
      for (const [x0, y0, z0, x1, y1, z1] of place.solids) {
        if (z1 <= low || z0 >= high) continue;
        const cx = Math.min(Math.max(x, x0), x1);
        const cy = Math.min(Math.max(y, y0), y1);
        const dx = x - cx;
        const dy = y - cy;
        const d2 = dx * dx + dy * dy;
        if (d2 >= radius * radius) continue;
        if (d2 > 1e-9) {
          const d = Math.sqrt(d2);
          x = cx + (dx / d) * radius;
          y = cy + (dy / d) * radius;
        } else {
          // Inside it: out the nearest side.
          const out = [x - x0, x1 - x, y - y0, y1 - y];
          const side = out.indexOf(Math.min(...out));
          if (side === 0) x = x0 - radius;
          else if (side === 1) x = x1 + radius;
          else if (side === 2) y = y0 - radius;
          else y = y1 + radius;
        }
      }
    };
    push(at.place);
    for (const gate of ways) {
      if (!inThreshold(gate, x, y)) continue;
      const beyond = this.map.places.get(gate.a === at.place.id ? gate.b : gate.a);
      if (beyond) push(beyond);
    }
    for (const other of others) {
      if (Math.abs(other.z - at.z) > 1.5) continue;
      const dx = x - other.x;
      const dy = y - other.y;
      const d = Math.hypot(dx, dy);
      const gap = radius + other.radius;
      if (d < gap && d > 1e-6) {
        // People give way a little: they don't stop anyone dead.
        const k = Math.min(1, (gap / d - 1) * 0.5);
        x += dx * k;
        y += dy * k;
      }
    }
    return [x, y];
  }

  /** Which place a point is in, coming from `place`: they change halfway through a doorway. */
  private side(place: Place, ways: readonly Gate[], x: number, y: number): Place {
    for (const gate of ways) {
      if (!inThreshold(gate, x, y)) continue;
      const past = (x - gate.x) * gate.nx + (y - gate.y) * gate.ny > 0;
      return this.map.places.get(past ? gate.b : gate.a) ?? place;
    }
    return place;
  }

  private level(
    from: Place,
    to: Place,
    ways: readonly Gate[],
    x: number,
    y: number,
    z: number,
  ): number | null {
    const here = this.floor(to, x, y, z) ?? this.floor(from, x, y, z);
    if (here !== null && here > z - DROP) return here;
    const way = ways.find((gate) => inThreshold(gate, x, y));
    return way ? way.z : here;
  }
}

/** True on a flight of stairs or a ramp, or about to set foot on one. */
function onStairs(place: Place, x: number, y: number, z: number): boolean {
  return place.sheets.some(
    (sheet) =>
      sheet.from !== sheet.to &&
      x > sheet.x0 - 0.3 &&
      x < sheet.x1 + 0.3 &&
      y > sheet.y0 - 0.3 &&
      y < sheet.y1 + 0.3 &&
      Math.abs(heightOn(sheet, x, y) - z) < CLIMB,
  );
}

function inner({ box: [x0, y0, , x1, y1] }: Place, r: number): Rect {
  return [x0 + r, y0 + r, x1 - r, y1 - r];
}

/** Where a body fits in a doorway: from inside one room to inside the next. */
function threshold(gate: Gate, r: number): Rect {
  const along = WALL + r + EASE;
  const across = Math.max(0.02, gate.width / 2 - r);
  return gate.nx !== 0
    ? [gate.x - along, gate.y - across, gate.x + along, gate.y + across]
    : [gate.x - across, gate.y - along, gate.x + across, gate.y + along];
}

/** True between the two rooms of a doorway, in the thickness of the wall. */
function inThreshold(gate: Gate, x: number, y: number): boolean {
  const along = Math.abs((x - gate.x) * gate.nx + (y - gate.y) * gate.ny);
  const across = Math.abs((x - gate.x) * gate.ny - (y - gate.y) * gate.nx);
  return along < WALL + 0.36 && across < gate.width / 2;
}
