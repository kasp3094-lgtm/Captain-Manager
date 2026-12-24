/**
 * Puts a person together: takes the parts they wear, blends them to their body and face, colours
 * them, and packs everything into two meshes (solid things and hair) that share their corners.
 * Faces can be blended again every frame, for blinking and talking.
 */
import { BufferAttribute, BufferGeometry } from 'three';
import { MATERIAL, UNIT, type CrewParts, type Move, type PartData, type Slot } from './parts';

/** sRGB, 0 to 255. */
export type Colour = readonly [number, number, number];

export interface Piece {
  readonly part: string;
  /** Which outfit's sheet its cloth shows. */
  readonly sheet?: string;
  /** Shirt and trousers in one: the shader colours it like the legs below the belt. */
  readonly split?: boolean;
}

export interface Recipe {
  /** How much of every body and face shape. */
  readonly shapes: Readonly<Record<string, number>>;
  readonly pieces: readonly Piece[];
  readonly tint: Readonly<Record<Slot, Colour>>;
}

/** The lowest bone of the back: it moves up and down with the waist. */
const SPINE = 2;

/** Parts that move when the face does; they come first in the buffers. */
const FACE_PARTS = new Set(['head', 'face', 'lashes']);

export const LEVELS = 3;
/** Height of the belt on the average body, metres. */
const BELT = 0.972;
/** Added to the number of a corner's sheet: this piece changes colour at the belt. */
const SPLIT = 128;
/** In place of a sheet's number: something held, not part of the body. */
const THING = 64;

export interface Body {
  readonly solid: BufferGeometry;
  readonly hair: BufferGeometry;
  /** Per level of detail: where its indices start, and how many. */
  readonly solidRanges: readonly (readonly [number, number])[];
  readonly hairRanges: readonly (readonly [number, number])[];
  /** Joint places at rest. */
  readonly joints: Float32Array;
  /** How high this body wears its belt, metres. */
  readonly belt: number;
  readonly face: Face;
  dispose(): void;
}

/** A body as plain lists of numbers, so that a worker can make it (bodyWorker.ts). */
export interface Made {
  /** Places and what is open to the light; normals and material; and so on, per corner. */
  readonly place: Int16Array;
  readonly normal: Int8Array;
  readonly uv: Int16Array;
  readonly joints: Uint8Array;
  readonly weights: Uint8Array;
  readonly tint: Uint8Array;
  readonly solid: Triangles;
  readonly hair: Triangles;
  /** Where its own joints are at rest. */
  readonly own: Float32Array;
  readonly belt: number;
  /** The parts of the face, where they start, and their corners before any expression. */
  readonly looks: readonly { readonly part: string; readonly start: number }[];
  readonly faceP: Float32Array;
  readonly faceN: Float32Array;
}

interface Triangles {
  readonly index: Uint16Array | Uint32Array;
  readonly ranges: readonly (readonly [number, number])[];
}

/** Everything of a body that would be copied on its way from a worker. */
export function listsOf(made: Made): Transferable[] {
  const lists = [
    made.place,
    made.normal,
    made.uv,
    made.joints,
    made.weights,
    made.tint,
    made.solid.index,
    made.hair.index,
    made.own,
    made.faceP,
    made.faceN,
  ];
  return lists.map((list) => list.buffer);
}

export function compose(parts: CrewParts, recipe: Recipe): Body {
  return assemble(parts, make(parts, recipe));
}

/** The heavy part of the work: blending every corner of what someone is made of. */
export function make(parts: CrewParts, recipe: Recipe): Made {
  const pieces = [...recipe.pieces].sort(
    (a, b) => Number(FACE_PARTS.has(b.part)) - Number(FACE_PARTS.has(a.part)),
  );
  const data = pieces.map((piece) => parts.get(piece.part));
  const count = data.reduce((sum, part) => sum + part.count, 0);
  const p = new Float32Array(count * 3);
  const n = new Float32Array(count * 3);
  const place = new Int16Array(count * 4);
  const normal = new Int8Array(count * 4);
  const uv = new Int16Array(count * 2);
  const joints = new Uint8Array(count * 4);
  const weights = new Uint8Array(count * 4);
  const tint = new Uint8Array(count * 4);
  const slots = parts.head.slots;

  let at = 0;
  let faceEnd = 0;
  const starts: number[] = [];
  pieces.forEach((piece, i) => {
    const part = data[i]!;
    starts.push(at);
    for (let k = 0; k < part.count * 3; k++) {
      p[at * 3 + k] = part.p[k]!;
      n[at * 3 + k] = part.n[k]! / 127;
    }
    for (const [shape, amount] of Object.entries(recipe.shapes)) {
      const move = part.moves.get(shape);
      if (move && Math.abs(amount) > 1e-3) apply(p, n, at, move, amount);
    }
    const sheet = Math.max(0, piece.sheet ? parts.head.wear.indexOf(piece.sheet) : 0);
    uv.set(part.uv, at * 2);
    joints.set(part.joints, at * 4);
    weights.set(part.weights, at * 4);
    for (let k = 0; k < part.count; k++) {
      const slot = slots[part.slot[k]!]!;
      const material = part.material[k]!;
      const colour = material === MATERIAL.mouth ? (MOUTH[slot] ?? MOUTH.skin) : recipe.tint[slot];
      const o = (at + k) * 4;
      tint[o] = colour[0];
      tint[o + 1] = colour[1];
      tint[o + 2] = colour[2];
      tint[o + 3] = piece.split ? sheet + SPLIT : sheet;
      place[o + 3] = part.open[k]! * 128;
      normal[o + 3] = material;
    }
    at += part.count;
    if (FACE_PARTS.has(piece.part)) faceEnd = at;
  });

  write(p, n, place, normal, 0, count);
  const own = jointsFor(parts, recipe.shapes);
  const buckle = pieces.findIndex((piece) => piece.part === 'belt');
  let belt = BELT + own[SPINE * 3 + 1]! - parts.head.joints[SPINE]![1];
  if (buckle >= 0) {
    const [start, corners] = [starts[buckle]!, data[buckle]!.count];
    let sum = 0;
    for (let k = 0; k < corners; k++) sum += p[(start + k) * 3 + 1]!;
    belt = sum / corners / UNIT;
  }
  const isHair = ({ material: [first] }: PartData) =>
    first === MATERIAL.cards || first === MATERIAL.fur;
  return {
    place,
    normal,
    uv,
    joints,
    weights,
    tint,
    solid: triangles(data, starts, count, (part) => !isHair(part)),
    hair: triangles(data, starts, count, isHair),
    own,
    belt,
    looks: pieces.flatMap((piece, i) =>
      FACE_PARTS.has(piece.part) ? [{ part: piece.part, start: starts[i]! }] : [],
    ),
    faceP: p.slice(0, faceEnd * 3),
    faceN: n.slice(0, faceEnd * 3),
  };
}

/** Makes meshes of it. */
export function assemble(parts: CrewParts, made: Made): Body {
  const solid = new BufferGeometry();
  const hair = new BufferGeometry();
  const streams = {
    position: new BufferAttribute(made.place, 4),
    aNormal: new BufferAttribute(made.normal, 4),
    aUv: new BufferAttribute(made.uv, 2),
    aJoints: new BufferAttribute(made.joints, 4),
    aWeights: new BufferAttribute(made.weights, 4, true),
    aTint: new BufferAttribute(made.tint, 4),
  };
  for (const [name, stream] of Object.entries(streams)) {
    solid.setAttribute(name, stream);
    hair.setAttribute(name, stream);
  }
  solid.setIndex(new BufferAttribute(made.solid.index, 1));
  hair.setIndex(new BufferAttribute(made.hair.index, 1));
  return {
    solid,
    hair,
    solidRanges: made.solid.ranges,
    hairRanges: made.hair.ranges,
    joints: made.own,
    belt: made.belt,
    face: new Face(
      made.looks.map(({ part, start }) => ({ part: parts.get(part), start })),
      made.faceP,
      made.faceN,
      streams.position,
      streams.aNormal,
    ),
    dispose() {
      solid.dispose();
      hair.dispose();
    },
  };
}

/**
 * Something held, shaped like a body's mesh so the same material can draw it: made for the average
 * body and moved to this body's hand. The first of its colours can be chosen.
 */
export function carry(
  parts: CrewParts,
  item: string,
  joints: Float32Array,
  colour?: Colour,
): BufferGeometry {
  const part = parts.get(`item-${item}`);
  const { bone, colours } = parts.head.items[item]!;
  const n = part.count;
  const place = new Int16Array(n * 4);
  const normal = new Int8Array(n * 4);
  const tint = new Uint8Array(n * 4);
  const shift = [0, 1, 2].map((k) =>
    Math.round((joints[bone * 3 + k]! - parts.head.joints[bone]![k]!) * UNIT),
  );
  for (let i = 0; i < n; i++) {
    const slot = part.slot[i]!;
    const [r, g, b] = slot === 0 && colour ? colour : colours[slot]!;
    for (let k = 0; k < 3; k++) {
      place[i * 4 + k] = part.p[i * 3 + k]! + shift[k]!;
      normal[i * 4 + k] = part.n[i * 3 + k]!;
    }
    place[i * 4 + 3] = part.open[i]! * 128;
    normal[i * 4 + 3] = part.material[i]!;
    tint[i * 4] = r;
    tint[i * 4 + 1] = g;
    tint[i * 4 + 2] = b;
    tint[i * 4 + 3] = THING;
  }
  const out = new BufferGeometry();
  out.setAttribute('position', new BufferAttribute(place, 4));
  out.setAttribute('aNormal', new BufferAttribute(normal, 4));
  out.setAttribute('aUv', new BufferAttribute(part.uv, 2));
  out.setAttribute('aJoints', new BufferAttribute(part.joints, 4));
  out.setAttribute('aWeights', new BufferAttribute(part.weights, 4, true));
  out.setAttribute('aTint', new BufferAttribute(tint, 4));
  out.setIndex(new BufferAttribute(Uint16Array.from(part.levels[0]!), 1));
  return out;
}

/** The inside of the mouth isn't the colour of the skin. */
const MOUTH: Partial<Record<Slot, Colour>> & { skin: Colour } = {
  skin: [96, 38, 36],
  trim: [150, 82, 80],
  white: [222, 214, 198],
};

/** Where a shaped body's joints are at rest. */
export function jointsFor(
  parts: CrewParts,
  shapes: Readonly<Record<string, number>>,
): Float32Array {
  const { joints, jointMoves } = parts.head;
  const out = Float32Array.from(joints.flat());
  for (const [shape, moves] of Object.entries(jointMoves)) {
    const amount = shapes[shape] ?? 0;
    if (amount) moves.forEach((move, i) => move.forEach((v, k) => (out[i * 3 + k]! += v * amount)));
  }
  return out;
}

function apply(p: Float32Array, n: Float32Array, start: number, move: Move, amount: number): void {
  const { at, count } = move;
  const turn = amount / 64;
  for (let k = 0; k < 3; k++) {
    for (let i = 0; i < count; i++) {
      const o = (start + (at ? at[i]! : i)) * 3 + k;
      p[o]! += move.p[k * count + i]! * amount;
      n[o]! += move.n[k * count + i]! * turn;
    }
  }
}

function write(
  p: Float32Array,
  n: Float32Array,
  place: Int16Array,
  normal: Int8Array,
  from: number,
  to: number,
): void {
  for (let i = from; i < to; i++) {
    place[i * 4] = Math.round(p[i * 3]!);
    place[i * 4 + 1] = Math.round(p[i * 3 + 1]!);
    place[i * 4 + 2] = Math.round(p[i * 3 + 2]!);
    const x = n[i * 3]!;
    const y = n[i * 3 + 1]!;
    const z = n[i * 3 + 2]!;
    const s = 127 / (Math.sqrt(x * x + y * y + z * z) || 1);
    normal[i * 4] = Math.round(x * s);
    normal[i * 4 + 1] = Math.round(y * s);
    normal[i * 4 + 2] = Math.round(z * s);
  }
}

function triangles(
  data: readonly PartData[],
  starts: readonly number[],
  corners: number,
  wanted: (part: PartData) => boolean,
): Triangles {
  const ranges: [number, number][] = [];
  const total = data.reduce(
    (sum, part) => sum + (wanted(part) ? part.levels.reduce((s, level) => s + level.length, 0) : 0),
    0,
  );
  const out = corners < 65536 ? new Uint16Array(total) : new Uint32Array(total);
  let at = 0;
  for (let level = 0; level < LEVELS; level++) {
    const from = at;
    data.forEach((part, i) => {
      if (!wanted(part)) return;
      const start = starts[i]!;
      for (const k of part.levels[level]!) out[at++] = k + start;
    });
    ranges.push([from, at - from]);
  }
  return { index: out, ranges };
}

/** The part of a body that changes with its expression. */
export class Face {
  private readonly count: number;
  private readonly workP: Float32Array;
  private readonly workN: Float32Array;
  private last = '';

  constructor(
    private readonly looks: readonly { readonly part: PartData; readonly start: number }[],
    /** Its corners before any expression. */
    private readonly p: Float32Array,
    private readonly n: Float32Array,
    private readonly place: BufferAttribute,
    private readonly normal: BufferAttribute,
  ) {
    this.count = p.length / 3;
    this.workP = new Float32Array(p.length);
    this.workN = new Float32Array(p.length);
  }

  /** Shows an expression: how much of each look, 0 to 1. */
  show(look: Readonly<Record<string, number>>): void {
    const key = Object.entries(look)
      .map(([k, v]) => (Math.abs(v) < 0.01 ? '' : `${k}${v.toFixed(2)}`))
      .join('');
    if (key === this.last) return;
    this.last = key;
    this.workP.set(this.p);
    this.workN.set(this.n);
    for (const { part, start } of this.looks) {
      for (const [shape, amount] of Object.entries(look)) {
        const move = part.moves.get(shape);
        if (move && Math.abs(amount) >= 0.01) apply(this.workP, this.workN, start, move, amount);
      }
    }
    write(
      this.workP,
      this.workN,
      this.place.array as Int16Array,
      this.normal.array as Int8Array,
      0,
      this.count,
    );
    for (const stream of [this.place, this.normal]) {
      stream.clearUpdateRanges();
      stream.addUpdateRange(0, this.count * 4);
      stream.needsUpdate = true;
    }
  }
}
