/**
 * Where the crew can be in each room and what they do there: the seats, desks, sinks and bunks
 * measured on the finished rooms, and patches of open floor to stand on.
 */
import type { Routine } from '../content/crew';
import type { Rng } from '../sim/rng';
import type { Activity } from '../sim/schedule';
import type { Spot3 } from '../ship/grid';
import type { Place, ShipMap, Use } from '../ship/map';
import type { Routes } from '../ship/routes';

export interface Spot {
  readonly id: string;
  readonly place: Place;
  /** The furniture it belongs to; null for a patch of floor. */
  readonly use: Use | null;
  /** What it is, for the posts in billets.yaml: helm, desk, sensors … or floor. */
  readonly kind: string;
  /** Where their feet (or the mattress) are, and where they face: degrees, as on the plan. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly yaw: number;
  /** Where they stand just before they sit, lie down or start work. */
  readonly approach: Spot3;
  readonly jobs: ReadonlySet<Activity>;
  /** Which of the room's bunks it is. */
  readonly bunk: number | null;
  /** The department whose work it is; anyone else leaves it alone. */
  readonly trade?: string;
}

const GAMES = new Set(['foosball', 'arcade', 'dartboard']);
/** Furniture nobody of the crew uses by themselves: the captain's, and things not modelled in use. */
const NOBODY = new Set([
  'captains_chair',
  'bench_press',
  'surgery_table',
  'hospital_bed',
  'podium',
  'lift',
]);
/** Work that one department does, wherever it turns up. */
const TRADES: Readonly<Record<string, string>> = { open_hatch: 'engineering' };
/** Standing people keep this far from each other, and from doorways. */
const APART = 0.85;
const DOORWAY = 1.15;

export const kindOf = (use: Use): string => use.post ?? use.prop.split('~')[0]!;

export class Spots {
  private readonly rooms = new Map<string, readonly Spot[]>();
  private readonly open = new Map<string, readonly Spot3[]>();
  private readonly messes: ReadonlySet<string>;
  private readonly heads: ReadonlySet<string>;

  constructor(
    private readonly map: ShipMap,
    private readonly routes: Routes,
    routine: Routine,
  ) {
    this.messes = new Set(Object.values(routine.mess));
    this.heads = new Set(Object.values(routine.heads));
  }

  /** The furniture of a room that people use. */
  in(room: string): readonly Spot[] {
    let spots = this.rooms.get(room);
    if (!spots) {
      const place = this.map.places.get(room);
      this.rooms.set(room, (spots = place ? this.furniture(place) : []));
    }
    return spots;
  }

  private furniture(place: Place): Spot[] {
    const grid = this.routes.grid(place);
    const door = place.gates.find((gate) => gate.kind === 'door' || gate.kind === 'arch');
    if (!door) return [];
    const reach = grid.reachable(this.routes.inside(door, place));
    const out: Spot[] = [];
    let bunks = 0;
    place.uses.forEach((use, i) => {
      const bunk = use.pose === 'lie' && !NOBODY.has(kindOf(use)) ? bunks++ : null;
      const jobs = this.jobs(use, place);
      if (jobs.length === 0) return;
      const floor = place.box[2] + (use.pose === 'lie' ? 0 : use.z);
      const approach = grid.nearest(use.x, use.y, floor, 1.4, (x, y) => reach(x, y, floor));
      if (!approach) return;
      out.push({
        id: `${place.id}/${i}`,
        place,
        use,
        kind: kindOf(use),
        x: use.x,
        y: use.y,
        z: place.box[2] + use.z,
        yaw: use.yaw,
        approach,
        jobs: new Set(jobs),
        bunk,
        ...(TRADES[kindOf(use)] ? { trade: TRADES[kindOf(use)]! } : {}),
      });
    });
    return out;
  }

  /** What people do at a piece of furniture. */
  private jobs(use: Use, place: Place): Activity[] {
    const kind = kindOf(use);
    if (use.tag || NOBODY.has(kind)) return [];
    const type = place.room?.type;
    const home = type === 'habitation' || type === 'berthing';
    switch (use.pose) {
      case 'lie':
        return ['sleep', 'leisure'];
      case 'wash':
        return this.heads.has(place.id) || type === 'berthing' ? ['wash'] : ['duty'];
      case 'run':
      case 'cycle':
      case 'stretch':
        return ['leisure'];
      case 'relax':
        return this.messes.has(place.id) ? ['leisure', 'eat'] : ['leisure'];
      case 'sit':
        if (this.heads.has(place.id)) return [];
        if (this.messes.has(place.id)) return ['eat', 'leisure'];
        return home ? ['leisure'] : ['duty', 'leisure'];
      case 'work':
        if (GAMES.has(kind)) return ['leisure'];
        return home ? ['duty', 'leisure'] : ['duty'];
      case 'type':
        return type === 'berthing' ? ['leisure'] : ['duty'];
      case 'lean':
        return home ? ['leisure'] : ['duty', 'leisure'];
      case 'stand':
        // In a passage anyone stops to read the noticeboard.
        return home ? ['leisure'] : place.kind === 'passage' ? ['duty', 'leisure'] : ['duty'];
      default:
        return ['duty'];
    }
  }

  /**
   * A patch of floor to stand on, clear of doorways and of everyone in `others`: beside `near`
   * if given (facing them), or anywhere in the room.
   */
  floor(
    room: string,
    who: string,
    rng: Rng,
    others: readonly { readonly x: number; readonly y: number; readonly z: number }[],
    near?: { readonly x: number; readonly y: number; readonly z: number },
  ): Spot | null {
    const place = this.map.places.get(room);
    if (!place) return null;
    const free = this.standing(place);
    if (free.length === 0) return null;
    const crowded = ([x, y, z]: Spot3) =>
      others.some((one) => Math.abs(one.z - z) < 1 && Math.hypot(one.x - x, one.y - y) < APART);
    let at: Spot3 | null = null;
    let yaw = 0;
    if (near) {
      const around = free.filter(([x, y, z]) => {
        const gap = Math.hypot(near.x - x, near.y - y);
        return gap > 0.95 && gap < 1.35 && Math.abs(near.z - z) < 0.6;
      });
      at = rng.shuffled(around).find((point) => !crowded(point)) ?? null;
      if (at) yaw = heading(at[0], at[1], near.x, near.y);
    }
    if (!at) {
      for (let i = 0; i < 30; i++) {
        at = rng.pick(free);
        if (!crowded(at)) break;
      }
      const [x0, y0, , x1, y1] = place.box;
      // Towards the room, give or take, rather than at the nearest wall.
      yaw =
        place.kind === 'passage'
          ? rng.next() < 0.5
            ? 90
            : 270
          : heading(at![0], at![1], (x0 + x1) / 2, (y0 + y1) / 2) + (rng.next() - 0.5) * 90;
    }
    return standingAt(place, who, at!, yaw);
  }

  /** Where people can stand about in a room without being in the way. */
  private standing(place: Place): readonly Spot3[] {
    let out = this.open.get(place.id);
    if (out) return out;
    const door = place.gates.find((gate) => gate.kind === 'door' || gate.kind === 'arch');
    if (!door || place.kind === 'stairs' || place.kind === 'lift') out = [];
    else {
      const grid = this.routes.grid(place);
      const reach = grid.reachable(this.routes.inside(door, place));
      const all = [...grid.squares()].filter(([x, y, z]) => reach(x, y, z));
      const clear = all.filter(([x, y, z]) => {
        const by = place.gates.some(
          (gate) =>
            gate.kind !== 'pane' &&
            Math.abs(gate.z - z) < 1 &&
            Math.hypot(gate.x - x, gate.y - y) < DOORWAY + (place.kind === 'passage' ? 0.5 : 0),
        );
        if (by) return false;
        // On a landing or a flight of stairs nobody stands about.
        if (place.sheets.some((sheet) => sheet.from !== sheet.to && near(sheet, x, y)))
          return false;
        if (place.kind !== 'passage') return true;
        const middle = (place.box[1] + place.box[4]) / 2;
        return Math.abs(y - middle) > 0.75;
      });
      out = (clear.length > 0 ? clear : all).filter((_, i) => i % 3 === 0);
    }
    this.open.set(place.id, out);
    return out;
  }
}

/** Where someone sits on the edge of their bunk, on the way in or out of it. */
export interface Edge {
  /** Where their feet are: on the deck, or dangling from an upper bunk. */
  readonly at: Spot3;
  readonly yaw: number;
  /** How high above their feet they sit. */
  readonly seat: number;
}

export function edgeOf(spot: Spot): Edge {
  // Across the bunk, towards the side they get in from.
  const a = (spot.yaw * Math.PI) / 180;
  const [x, y] = spot.approach;
  const side = Math.cos(a) * (x - spot.x) + Math.sin(a) * (y - spot.y) < 0 ? -1 : 1;
  const [nx, ny] = [Math.cos(a) * side, Math.sin(a) * side];
  const height = spot.z - spot.approach[2];
  const seat = height < 0.65 ? height : 0.45;
  return {
    at: [spot.x + nx * 0.28, spot.y + ny * 0.28, spot.z - seat],
    yaw: heading(0, 0, nx, ny),
    seat,
  };
}

/** A patch of floor with someone on it. */
export function standingAt(place: Place, who: string, at: Spot3, yaw: number): Spot {
  const [x, y, z] = at;
  return {
    id: `${place.id}/floor/${who}`,
    place,
    use: null,
    kind: 'floor',
    x,
    y,
    z,
    yaw,
    approach: at,
    jobs: new Set(),
    bunk: null,
  };
}

function near(
  sheet: { readonly x0: number; readonly y0: number; readonly x1: number; readonly y1: number },
  x: number,
  y: number,
): boolean {
  return x > sheet.x0 - 0.5 && x < sheet.x1 + 0.5 && y > sheet.y0 - 0.5 && y < sheet.y1 + 0.5;
}

/** Which way something is from somewhere: degrees clockwise on the plan from starboard. */
export function heading(x: number, y: number, tx: number, ty: number): number {
  return (Math.atan2(tx - x, -(ty - y)) * 180) / Math.PI;
}
