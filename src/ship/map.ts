/**
 * The ship as people move through it: every room, passage, stairwell and the lift as a place with
 * its floors, stairs and furniture, and every doorway between two places. Made from the deck
 * plans (content/ship/) and from what was measured on the finished rooms
 * (public/assets/ship/plan.json, written by art/tools/plan.py).
 *
 * Plain maths with no 3D library: the captain's feet, the crew's paths, the renderer's view
 * through doorways and the tests all share it. Places on the plan are in metres, x from the bow
 * and y from starboard; heights are above the lowest deck.
 */
import type { Deck, Room, Shaft, Ship } from '../content/ship';
import type { Screen } from './screens';

/** x0, y0, z0, x1, y1, z1. */
export type Box = readonly [number, number, number, number, number, number];

/** A place in a room where someone can be, as measured on the finished room (art/kit/spots.py). */
export interface Use {
  /** sit, type, relax, work, lean, wash, cook, lie, stand … (src/render/crew/acts.ts). */
  readonly pose: string;
  /** The thing it belongs to: chair, console, sink_unit … */
  readonly prop: string;
  /** Plan position (metres), height above the room's base, and where they face (degrees). */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly yaw: number;
  readonly seat?: number;
  readonly item?: string;
  /** The surface in front: how far its edge is, and how high. */
  readonly desk?: readonly [number, number];
  /** A seat with room for a tray on the table in front. */
  readonly clear?: 1;
  readonly wall?: number;
  /** Bunks: 0 is the lowest. */
  readonly level?: number;
  /** From the thing's front to where they face: degrees counter-clockwise. */
  readonly turn?: number;
  /** Beds: where someone stands to get in, from the spot: across the thing's front, and back. */
  readonly reach?: readonly [number, number];
  /** Whose it is: captain, xo. */
  readonly tag?: string;
  /** What billets.yaml calls it, where there are several alike: the bridge's sensors. */
  readonly post?: string;
}

/** What the finished room says about itself (art/tools/plan.py). */
export interface RoomPlan {
  readonly box: Box;
  /** Where the floor is, if it isn't simply all of the room: x0 y0 x1 y1, height above its base. */
  readonly floors?: readonly (readonly [number, number, number, number, number])[];
  /** Stairs: x0 y0 x1 y1, height at the low-coordinate end and at the other, axis they run along. */
  readonly ramps?: readonly (readonly [
    number,
    number,
    number,
    number,
    number,
    number,
    'x' | 'y',
  ])[];
  /** Boxes nobody walks through; the lowest are steps. */
  readonly solids?: readonly Box[];
  /** Places to sit, stand, work and sleep. */
  readonly uses?: readonly Use[];
  /** Big displays the captain can look at closely. */
  readonly screens?: readonly Screen[];
  /** How far the eye opens there, by day and by night. */
  readonly exposure: readonly [number, number];
  /** The size of its light sheets, and of all its files. */
  readonly texels: number;
  readonly bytes: number;
}

export interface ShipPlan {
  readonly rooms: Readonly<Record<string, RoomPlan>>;
  /** By deck: what its doors are painted, and the stripe across them. */
  readonly doors: Readonly<Record<string, { readonly paint: string; readonly accent: string }>>;
}

/** A piece of floor: level, or sloping along one axis. */
export interface Sheet {
  readonly x0: number;
  readonly y0: number;
  readonly x1: number;
  readonly y1: number;
  /** Height at the low-coordinate end, and at the other. */
  readonly from: number;
  readonly to: number;
  readonly axis: 'x' | 'y';
}

/** A way (or a window) from one place to another. */
export interface Gate {
  readonly id: string;
  /** A door is a hatch that slides; an arch is always open; the lift's open when the car is there. */
  readonly kind: 'door' | 'arch' | 'lift' | 'pane';
  /** The room or shaft it belongs to, and the passage or room beyond. */
  readonly a: string;
  readonly b: string;
  readonly deck: number;
  /** The middle of its threshold. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly width: number;
  /** From the floor: where the opening starts (0 but for windows) and ends. */
  readonly sill: number;
  readonly top: number;
  /** The way through from a to b, on the plan. */
  readonly nx: number;
  readonly ny: number;
  /**
   * Which way a door's one leaf slides into the wall: 1 along (-ny, nx), -1 against it; 0 where
   * there are two leaves, or none.
   */
  readonly slide: -1 | 0 | 1;
}

export interface Place {
  readonly id: string;
  readonly name: string;
  readonly kind: 'room' | 'passage' | 'stairs' | 'lift';
  /** Its entry in the deck plan; none for stairs and the lift. */
  readonly room: Room | null;
  /** The deck you enter it from (stairs and the lift: the lowest they serve). */
  readonly deck: number;
  readonly box: Box;
  readonly sheets: readonly Sheet[];
  readonly solids: readonly Box[];
  readonly uses: readonly Use[];
  /** Big displays the captain can look at closely. */
  readonly screens: readonly Screen[];
  readonly gates: readonly Gate[];
  readonly plan: RoomPlan;
}

/** Half the thickness of a wall, a door's usual size (art/rooms/kit.py), and the stairs' arch. */
export const WALL = 0.14;
const DOOR = { width: 1.1, height: 2.08 };
const ARCH = 1.3;
/** Windows between rooms (art/rooms/base.py). */
const PANE = { sill: 0.95, top: 2.35 };
export class ShipMap {
  readonly places: ReadonlyMap<string, Place>;
  readonly gates: readonly Gate[];
  /** The lowest deck's number, whose floor is at height 0. */
  readonly bottom: number;
  readonly storey: number;

  constructor(
    readonly ship: Ship,
    plan: ShipPlan,
  ) {
    this.bottom = Math.max(...ship.decks.map((deck) => deck.deck));
    this.storey = ship.deckHeight;
    const gates: Gate[] = [];
    for (const deck of ship.decks) {
      for (const room of deck.rooms) gates.push(...this.gatesOf(deck, room));
      for (const shaft of ship.shafts)
        if (shaft.decks.includes(deck.deck)) gates.push(this.shaftGate(deck, shaft));
    }
    for (const gate of gates) if (gate.kind === 'door') Object.assign(gate, sideways(gate, gates));
    this.gates = gates;
    const places = new Map<string, Place>();
    const add = (
      id: string,
      name: string,
      kind: Place['kind'],
      room: Room | null,
      deck: number,
    ) => {
      const built = plan.rooms[id];
      if (!built) return;
      places.set(id, {
        id,
        name,
        kind,
        room,
        deck,
        box: built.box,
        sheets: sheetsOf(built),
        solids: built.solids ?? [],
        uses: built.uses ?? [],
        screens: built.screens ?? [],
        gates: gates.filter((gate) => gate.a === id || gate.b === id),
        plan: built,
      });
    };
    for (const { deck, rooms } of ship.decks)
      for (const room of rooms)
        add(room.id, room.name, room.type === 'passage' ? 'passage' : 'room', room, deck);
    for (const shaft of ship.shafts)
      add(
        shaft.id,
        shaft.name,
        shaft.type === 'lift' ? 'lift' : 'stairs',
        null,
        Math.max(...shaft.decks),
      );
    this.places = places;
  }

  /** The height of a deck's floor. */
  floorOf(deck: number): number {
    return (this.bottom - deck) * this.storey;
  }

  /** The deck someone standing at a height is on (on the stairs: the nearer one). */
  deckAt(z: number): number {
    const deck = this.bottom - Math.round(z / this.storey);
    return Math.min(this.bottom, Math.max(this.ship.decks[0]!.deck, deck));
  }

  /** Moves a place to stand at another height: the lift's car. */
  raise(place: Place, z: number): void {
    const [x0, y0, z0, x1, y1, z1] = place.box;
    const up = z - z0;
    if (up === 0) return;
    Object.assign(place, {
      box: [x0, y0, z, x1, y1, z1 + up],
      sheets: place.sheets.map((sheet) => ({ ...sheet, from: sheet.from + up, to: sheet.to + up })),
      solids: place.solids.map(([a, b, c, d, e, f]) => [a, b, c + up, d, e, f + up]),
    } satisfies Partial<Place>);
  }

  place(id: string): Place {
    const place = this.places.get(id);
    if (!place) throw new Error(`There is no ${id} aboard`);
    return place;
  }

  /** The place around a point, feet at height z; in a doorway, the side the point is on. */
  at(x: number, y: number, z: number): Place | null {
    let best: Place | null = null;
    let least = 0.35;
    for (const place of this.places.values()) {
      const [x0, y0, z0, x1, y1, z1] = place.box;
      if (z < z0 - 0.4 || z > z1 - 0.8) continue;
      const out = Math.max(x0 - x, x - x1, y0 - y, y - y1, 0);
      if (out < least) {
        best = place;
        least = out;
      }
      if (out === 0) break;
    }
    return best;
  }

  private gatesOf(deck: Deck, room: Room): Gate[] {
    const out: Gate[] = [];
    const z = this.floorOf(deck.deck);
    room.doors.forEach(([x, y, width]) => {
      const [nx, ny] = outward(room.rect, x, y);
      const beyond = roomNear(deck, room, x + nx * 0.2, y + ny * 0.2);
      if (!beyond) return;
      out.push({
        id: `${room.id}:${x},${y}`,
        kind: width ? 'arch' : 'door',
        a: room.id,
        b: beyond.partOf ?? beyond.id,
        deck: deck.deck,
        x,
        y,
        z,
        width: width ?? DOOR.width,
        sill: 0,
        top: DOOR.height,
        nx,
        ny,
        slide: 0,
      });
    });
    room.panes.forEach(([x, y, width]) => {
      const [nx, ny] = outward(room.rect, x, y);
      const beyond = roomNear(deck, room, x + nx * 0.2, y + ny * 0.2);
      if (!beyond) return;
      out.push({
        id: `${room.id}:pane:${x},${y}`,
        kind: 'pane',
        a: room.id,
        b: beyond.partOf ?? beyond.id,
        deck: deck.deck,
        x,
        y,
        z,
        width,
        ...PANE,
        nx,
        ny,
        slide: 0,
      });
    });
    return out;
  }

  private shaftGate(deck: Deck, shaft: Shaft): Gate {
    const [x, y] = shaft.opening;
    const [nx, ny] = outward(shaft.rect, x, y);
    const beyond = roomNear(deck, null, x + nx * 0.2, y + ny * 0.2);
    if (!beyond) throw new Error(`${shaft.id} opens onto nothing on deck ${deck.deck}`);
    const lift = shaft.type === 'lift';
    return {
      id: `${shaft.id}@${deck.deck}`,
      kind: lift ? 'lift' : 'arch',
      a: shaft.id,
      b: beyond.id,
      deck: deck.deck,
      x,
      y,
      z: this.floorOf(deck.deck),
      width: lift ? DOOR.width : ARCH,
      sill: 0,
      top: DOOR.height,
      nx,
      ny,
      slide: 0,
    };
  }
}

/** The metres of wall beside an opening, on either side of it, before the next one begins. */
export function besides(gate: Gate, gates: readonly Gate[]): [number, number] {
  const free: [number, number] = [Infinity, Infinity];
  for (const other of gates) {
    if (other === gate || other.deck !== gate.deck) continue;
    if (Math.abs(other.nx) !== Math.abs(gate.nx)) continue;
    const [dx, dy] = [other.x - gate.x, other.y - gate.y];
    if (Math.abs(dx * gate.nx + dy * gate.ny) > 2 * WALL) continue;
    const along = dy * gate.nx - dx * gate.ny;
    const side = along < 0 ? 0 : 1;
    free[side] = Math.min(free[side], Math.abs(along) - (other.width + gate.width) / 2);
  }
  return free;
}

/** A door slides behind the longer stretch of wall, so that it never shows in the next opening. */
function sideways(gate: Gate, gates: readonly Gate[]): { slide: -1 | 1 } {
  const [before, after] = besides(gate, gates);
  return { slide: before > after ? -1 : 1 };
}

/** The height of a piece of floor at a point. */
export function heightOn(sheet: Sheet, x: number, y: number): number {
  if (sheet.from === sheet.to) return sheet.from;
  const t =
    sheet.axis === 'x'
      ? (x - sheet.x0) / (sheet.x1 - sheet.x0)
      : (y - sheet.y0) / (sheet.y1 - sheet.y0);
  return sheet.from + (sheet.to - sheet.from) * Math.min(1, Math.max(0, t));
}

/** Someone on a flight of stairs. */
export interface OnStairs {
  /** How far up, counted in steps: the middle of the first is at 0.5. */
  readonly step: number;
  readonly count: number;
  /** Metres: how high a step is, and how deep. */
  readonly rise: number;
  readonly going: number;
  /** Height of the foot of the flight. */
  readonly foot: number;
  /** The way up, on the plan. */
  readonly ux: number;
  readonly uy: number;
}

/** About how high steps are (art/rooms/shafts.py). */
const RISE = 0.175;

/** Which flight of stairs someone is on, if any. */
export function onFlight(place: Place, x: number, y: number, z: number): OnStairs | null {
  if (place.kind !== 'stairs') return null;
  for (const sheet of place.sheets) {
    if (sheet.from === sheet.to) continue;
    if (x < sheet.x0 || x > sheet.x1 || y < sheet.y0 || y > sheet.y1) continue;
    if (Math.abs(heightOn(sheet, x, y) - z) > 0.4) continue;
    const up = sheet.to > sheet.from;
    const [at, from, to] = sheet.axis === 'x' ? [x, sheet.x0, sheet.x1] : [y, sheet.y0, sheet.y1];
    const total = Math.abs(sheet.to - sheet.from);
    // The last rise ends on the landing, so there is one step fewer than there are rises.
    const count = Math.max(2, Math.round(total / RISE));
    const going = (to - from) / (count - 1);
    const way = up ? 1 : -1;
    return {
      step: (up ? at - from : to - at) / going,
      count,
      rise: total / count,
      going,
      foot: Math.min(sheet.from, sheet.to),
      ux: sheet.axis === 'x' ? way : 0,
      uy: sheet.axis === 'x' ? 0 : way,
    };
  }
  return null;
}

function sheetsOf({ box, floors, ramps, solids }: RoomPlan): Sheet[] {
  const [x0, y0, z0, x1, y1] = box;
  const out: Sheet[] = (floors ?? [[x0, y0, x1, y1, 0] as const]).map(([a, b, c, d, h]) => ({
    x0: a,
    y0: b,
    x1: c,
    y1: d,
    from: z0 + h,
    to: z0 + h,
    axis: 'x',
  }));
  for (const [a, b, c, d, from, to, axis] of ramps ?? [])
    out.push({ x0: a, y0: b, x1: c, y1: d, from: z0 + from, to: z0 + to, axis });
  // Something as low as a step can be stood on: a platform, the edge of a dais.
  for (const [a, b, , c, d, top] of solids ?? [])
    if (top - z0 > 0.02 && top - z0 < STEP && c - a > 0.4 && d - b > 0.4)
      out.push({ x0: a, y0: b, x1: c, y1: d, from: top, to: top, axis: 'x' });
  return out;
}

/** The highest step anyone takes without stairs; and on them, how far ahead steps don't count. */
export const STEP = 0.26;
export const CLIMB = 0.5;

/** The way out of a rectangle at a point on its edge. */
function outward(
  [x, y, w, h]: readonly [number, number, number, number],
  px: number,
  py: number,
): [number, number] {
  const gaps = [Math.abs(px - x), Math.abs(px - x - w), Math.abs(py - y), Math.abs(py - y - h)];
  const nearest = gaps.indexOf(Math.min(...gaps));
  return (
    [
      [-1, 0],
      [1, 0],
      [0, -1],
      [0, 1],
    ] as const
  )[nearest]!.slice() as [number, number];
}

function roomNear(deck: Deck, not: Room | null, x: number, y: number): Room | null {
  return (
    deck.rooms.find(
      ({ rect: [rx, ry, w, h], ...room }) =>
        room.id !== not?.id && x >= rx && x <= rx + w && y >= ry && y <= ry + h,
    ) ?? null
  );
}
