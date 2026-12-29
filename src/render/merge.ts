/**
 * Puts a room together from its file: its own surfaces and every prop standing in it become one
 * mesh per drawing pass. Runs in a worker (roomWorker.ts), so the game goes on meanwhile.
 */
import type { Use } from '../ship/map';
import type { Screen } from '../ship/screens';
import type { ProbeHead } from './air';
import type { PassName, PropInfo, PropLibrary } from './assets';
import type { WallClock } from './clocks';
import type { MachinePlan } from './machines';
import { STRIDE, type MeshRef, type Pack } from './pack';

export interface PlacedProp {
  readonly p: string;
  /** Rows of a 3 x 4 matrix. */
  readonly m: readonly number[];
  /** Where its light starts on the sheet. */
  readonly l: readonly [number, number];
  readonly c?: readonly [number, number, number];
  readonly tag?: string;
}

/** A line round a ship: metres aft of its bow, and how far up or to starboard. */
export type Outline = readonly (readonly [number, number])[];

/** Ships as seen from port (up: above the lowest deck) and from above. */
export interface ShipLines {
  readonly side: Outline;
  readonly above: Outline;
}

/** What the game needs to know about a room once it is put together. */
export interface RoomInfo {
  readonly id: string;
  readonly name: string;
  readonly centre: readonly [number, number, number];
  readonly scale: number;
  readonly probes: ProbeHead;
  readonly light: {
    readonly size: readonly [number, number];
    readonly top: readonly [number, number];
  };
  readonly box: readonly [number, number, number, number, number, number];
  /** Where people can be: seats, desks, sinks, bunks (acts.ts says what they do there). */
  readonly uses: readonly Use[];
  /** Boxes nobody walks through, in plan space: x0 y0 z0 x1 y1 z1. */
  readonly solids: readonly (readonly [number, number, number, number, number, number])[];
  /** Where the floor is, if it isn't simply all of the room: x0 y0 x1 y1 height above the deck. */
  readonly floors: readonly (readonly [number, number, number, number, number])[];
  /** Slopes and stairs: x0 y0 x1 y1 from, to, and the axis they run along. */
  readonly ramps: readonly (readonly [number, number, number, number, number, number, 'x' | 'y'])[];
  /** Big displays, whose pictures the game draws. */
  readonly screens?: readonly Screen[];
  /** Ships seen from outside: boxes that stand for the hull, metres aft, up and to port, low to high. */
  readonly boxes?: readonly (readonly [number, number, number, number, number, number])[];
  /** Ships: the line round them. */
  readonly lines?: ShipLines;
  readonly clocks?: readonly WallClock[];
  readonly machines?: readonly MachinePlan[];
  /** How far the eye opens in this room, by day and by night (1 = an evenly lit room). */
  readonly exposure: readonly [number, number];
  /** The colour the day's lamps still glimmer in at night (linear). */
  readonly dusk: readonly [number, number, number];
  readonly reflect: {
    readonly at: readonly (readonly [number, number, number])[];
    readonly file: string;
    readonly res: number;
    readonly levels: number;
    readonly top: number;
  };
}

/** The header of a room's file (art/kit/export.py). */
export interface RoomHead extends RoomInfo {
  readonly parts: Partial<Record<PassName, MeshRef>>;
  readonly props: readonly PlacedProp[];
  /** Props only this room has; the others are in the shared library. */
  readonly lib: Readonly<Record<string, PropInfo>>;
}

/** Corners and triangles being collected for one mesh. */
class Batch {
  readonly corners: Uint8Array;
  readonly index: Uint32Array;
  private nv = 0;
  private ni = 0;

  constructor(vertices: number, indices: number) {
    this.corners = new Uint8Array(vertices * STRIDE);
    this.index = new Uint32Array(indices);
  }

  /** Copies a mesh in as it is. */
  add(corners: Uint8Array, index: Uint32Array): void {
    this.corners.set(corners, this.nv * STRIDE);
    this.link(index, corners.length / STRIDE);
  }

  private link(index: Uint32Array, count: number): void {
    for (let k = 0; k < index.length; k++) this.index[this.ni + k] = index[k]! + this.nv;
    this.ni += index.length;
    this.nv += count;
  }

  /** Copies a prop in, moved to its place in the room. */
  place(
    corners: Uint8Array,
    index: Uint32Array,
    scale: number,
    prop: PlacedProp,
    head: RoomHead,
  ): void {
    const count = corners.length / STRIDE;
    const at = this.nv * STRIDE;
    this.corners.set(corners, at);
    const from = new DataView(corners.buffer, corners.byteOffset, corners.byteLength);
    const to = new DataView(this.corners.buffer, at);
    const [a, b, c, tx, d, e, f, ty, g, h, i, tz] = prop.m as [
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
      number,
    ];
    const k = scale / head.scale;
    const [cx, cy, cz] = head.centre;
    const ox = (tx - cx) / head.scale;
    const oy = (ty - cy) / head.scale;
    const oz = (tz - cz) / head.scale;
    const size = Math.hypot(a, d, g);
    for (let n = 0, o = 0; n < count; n++, o += STRIDE) {
      const x = from.getInt16(o, true);
      const y = from.getInt16(o + 2, true);
      const z = from.getInt16(o + 4, true);
      to.setInt16(o, Math.round((a * x + b * y + c * z) * k + ox), true);
      to.setInt16(o + 2, Math.round((d * x + e * y + f * z) * k + oy), true);
      to.setInt16(o + 4, Math.round((g * x + h * y + i * z) * k + oz), true);
      let u = from.getInt8(o + 8) / 127;
      let v = from.getInt8(o + 9) / 127;
      let w = 1 - Math.abs(u) - Math.abs(v);
      if (w < 0) {
        const u0 = u;
        u = (1 - Math.abs(v)) * (u0 >= 0 ? 1 : -1);
        v = (1 - Math.abs(u0)) * (v >= 0 ? 1 : -1);
      }
      const nx = (a * u + b * v + c * w) / size;
      const ny = (d * u + e * v + f * w) / size;
      const nz = (g * u + h * v + i * w) / size;
      const s = 1 / (Math.abs(nx) + Math.abs(ny) + Math.abs(nz) || 1);
      u = nx * s;
      v = ny * s;
      w = nz * s;
      if (w < 0) {
        const u0 = u;
        u = (1 - Math.abs(v)) * (u0 >= 0 ? 1 : -1);
        v = (1 - Math.abs(u0)) * (v >= 0 ? 1 : -1);
      }
      to.setInt8(o + 8, Math.round(u * 127));
      to.setInt8(o + 9, Math.round(v * 127));
      to.setUint16(o + 16, from.getUint16(o + 16, true) + prop.l[0] * 16, true);
      to.setUint16(o + 18, from.getUint16(o + 18, true) + prop.l[1] * 16, true);
      if (prop.c) {
        for (let q = 0; q < 3; q++)
          to.setUint8(o + 20 + q, (from.getUint8(o + 20 + q) * prop.c[q]!) / 255);
      }
    }
    this.link(index, count);
  }

  /** The finished mesh, its corners split into the streams the shader reads. */
  streams(pass: PassName): RoomPart {
    const n = this.nv;
    const words = new Int16Array(this.corners.buffer, 0, (n * STRIDE) / 2);
    const place = new Int16Array(n * 4);
    const normal = new Int8Array(n * 4);
    const uv = new Int16Array(n * 2);
    const light = new Uint16Array(n * 2);
    const tint = new Uint8Array(n * 4);
    for (let k = 0; k < n; k++) {
      const w = (k * STRIDE) / 2;
      const b = k * STRIDE;
      place[k * 4] = words[w]!;
      place[k * 4 + 1] = words[w + 1]!;
      place[k * 4 + 2] = words[w + 2]!;
      place[k * 4 + 3] = words[w + 3]!;
      for (let q = 0; q < 4; q++) {
        normal[k * 4 + q] = this.corners[b + 8 + q]!;
        tint[k * 4 + q] = this.corners[b + 20 + q]!;
      }
      uv[k * 2] = words[w + 6]!;
      uv[k * 2 + 1] = words[w + 7]!;
      light[k * 2] = words[w + 8]!;
      light[k * 2 + 1] = words[w + 9]!;
    }
    const index = n < 65536 ? Uint16Array.from(this.index) : this.index;
    return { pass, place, normal, uv, light, tint, index };
  }
}

/** One drawing pass of a room, as the arrays the graphics card takes. */
export interface RoomPart {
  readonly pass: PassName;
  /** Position, and surface * 256 + edge wear. */
  readonly place: Int16Array;
  /** Octahedral normal, lamp group, glow strength. */
  readonly normal: Int8Array;
  readonly uv: Int16Array;
  readonly light: Uint16Array;
  readonly tint: Uint8Array;
  readonly index: Uint16Array | Uint32Array;
}

export interface RoomData {
  readonly head: RoomInfo;
  readonly parts: readonly RoomPart[];
  /** The light probes' numbers (air.ts). */
  readonly air: Uint8Array;
}

/** The passes in the order they are drawn. */
export const PASSES: readonly PassName[] = ['solid', 'grating', 'decal', 'screen', 'glass'];

export function mergeRoom(pack: Pack<RoomHead>, props: PropLibrary): RoomData {
  const { parts: own, props: placed, lib, ...info } = pack.head;
  const find = (name: string) => lib[name] ?? props.head.props[name];
  const library = new Map<MeshRef, { corners: Uint8Array; index: Uint32Array }>();
  const take = (name: string, ref: MeshRef) => {
    let mesh = library.get(ref);
    if (!mesh) library.set(ref, (mesh = (name in lib ? pack : props).mesh(ref)));
    return mesh;
  };
  const parts: RoomPart[] = [];
  for (const pass of PASSES) {
    const walls = own[pass];
    const here = placed.filter((one) => find(one.p)?.parts[pass]);
    if (!walls && here.length === 0) continue;
    let nv = walls?.nv ?? 0;
    let ni = walls?.ni ?? 0;
    for (const one of here) {
      const ref = find(one.p)!.parts[pass]!;
      nv += ref.nv;
      ni += ref.ni;
    }
    const batch = new Batch(nv, ni);
    if (walls) {
      const { corners, index } = pack.mesh(walls);
      batch.add(corners, index);
    }
    for (const one of here) {
      const { scale, parts: meshes } = find(one.p)!;
      const { corners, index } = take(one.p, meshes[pass]!);
      batch.place(corners, index, scale, one, pack.head);
    }
    parts.push(batch.streams(pass));
  }
  return { head: info, parts, air: pack.array(info.probes.sh) };
}

/** A prop on its own, at the scale in its header: things that move by themselves. */
export function loosePart(from: PropLibrary, name: string): { part: RoomPart; scale: number } {
  const { parts, scale } = from.head.props[name]!;
  const ref = parts.solid!;
  const batch = new Batch(ref.nv, ref.ni);
  const { corners, index } = from.mesh(ref);
  batch.add(corners, index);
  return { part: batch.streams('solid'), scale };
}

/** The arrays of a room, which can be handed from the worker to the game without copying. */
export function arraysOf({ parts, air }: RoomData): ArrayBuffer[] {
  return [
    air,
    ...parts.flatMap(({ place, normal, uv, light, tint, index }) => [
      place,
      normal,
      uv,
      light,
      tint,
      index,
    ]),
  ].map((array) => array.buffer as ArrayBuffer);
}
