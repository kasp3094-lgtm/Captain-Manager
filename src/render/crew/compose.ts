/**
 * Puts a person together: takes the parts they wear, blends them to their body and face, colours
 * them, and packs everything into two meshes (solid things and hair) that share their corners.
 * Faces can be blended again every frame, for blinking and talking.
 */
import { BufferAttribute, BufferGeometry } from 'three';
import { eyesOf, type Eyes } from './eyes';
import { MATERIAL, UNIT, type CrewParts, type Move, type PartData, type Slot } from './parts';
import { ROLLS, SIDES } from './skeleton';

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
const FACE_PARTS = new Set(['head', 'face', 'lashes', 'hair-beard']);
/** What is worn on top of the hair: only its lower part shows, and none of it sticks through. */
export const HATS: ReadonlySet<string> = new Set(['cap', 'field-cap', 'beret', 'galley-cap']);
/** What hair falls on. */
const TOPS = /^(suit|jacket|tee|vest|.*collar)/;
/** About the middle of the average skull, metres. */
const SKULL = [0, 1.575, 0.04] as const;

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
  /** Null for a body without a head. */
  readonly eyes: Eyes | null;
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
  readonly eyes: Eyes | null;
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

  const own = jointsFor(parts, recipe.shapes);
  roll(p, joints, weights, own, parts.head.bones.length);
  const corners = (i: number): Corners => ({ from: starts[i]!, count: data[i]!.count });
  const hat = pieces.findIndex((piece) => HATS.has(piece.part));
  if (hat >= 0) {
    const bone = data[hat]!.joints[0]!;
    const usual = parts.head.joints[bone]!;
    tuck(
      p,
      corners(hat),
      pieces.flatMap((piece, i) => (piece.part.startsWith('hair-') ? [corners(i)] : [])),
      [0, 1, 2].map((k) => (SKULL[k]! + own[bone * 3 + k]! - usual[k]!) * UNIT) as [
        number,
        number,
        number,
      ],
    );
  }
  const loose = pieces.flatMap((piece, i) =>
    piece.part.startsWith('hair-') && data[i]!.material.includes(MATERIAL.cards)
      ? [corners(i)]
      : [],
  );
  const clothes = pieces.flatMap((piece, i) => (TOPS.test(piece.part) ? [corners(i)] : []));
  if (loose.length && clothes.length) drape(p, n, clothes, loose);
  write(p, n, place, normal, 0, count);
  const buckle = pieces.findIndex((piece) => piece.part === 'belt');
  let belt = BELT + own[SPINE * 3 + 1]! - parts.head.joints[SPINE]![1];
  if (buckle >= 0) {
    const { from, count: n } = corners(buckle);
    let sum = 0;
    for (let k = 0; k < n; k++) sum += p[(from + k) * 3 + 1]!;
    belt = sum / n / UNIT;
  }
  const [head, inside] = ['head', 'face'].map((name) => pieces.findIndex((o) => o.part === name));
  const eyes =
    head! >= 0 && inside! >= 0
      ? eyesOf(p, data[head!]!, starts[head!]!, data[inside!]!, starts[inside!]!)
      : null;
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
    eyes,
    looks: pieces.flatMap((piece, i) =>
      FACE_PARTS.has(piece.part) ? [{ part: piece.part, start: starts[i]! }] : [],
    ),
    faceP: p.slice(0, faceEnd * 3),
    faceN: n.slice(0, faceEnd * 3),
  };
}

/** How far strands stay off the clothes they fall on, and how near those must be, metres. */
const CLEAR = 0.006;
const REACH = 0.05;
/** A point inside the top of the chest: the outside of collars and shoulders faces away from it. */
const CHEST = [0, 1.36, -0.01] as const;

/**
 * Lays hair over collar and shoulders: strands that would run on inside the clothes come out to
 * just above them. `p` and `n` hold the corners of everything.
 */
export function drape(
  p: Float32Array,
  n: Float32Array,
  clothes: readonly Corners[],
  hair: readonly Corners[],
): void {
  // The outside of the clothes, sorted into boxes as wide as strands look around them.
  const box = REACH * UNIT;
  const key = (x: number, y: number, z: number) => (x + 64) * 16384 + (y + 64) * 128 + z + 64;
  const boxes = new Map<number, number[]>();
  let top = -Infinity;
  for (const { from, count } of clothes)
    for (let c = from * 3; c < (from + count) * 3; c += 3) {
      let away = 0;
      for (let k = 0; k < 3; k++) away += n[c + k]! * (p[c + k]! - CHEST[k]! * UNIT);
      if (away <= 0) continue;
      top = Math.max(top, p[c + 1]!);
      const at = key(
        Math.floor(p[c]! / box),
        Math.floor(p[c + 1]! / box),
        Math.floor(p[c + 2]! / box),
      );
      const list = boxes.get(at);
      if (list) list.push(c);
      else boxes.set(at, [c]);
    }
  const nearest = (h: number): number => {
    const [x, y, z] = [p[h]!, p[h + 1]!, p[h + 2]!];
    const [i, j, k] = [Math.floor(x / box), Math.floor(y / box), Math.floor(z / box)];
    let least = box * box;
    let found = -1;
    for (let a = i - 1; a <= i + 1; a++)
      for (let b = j - 1; b <= j + 1; b++)
        for (let d = k - 1; d <= k + 1; d++)
          for (const c of boxes.get(key(a, b, d)) ?? []) {
            const far = (x - p[c]!) ** 2 + (y - p[c + 1]!) ** 2 + (z - p[c + 2]!) ** 2;
            if (far < least) [least, found] = [far, c];
          }
    return found;
  };
  const loose = 0.025 * UNIT;
  for (const { from, count } of hair) {
    for (let h = from * 3; h < (from + count) * 3; h += 3) {
      // Let go little by little above the collar.
      const held = Math.min(1, (top + loose - p[h + 1]!) / loose);
      if (held <= 0) continue;
      // Several times: there is more cloth under a collar.
      for (let round = 0; round < 4; round++) {
        const c = nearest(h);
        if (c < 0) break;
        let out = 0;
        let size = 0;
        for (let k = 0; k < 3; k++) {
          out += (p[h + k]! - p[c + k]!) * n[c + k]!;
          size += n[c + k]! ** 2;
        }
        size = Math.sqrt(size) || 1;
        const push = (CLEAR * UNIT - out / size) * held;
        if (push <= 0.0005 * UNIT) break;
        for (let k = 0; k < 3; k++) p[h + k]! += (n[c + k]! / size) * push;
      }
    }
  }
}

/** A run of corners in the lists: the first, and how many. */
interface Corners {
  readonly from: number;
  readonly count: number;
}

/** Corners of a hat at most about 14 degrees away say how far hair may stand out (a cosine). */
const CLOSE = 0.97;
/** How far inside those corners it has to stay, metres: the flat faces between them lie deeper. */
const INSIDE = 0.004;

/**
 * Tucks hair under a hat: down to the rim no strand stands out as far as the hat, and below it they
 * are let go again. `p` holds the corners of everything, `skull` is its middle.
 */
export function tuck(
  p: Float32Array,
  hat: Corners,
  hair: readonly Corners[],
  skull: readonly [number, number, number],
): void {
  // Every corner of the hat as seen from the middle of the skull: which way, and how far.
  const way = new Float32Array(hat.count * 3);
  const far = new Float32Array(hat.count);
  for (let k = 0; k < hat.count; k++) {
    const [x, y, z] = skull.map((v, i) => p[(hat.from + k) * 3 + i]! - v) as [
      number,
      number,
      number,
    ];
    const r = Math.hypot(x, y, z) || 1;
    way.set([x / r, y / r, z / r], k * 3);
    far[k] = r;
  }
  for (const { from, count } of hair) {
    for (let i = from * 3; i < (from + count) * 3; i += 3) {
      const x = p[i]! - skull[0];
      const y = p[i + 1]! - skull[1];
      const z = p[i + 2]! - skull[2];
      const r = Math.hypot(x, y, z) || 1;
      const flat = Math.hypot(x, z) || 1;
      let least = Infinity;
      let rim = 1;
      for (let k = 0; k < hat.count; k++) {
        const o = k * 3;
        const level = x * way[o]! + z * way[o + 2]!;
        if (level > CLOSE * flat * Math.hypot(way[o]!, way[o + 2]!)) {
          rim = Math.min(rim, way[o + 1]!);
        }
        if (level + y * way[o + 1]! > CLOSE * r) least = Math.min(least, far[k]!);
      }
      const below = Math.min(1, Math.max(0, (rim - y / r) / 0.1));
      const most = least + (below * 0.03 - INSIDE) * UNIT;
      if (r <= most) continue;
      p[i] = skull[0] + (x * most) / r;
      p[i + 1] = skull[1] + (y * most) / r;
      p[i + 2] = skull[2] + (z * most) / r;
    }
  }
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
    eyes: made.eyes,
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
 * body and moved to this body's hand, and from there by `off`. The first of its colours can be chosen.
 */
export function carry(
  parts: CrewParts,
  item: string,
  joints: Float32Array,
  colour?: Colour,
  off: readonly [number, number, number] = [0, 0, 0],
): BufferGeometry {
  const part = parts.get(`item-${item}`);
  const { bone, colours } = parts.head.items[item]!;
  const n = part.count;
  const place = new Int16Array(n * 4);
  const normal = new Int8Array(n * 4);
  const tint = new Uint8Array(n * 4);
  const shift = off.map((by, k) =>
    Math.round((joints[bone * 3 + k]! - parts.head.joints[bone]![k]! + by) * UNIT),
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
  white: [240, 224, 196],
};

/**
 * An upper arm's turn about its own length builds up from the shoulder, which doesn't turn at all,
 * to just above the elbow: its corners go over from the bone without that turn to the one with half
 * of it, and on to the arm itself (see ROLLS in skeleton.ts). `bones`: how many real ones there are.
 */
function roll(
  p: Float32Array,
  joints: Uint8Array,
  weights: Uint8Array,
  own: Float32Array,
  bones: number,
): void {
  SIDES.forEach(({ upper, lower }, side) => {
    const [x, y, z] = [own[upper * 3]!, own[upper * 3 + 1]!, own[upper * 3 + 2]!];
    const dx = own[lower * 3]! - x;
    const dy = own[lower * 3 + 1]! - y;
    const dz = own[lower * 3 + 2]! - z;
    const long = dx * dx + dy * dy + dz * dz;
    const first = bones + side * ROLLS;
    for (let slot = 0; slot < joints.length; slot++) {
      const w = weights[slot]!;
      if (joints[slot] !== upper || !w) continue;
      const corner = slot >> 2;
      const [px, py, pz] = [p[corner * 3]!, p[corner * 3 + 1]!, p[corner * 3 + 2]!];
      const along = ((px / UNIT - x) * dx + (py / UNIT - y) * dy + (pz / UNIT - z) * dz) / long;
      const turned = Math.min(1, Math.max(0, along / 0.85)) * ROLLS;
      const step = Math.min(ROLLS - 1, Math.floor(turned));
      const more = Math.round(w * (turned - step));
      joints[slot] = first + step;
      weights[slot] = w - more;
      if (!more) continue;
      // The next bone takes the emptiest of the corner's four places, and what was in it.
      let to = -1;
      for (let k = corner * 4; k < corner * 4 + 4; k++)
        if (k !== slot && (to < 0 || weights[k]! < weights[to]!)) to = k;
      joints[to] = step + 1 === ROLLS ? upper : first + step + 1;
      weights[to]! += more;
      if (to > slot && joints[to] === upper) slot = to;
    }
  });
}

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
